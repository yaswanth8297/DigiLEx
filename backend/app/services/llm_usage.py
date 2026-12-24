"""LLM usage tracking wrapper and context helpers (A5, A8).

Records metadata only (feature, provider, model, token counts, latency, status,
estimated cost, user ID). Never stores prompts or model outputs.
"""

import logging
import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.database import get_session_factory
from app.models import LlmUsage
from app.services.llm import LLMProvider, LLMResponse

logger = logging.getLogger(__name__)

# Configurable reference pricing ($ per 1M input/output tokens).
DEFAULT_PRICE_TABLE_PER_1M: dict[str, tuple[float, float]] = {
    "gemini-3.5-flash-lite": (0.075, 0.30),
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-flash": (0.075, 0.30),
    "llama-3.3-70b-versatile": (0.59, 0.79),
}

_current_feature: ContextVar[str] = ContextVar("llm_usage_feature", default="general")
_current_user_id: ContextVar[str | None] = ContextVar("llm_usage_user_id", default=None)


@contextmanager
def llm_usage_context(
    *,
    feature: str,
    user_id: str | None = None,
) -> Generator[None, None, None]:
    """Attach feature name and user ID to any LLM call made inside this block."""
    f_token = _current_feature.set(feature[:64])
    u_token = _current_user_id.set(user_id)
    try:
        yield
    finally:
        _current_feature.reset(f_token)
        _current_user_id.reset(u_token)


def compute_estimated_cost(
    model: str,
    tokens_in: int,
    tokens_out: int,
    price_table: dict[str, tuple[float, float]] | None = None,
) -> float:
    """Estimate call cost in USD from a configurable per-1M-token price table."""
    table = price_table or DEFAULT_PRICE_TABLE_PER_1M
    rates = table.get(model, (0.0, 0.0))
    return round((tokens_in * rates[0] + tokens_out * rates[1]) / 1_000_000, 8)


def record_llm_usage(
    db: Session,
    *,
    feature: str,
    provider: str,
    model: str,
    tokens_in: int,
    tokens_out: int,
    latency_ms: float,
    status: str,
    estimated_cost: float,
    user_id: str | None = None,
) -> None:
    """Persist one metadata-only llm_usage row safely."""
    try:
        row = LlmUsage(
            feature=feature[:64],
            provider=provider[:64],
            model=model[:128],
            tokens_in=max(0, int(tokens_in)),
            tokens_out=max(0, int(tokens_out)),
            latency_ms=round(max(0.0, float(latency_ms)), 2),
            status=status[:32],
            estimated_cost=float(estimated_cost),
            user_id=user_id,
            created_at=datetime.now(UTC),
        )
        db.add(row)
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("llm_usage_write_failed error=%s", type(exc).__name__)


class UsageLoggingLLMProvider(LLMProvider):
    """Decorator around any LLMProvider that records metadata-only llm_usage rows."""

    def __init__(
        self,
        inner: LLMProvider,
        *,
        session_factory: Callable[[], Session] | None = None,
        feature: str | None = None,
        user_id: str | None = None,
        price_table: dict[str, tuple[float, float]] | None = None,
    ) -> None:
        self._inner = inner
        self.provider_name = inner.provider_name
        self.model_name = inner.model_name
        self._session_factory = session_factory
        self._fixed_feature = feature
        self._fixed_user_id = user_id
        self._price_table = price_table

    @property
    def is_enabled(self) -> bool:
        return self._inner.is_enabled

    def _resolve_session(self) -> Session:
        if self._session_factory is not None:
            return self._session_factory()
        return get_session_factory()()

    def _write_row(
        self,
        *,
        provider: str,
        model: str,
        tokens_in: int,
        tokens_out: int,
        latency_ms: float,
        status: str,
        estimated_cost: float,
    ) -> None:
        feature = self._fixed_feature or _current_feature.get()
        user_id = self._fixed_user_id if self._fixed_user_id is not None else _current_user_id.get()
        session = self._resolve_session()
        try:
            record_llm_usage(
                session,
                feature=feature,
                provider=provider,
                model=model,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                latency_ms=latency_ms,
                status=status,
                estimated_cost=estimated_cost,
                user_id=user_id,
            )
        finally:
            session.close()

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        started = time.perf_counter()
        try:
            response = self._inner.generate_text(
                prompt,
                expect_json=expect_json,
                temperature=temperature,
            )
        except Exception:
            elapsed = (time.perf_counter() - started) * 1000
            self._write_row(
                provider=self.provider_name,
                model=self.model_name,
                tokens_in=0,
                tokens_out=0,
                latency_ms=elapsed,
                status="error",
                estimated_cost=0.0,
            )
            raise

        elapsed = response.latency_ms or (time.perf_counter() - started) * 1000
        est_cost = compute_estimated_cost(
            response.model,
            response.prompt_tokens,
            response.completion_tokens,
            self._price_table,
        )
        self._write_row(
            provider=response.provider,
            model=response.model,
            tokens_in=response.prompt_tokens,
            tokens_out=response.completion_tokens,
            latency_ms=elapsed,
            status="cached" if response.cached else "ok",
            estimated_cost=est_cost,
        )
        return response

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        started = time.perf_counter()
        try:
            text = self._inner.extract_text_from_image(image_bytes, language_hint=language_hint)
        except Exception:
            elapsed = (time.perf_counter() - started) * 1000
            self._write_row(
                provider=self.provider_name,
                model=self.model_name,
                tokens_in=0,
                tokens_out=0,
                latency_ms=elapsed,
                status="error",
                estimated_cost=0.0,
            )
            raise

        if text is not None:
            elapsed = (time.perf_counter() - started) * 1000
            self._write_row(
                provider=self.provider_name,
                model=self.model_name,
                tokens_in=0,
                tokens_out=0,
                latency_ms=elapsed,
                status="ok",
                estimated_cost=0.0,
            )
        return text

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)
