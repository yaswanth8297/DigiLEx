"""Multilingual embedding interface with Gemini API and deterministic local fallback."""

import hashlib
import math
import re
from abc import ABC, abstractmethod

import httpx

from app.core.config import Settings, get_settings
from app.models.entities import EMBEDDING_DIMENSIONS

_TOKEN_RE = re.compile(r"[\w\u0900-\u097F\u0C00-\u0C7F]+", re.UNICODE)


class EmbeddingError(RuntimeError):
    """Raised when generating embeddings fails."""


class EmbeddingProvider(ABC):
    """Vendor-agnostic interface for multilingual text embeddings."""

    dimensions: int = EMBEDDING_DIMENSIONS
    model_name: str = "unknown"

    @abstractmethod
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of passages into normalized float vectors."""

    def embed_query(self, text: str) -> list[float]:
        """Embed a single search query into a normalized float vector."""
        return self.embed_texts([text])[0]


def _normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(val * val for val in vector))
    if norm == 0.0:
        return vector
    return [val / norm for val in vector]


class LocalHashEmbeddingProvider(EmbeddingProvider):
    """Deterministic multilingual Unicode token + char n-gram hashed embeddings.

    Used when no external embedding API key is configured (local dev, CI tests,
    and offline law ingestion). Produces normalized 1024-d vectors without
    requiring model downloads or external network calls.
    """

    model_name = "local-hash-multilingual-v1"

    def __init__(self, dimensions: int = EMBEDDING_DIMENSIONS) -> None:
        self.dimensions = dimensions

    def _project_text(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        normalized = text.lower().strip()
        if not normalized:
            return vec

        tokens = _TOKEN_RE.findall(normalized)
        features: list[tuple[str, float]] = []
        for token in tokens:
            features.append((f"w:{token}", 2.0))
            if len(token) >= 3:
                for idx in range(len(token) - 2):
                    features.append((f"c3:{token[idx : idx + 3]}", 0.6))

        for feature, weight in features:
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            raw_int = int.from_bytes(digest, "big")
            slot = raw_int % self.dimensions
            sign = 1.0 if ((raw_int >> 63) & 1) == 0 else -1.0
            vec[slot] += sign * weight

        return _normalize(vec)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._project_text(text) for text in texts]


class GeminiEmbeddingProvider(EmbeddingProvider):
    """Google Gemini multilingual embedding API provider."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-embedding-001",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        dimensions: int = EMBEDDING_DIMENSIONS,
        timeout_seconds: float = 30.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._api_key = api_key
        self.model_name = model
        self._base_url = base_url.rstrip("/")
        self.dimensions = dimensions
        self._timeout = timeout_seconds
        self._client = http_client

    def _embed_one(self, text: str, task_type: str) -> list[float]:
        url = f"{self._base_url}/models/{self.model_name}:embedContent"
        headers = {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}
        payload = {
            "model": f"models/{self.model_name}",
            "content": {"parts": [{"text": text}]},
            "taskType": task_type,
            "outputDimensionality": self.dimensions,
        }
        try:
            if self._client is not None:
                resp = self._client.post(url, json=payload, headers=headers, timeout=self._timeout)
            else:
                with httpx.Client(timeout=self._timeout) as client:
                    resp = client.post(url, json=payload, headers=headers)
        except httpx.RequestError as exc:
            raise EmbeddingError(f"Embedding network error: {type(exc).__name__}") from exc

        if resp.status_code >= 400:
            raise EmbeddingError(f"Embedding request failed with HTTP {resp.status_code}")

        values = (resp.json().get("embedding") or {}).get("values")
        if not isinstance(values, list) or not values:
            raise EmbeddingError("Embedding response did not include vector values")
        return _normalize([float(v) for v in values])

    def _embed_batch(self, texts: list[str], task_type: str) -> list[list[float]]:
        url = f"{self._base_url}/models/{self.model_name}:batchEmbedContents"
        headers = {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}
        payload = {
            "requests": [
                {
                    "model": f"models/{self.model_name}",
                    "content": {"parts": [{"text": text}]},
                    "taskType": task_type,
                    "outputDimensionality": self.dimensions,
                }
                for text in texts
            ]
        }
        try:
            if self._client is not None:
                resp = self._client.post(url, json=payload, headers=headers, timeout=self._timeout)
            else:
                with httpx.Client(timeout=self._timeout) as client:
                    resp = client.post(url, json=payload, headers=headers)
        except httpx.RequestError as exc:
            raise EmbeddingError(f"Embedding network error: {type(exc).__name__}") from exc

        if resp.status_code >= 400:
            raise EmbeddingError(f"Batch embedding request failed with HTTP {resp.status_code}")

        items = resp.json().get("embeddings")
        if not isinstance(items, list) or len(items) != len(texts):
            raise EmbeddingError("Batch embedding response did not match input length")

        vectors: list[list[float]] = []
        for item in items:
            values = item.get("values") if isinstance(item, dict) else None
            if not isinstance(values, list) or not values:
                raise EmbeddingError("Batch embedding item missing vector values")
            vectors.append(_normalize([float(v) for v in values]))
        return vectors

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if len(texts) == 1:
            return [self._embed_one(texts[0], task_type="RETRIEVAL_DOCUMENT")]
        results: list[list[float]] = []
        batch_size = 50
        for start in range(0, len(texts), batch_size):
            chunk = texts[start : start + batch_size]
            try:
                results.extend(self._embed_batch(chunk, task_type="RETRIEVAL_DOCUMENT"))
            except EmbeddingError:
                results.extend(
                    self._embed_one(text, task_type="RETRIEVAL_DOCUMENT") for text in chunk
                )
        return results

    def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text, task_type="RETRIEVAL_QUERY")


def cosine_similarity(left: object, right: object) -> float:
    """Compute cosine similarity between two equal-length float vectors (list or ndarray)."""
    if left is None or right is None:
        return 0.0
    left_vals = [float(x) for x in left]  # type: ignore[attr-defined]
    right_vals = [float(x) for x in right]  # type: ignore[attr-defined]
    if not left_vals or len(left_vals) != len(right_vals):
        return 0.0
    dot = sum(a * b for a, b in zip(left_vals, right_vals, strict=True))
    norm_l = math.sqrt(sum(a * a for a in left_vals))
    norm_r = math.sqrt(sum(b * b for b in right_vals))
    if norm_l == 0.0 or norm_r == 0.0:
        return 0.0
    return dot / (norm_l * norm_r)


def get_embedding_provider(settings: Settings | None = None) -> EmbeddingProvider:
    """Instantiate the configured EmbeddingProvider from environment settings."""
    cfg = settings or get_settings()
    if cfg.embedding_provider == "gemini" and cfg.gemini_api_key.strip():
        return GeminiEmbeddingProvider(
            api_key=cfg.gemini_api_key.strip(),
            model=cfg.gemini_embedding_model,
            base_url=cfg.gemini_base_url,
            dimensions=EMBEDDING_DIMENSIONS,
        )
    return LocalHashEmbeddingProvider(dimensions=EMBEDDING_DIMENSIONS)
