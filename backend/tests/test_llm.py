"""Unit tests for LLMProvider wrappers: retries, queue, caching, fallback, and safe logging."""

import logging

import httpx
import pytest

from app.services.llm import (
    GeminiLLMProvider,
    LLMProvider,
    LLMResponse,
    LLMTransientError,
    OpenAICompatibleLLMProvider,
    RequestRateQueue,
    ResilientLLMProvider,
    ResponseHashCache,
)


class _ScriptedProvider(LLMProvider):
    def __init__(
        self,
        name: str,
        model: str,
        outcomes: list[LLMResponse | Exception],
    ) -> None:
        self.provider_name = name
        self.model_name = model
        self._outcomes = list(outcomes)
        self.calls = 0

    def generate_text(
        self,
        prompt: str,
        *,
        expect_json: bool = False,
        temperature: float = 0.1,
    ) -> LLMResponse:
        del prompt, expect_json, temperature
        self.calls += 1
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        language_hint: str | None = None,
    ) -> str | None:
        del image_bytes, language_hint
        return None


def test_resilient_provider_caches_and_never_logs_text(caplog: pytest.LogCaptureFixture) -> None:
    """Repeated masked prompts hit the hash cache and logs omit prompt/response text."""
    secret_prompt = "SENSITIVE_PROMPT_TEXT_12345"
    secret_output = '{"summary": "CONFIDENTIAL_RESPONSE_67890"}'
    primary = _ScriptedProvider(
        "gemini",
        "gemini-2.0-flash",
        [
            LLMResponse(
                text=secret_output,
                provider="gemini",
                model="gemini-2.0-flash",
                prompt_tokens=100,
                completion_tokens=50,
                total_tokens=150,
                estimated_cost_usd=0.00003,
                latency_ms=120.5,
            )
        ],
    )
    wrapper = ResilientLLMProvider(
        primary=primary,
        cache=ResponseHashCache(max_items=8),
        queue=RequestRateQueue(rpm_limit=600, sleep_fn=lambda _: None),
        sleep_fn=lambda _: None,
    )

    with caplog.at_level(logging.INFO):
        first = wrapper.generate_text(secret_prompt, expect_json=True)
        second = wrapper.generate_text(secret_prompt, expect_json=True)

    assert primary.calls == 1
    assert first.cached is False
    assert second.cached is True
    assert second.text == secret_output
    assert second.total_tokens == 0

    log_blob = "\n".join(rec.getMessage() for rec in caplog.records)
    assert "prompt_tokens=100" in log_blob
    assert "cached=True" in log_blob
    assert secret_prompt not in log_blob
    assert "CONFIDENTIAL_RESPONSE_67890" not in log_blob


def test_resilient_provider_retries_with_backoff_then_falls_back() -> None:
    """Transient errors trigger exponential backoff before failing over to fallback provider."""
    sleeps: list[float] = []
    primary = _ScriptedProvider(
        "gemini",
        "gemini-2.0-flash",
        [LLMTransientError("429"), LLMTransientError("503")],
    )
    fallback = _ScriptedProvider(
        "openai_compatible",
        "llama-3.3-70b-versatile",
        [
            LLMResponse(
                text='{"ok": true}',
                provider="openai_compatible",
                model="llama-3.3-70b-versatile",
                prompt_tokens=20,
                completion_tokens=10,
                total_tokens=30,
            )
        ],
    )
    wrapper = ResilientLLMProvider(
        primary=primary,
        fallback=fallback,
        max_retries=2,
        backoff_base_seconds=0.5,
        queue=RequestRateQueue(rpm_limit=600, sleep_fn=lambda _: None),
        sleep_fn=sleeps.append,
    )

    result = wrapper.generate_text("masked prompt", expect_json=True)
    assert result.provider == "openai_compatible"
    assert primary.calls == 2
    assert fallback.calls == 1
    assert sleeps == [0.5]


def test_request_rate_queue_spaces_calls() -> None:
    """Queue sleeps to honor the configured requests-per-minute limit."""
    now = [100.0]
    sleeps: list[float] = []
    queue = RequestRateQueue(rpm_limit=10, sleep_fn=sleeps.append, clock_fn=lambda: now[0])

    queue.wait_turn()
    queue.wait_turn()
    assert sleeps == [6.0]


def test_gemini_and_fallback_http_parsing() -> None:
    """Gemini and OpenAI-compatible providers parse token usage and text cleanly."""
    def gemini_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "candidates": [{"content": {"parts": [{"text": '{"purpose": "Rent"}'}]}}],
                "usageMetadata": {
                    "promptTokenCount": 40,
                    "candidatesTokenCount": 12,
                    "totalTokenCount": 52,
                },
            },
        )

    def openai_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": '{"purpose": "Notice"}'}}],
                "usage": {
                    "prompt_tokens": 30,
                    "completion_tokens": 8,
                    "total_tokens": 38,
                },
            },
        )

    gemini = GeminiLLMProvider(
        api_key="test-key",
        http_client=httpx.Client(transport=httpx.MockTransport(gemini_handler)),
    )
    g_res = gemini.generate_text("hello", expect_json=True)
    assert g_res.total_tokens == 52
    assert '"purpose": "Rent"' in g_res.text

    fallback = OpenAICompatibleLLMProvider(
        api_key="test-key",
        model="llama-3.3-70b-versatile",
        base_url="https://api.groq.com/openai/v1",
        http_client=httpx.Client(transport=httpx.MockTransport(openai_handler)),
    )
    f_res = fallback.generate_text("hello", expect_json=True)
    assert f_res.total_tokens == 38
    assert '"purpose": "Notice"' in f_res.text
