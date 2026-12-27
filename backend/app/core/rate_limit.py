"""In-memory sliding-window rate limiters for auth and AI endpoints."""

import threading
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Thread-safe per-key sliding-window rate limiter."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def check_and_record(
        self,
        key: str,
        limit: int,
        window_seconds: float = 60.0,
    ) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds) for the given key."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._events[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        """Clear all recorded rate-limit buckets (used in tests)."""
        with self._lock:
            self._events.clear()


login_rate_limiter = SlidingWindowRateLimiter()
admin_login_rate_limiter = SlidingWindowRateLimiter()
password_reset_rate_limiter = SlidingWindowRateLimiter()
ai_rate_limiter = SlidingWindowRateLimiter()
