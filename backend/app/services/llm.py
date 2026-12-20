"""LLMProvider interface, Gemini + fallback providers, queue, retries, cache, and cost logs.

Safety guarantee: never logs prompt text, document text, response text, or API keys.
"""

import base64
import hashlib
import logging
import threading
import time
from abc import ABC, abstractmethod
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

# Conservative reference pricing ($ per 1M tokens) for cost logging; free tier bills $0.
_MODEL_PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-flash": (0.075, 0.30),
    "llama-3.3-70b-versatile": (0.59, 0.79),
}


class LLMError(RuntimeError):
    """Base error raised by LLM providers."""


class LLMTransientError(LLMError):
    """Retryable HTTP/network/rate-limit failure."""


class LLMUnavailableError(LLMError):
    """Raised when no LLM provider is enabled or all providers fail."""


@dataclass(frozen=True)
class LLMResponse:
    """Normalized text generation response and token usage metadata."""

    text: str
    provider: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    cached: bool = False
    latency_ms: float = 0.0


def _estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    rates = _MODEL_PRICING_PER_1M.get(model, (0.0, 0.0))
    cost = (prompt_tokens * rates[0] + completion_tokens * rates[1]) / 1_000_000
    return round(cost, 8)


def _log_usage(response: LLMResponse) -> None:
    """Log token counts, latency, and estimated cost without logging any text."""
    logger.info(
        "llm_call provider=%s model=%s cached=%s prompt_tokens=%d "
        "completion_tokens=%d total_tokens=%d estimated_cost_usd=%.8f latency_ms=%.1f",
        response.provider,
        response.model,
        response.cached,
        response.prompt_tokens,
        response.completion_tokens,
        response.total_tokens,
        response.estimated_cost_usd,
        response.latency_ms,
    )


class LLMProvider(ABC):
    """Vendor-agnostic interface for LLM text/JSON generation and vision OCR fallback."""

    provider_name: str = "base"
    model_name: str = "unknown"

    @property
    def is_enabled(self) -> bool:
        """Return True when this provider can serve external calls."""
        return True

    @abstractmethod
    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        """Generate text (optionally JSON) from a masked prompt."""

    @abstractmethod
    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        """Optionally transcribe text from a low-confidence scanned page image."""


class DisabledLLMProvider(LLMProvider):
    """Provider used when no LLM credentials are configured."""

    provider_name = "disabled"
    model_name = "disabled"

    @property
    def is_enabled(self) -> bool:
        return False

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        del prompt, expect_json, temperature
        raise LLMUnavailableError("LLM provider is disabled. Configure GEMINI_API_KEY in env.")

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        del image_bytes, language_hint
        return None


class GeminiLLMProvider(LLMProvider):
    """Google Gemini REST API provider (primary free-tier provider)."""

    provider_name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.5-flash-lite",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout_seconds: float = 45.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._api_key = api_key
        self.model_name = model
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._client = http_client

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self._base_url}/models/{self.model_name}:generateContent"
        headers = {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}
        try:
            if self._client is not None:
                resp = self._client.post(url, json=payload, headers=headers, timeout=self._timeout)
            else:
                with httpx.Client(timeout=self._timeout) as client:
                    resp = client.post(url, json=payload, headers=headers)
        except httpx.RequestError as exc:
            raise LLMTransientError(f"Gemini network error: {type(exc).__name__}") from exc

        if resp.status_code in {429, 500, 502, 503, 504}:
            raise LLMTransientError(f"Gemini temporary HTTP {resp.status_code}")
        if resp.status_code >= 400:
            detail = ""
            try:
                err_obj = resp.json().get("error")
                if isinstance(err_obj, dict) and isinstance(err_obj.get("message"), str):
                    # Surface provider status message only (never keys or prompt text).
                    detail = f": {err_obj['message'][:200]}"
            except ValueError:
                detail = ""
            raise LLMError(f"Gemini request failed with HTTP {resp.status_code}{detail}")
        return resp.json()

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        gen_config: dict[str, Any] = {"temperature": temperature}
        if expect_json:
            gen_config["responseMimeType"] = "application/json"

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": gen_config,
        }
        started = time.perf_counter()
        data = self._post(payload)
        latency_ms = (time.perf_counter() - started) * 1000

        candidates = data.get("candidates") or []
        parts = (candidates[0].get("content") or {}).get("parts") or [] if candidates else []
        text = "".join(str(part.get("text", "")) for part in parts).strip()
        if not text:
            raise LLMError("Gemini returned an empty response")

        usage = data.get("usageMetadata") or {}
        prompt_tokens = int(usage.get("promptTokenCount") or 0)
        completion_tokens = int(usage.get("candidatesTokenCount") or 0)
        total_tokens = int(usage.get("totalTokenCount") or (prompt_tokens + completion_tokens))
        return LLMResponse(
            text=text,
            provider=self.provider_name,
            model=self.model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            estimated_cost_usd=_estimate_cost_usd(
                self.model_name, prompt_tokens, completion_tokens
            ),
            cached=False,
            latency_ms=round(latency_ms, 1),
        )

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        hint = language_hint or "English, Telugu, or Devanagari"
        encoded = base64.b64encode(image_bytes).decode("ascii")
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                f"Transcribe all visible text from this document scan ({hint}). "
                                "Output only the transcribed text."
                            )
                        },
                        {"inlineData": {"mimeType": "image/png", "data": encoded}},
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.0},
        }
        try:
            data = self._post(payload)
        except LLMError:
            return None
        candidates = data.get("candidates") or []
        parts = (candidates[0].get("content") or {}).get("parts") or [] if candidates else []
        text = "".join(str(part.get("text", "")) for part in parts).strip()
        return text or None


class OpenAICompatibleLLMProvider(LLMProvider):
    """Secondary fallback provider for OpenAI-compatible chat APIs (Groq, OpenRouter)."""

    provider_name = "openai_compatible"

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        timeout_seconds: float = 45.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._api_key = api_key
        self.model_name = model
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._client = http_client

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        url = f"{self._base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
        }
        if expect_json:
            payload["response_format"] = {"type": "json_object"}

        started = time.perf_counter()
        try:
            if self._client is not None:
                resp = self._client.post(url, json=payload, headers=headers, timeout=self._timeout)
            else:
                with httpx.Client(timeout=self._timeout) as client:
                    resp = client.post(url, json=payload, headers=headers)
        except httpx.RequestError as exc:
            raise LLMTransientError(f"Fallback network error: {type(exc).__name__}") from exc

        if resp.status_code in {429, 500, 502, 503, 504}:
            raise LLMTransientError(f"Fallback temporary HTTP {resp.status_code}")
        if resp.status_code >= 400:
            raise LLMError(f"Fallback request failed with HTTP {resp.status_code}")

        data = resp.json()
        latency_ms = (time.perf_counter() - started) * 1000
        choices = data.get("choices") or []
        message = choices[0].get("message") or {} if choices else {}
        text = str(message.get("content") or "").strip()
        if not text:
            raise LLMError("Fallback provider returned an empty response")

        usage = data.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or 0)
        total_tokens = int(usage.get("total_tokens") or (prompt_tokens + completion_tokens))
        return LLMResponse(
            text=text,
            provider=self.provider_name,
            model=self.model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            estimated_cost_usd=_estimate_cost_usd(
                self.model_name, prompt_tokens, completion_tokens
            ),
            cached=False,
            latency_ms=round(latency_ms, 1),
        )

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        del image_bytes, language_hint
        return None


class RequestRateQueue:
    """Thread-safe spacing queue that caps request rate for free-tier RPM limits."""

    def __init__(
        self,
        rpm_limit: int = 10,
        sleep_fn: Callable[[float], None] = time.sleep,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        self._min_interval = 60.0 / max(1, rpm_limit)
        self._sleep = sleep_fn
        self._clock = clock_fn
        self._lock = threading.Lock()
        self._next_allowed = 0.0

    def wait_turn(self) -> None:
        """Reserve the next rate-limited request slot and sleep if required."""
        with self._lock:
            now = self._clock()
            wait_seconds = max(0.0, self._next_allowed - now)
            scheduled = max(now, self._next_allowed)
            self._next_allowed = scheduled + self._min_interval
        if wait_seconds > 0:
            self._sleep(wait_seconds)


class ResponseHashCache:
    """Thread-safe LRU cache keyed by SHA-256 hash of masked prompt inputs."""

    def __init__(self, max_items: int = 256) -> None:
        self._max_items = max(1, max_items)
        self._lock = threading.Lock()
        self._items: OrderedDict[str, LLMResponse] = OrderedDict()

    @staticmethod
    def build_key(prompt: str, expect_json: bool, temperature: float, model: str) -> str:
        """Compute a deterministic SHA-256 cache key without keeping raw text."""
        digest = hashlib.sha256()
        digest.update(f"{model}|{int(expect_json)}|{temperature:.3f}|".encode())
        digest.update(prompt.encode("utf-8"))
        return digest.hexdigest()

    def get(self, key: str) -> LLMResponse | None:
        with self._lock:
            cached = self._items.get(key)
            if cached is None:
                return None
            self._items.move_to_end(key)
            return cached

    def set(self, key: str, value: LLMResponse) -> None:
        with self._lock:
            self._items[key] = value
            self._items.move_to_end(key)
            while len(self._items) > self._max_items:
                self._items.popitem(last=False)


class ResilientLLMProvider(LLMProvider):
    """Wraps primary + fallback providers with queue, backoff retries, cache, and cost logs."""

    def __init__(
        self,
        primary: LLMProvider,
        fallback: LLMProvider | None = None,
        *,
        max_retries: int = 3,
        backoff_base_seconds: float = 0.5,
        rpm_limit: int = 10,
        cache: ResponseHashCache | None = None,
        queue: RequestRateQueue | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self._primary = primary
        self._fallback = fallback if (fallback is not None and fallback.is_enabled) else None
        self.provider_name = primary.provider_name
        self.model_name = primary.model_name
        self._max_retries = max(1, max_retries)
        self._backoff_base = backoff_base_seconds
        self._cache = cache or ResponseHashCache()
        self._queue = queue or RequestRateQueue(rpm_limit=rpm_limit, sleep_fn=sleep_fn)
        self._sleep = sleep_fn

    @property
    def is_enabled(self) -> bool:
        return self._primary.is_enabled or (
            self._fallback is not None and self._fallback.is_enabled
        )

    def _call_with_retries(
        self,
        provider: LLMProvider,
        prompt: str,
        expect_json: bool,
        temperature: float,
    ) -> LLMResponse:
        last_error: Exception | None = None
        for attempt in range(self._max_retries):
            self._queue.wait_turn()
            try:
                return provider.generate_text(
                    prompt,
                    expect_json=expect_json,
                    temperature=temperature,
                )
            except LLMTransientError as exc:
                last_error = exc
                if attempt + 1 < self._max_retries:
                    delay = self._backoff_base * (2**attempt)
                    logger.warning(
                        "llm_retry provider=%s attempt=%d delay_s=%.2f reason=%s",
                        provider.provider_name,
                        attempt + 1,
                        delay,
                        type(exc).__name__,
                    )
                    self._sleep(delay)
            except LLMError:
                raise
        raise last_error or LLMTransientError("LLM retries exhausted")

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        cache_key = ResponseHashCache.build_key(prompt, expect_json, temperature, self.model_name)
        cached = self._cache.get(cache_key)
        if cached is not None:
            hit = LLMResponse(
                text=cached.text,
                provider=cached.provider,
                model=cached.model,
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                estimated_cost_usd=0.0,
                cached=True,
                latency_ms=0.0,
            )
            _log_usage(hit)
            return hit

        providers: list[LLMProvider] = []
        if self._primary.is_enabled:
            providers.append(self._primary)
        if self._fallback is not None:
            providers.append(self._fallback)
        if not providers:
            raise LLMUnavailableError("No LLM provider is enabled")

        last_error: Exception | None = None
        for idx, provider in enumerate(providers):
            try:
                response = self._call_with_retries(provider, prompt, expect_json, temperature)
                self._cache.set(cache_key, response)
                _log_usage(response)
                return response
            except LLMError as exc:
                last_error = exc
                if idx + 1 < len(providers):
                    logger.warning(
                        "llm_fallback from=%s to=%s reason=%s",
                        provider.provider_name,
                        providers[idx + 1].provider_name,
                        type(exc).__name__,
                    )

        raise LLMUnavailableError("All configured LLM providers failed") from last_error

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        if self._primary.is_enabled:
            self._queue.wait_turn()
            result = self._primary.extract_text_from_image(image_bytes, language_hint=language_hint)
            if result:
                return result
        if self._fallback is not None:
            self._queue.wait_turn()
            return self._fallback.extract_text_from_image(image_bytes, language_hint=language_hint)
        return None


_shared_cache = ResponseHashCache()


def get_llm_provider(settings: Settings | None = None) -> LLMProvider:
    """Build the configured LLMProvider (primary + optional fallback) from env."""
    cfg = settings or get_settings()
    primary: LLMProvider = DisabledLLMProvider()
    fallback: LLMProvider | None = None

    if cfg.llm_provider == "gemini" and cfg.gemini_api_key.strip():
        primary = GeminiLLMProvider(
            api_key=cfg.gemini_api_key.strip(),
            model=cfg.gemini_model,
            base_url=cfg.gemini_base_url,
            timeout_seconds=cfg.llm_timeout_seconds,
        )

    if cfg.llm_fallback_provider == "openai_compatible" and cfg.llm_fallback_api_key.strip():
        fallback = OpenAICompatibleLLMProvider(
            api_key=cfg.llm_fallback_api_key.strip(),
            model=cfg.llm_fallback_model,
            base_url=cfg.llm_fallback_base_url,
            timeout_seconds=cfg.llm_timeout_seconds,
        )

    if not primary.is_enabled and fallback is None:
        return DisabledLLMProvider()

    if not primary.is_enabled and fallback is not None:
        primary = fallback
        fallback = None

    return ResilientLLMProvider(
        primary=primary,
        fallback=fallback,
        max_retries=cfg.llm_max_retries,
        rpm_limit=cfg.llm_rpm_limit,
        cache=_shared_cache,
    )
