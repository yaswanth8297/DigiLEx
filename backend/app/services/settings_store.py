"""Feature flags and site settings services with 30-second in-process TTL cache (A9)."""

import threading
import time
from typing import Any

from sqlalchemy.orm import Session

from app.models import FeatureFlag, SiteSetting

DEFAULT_FLAG_KEYS: tuple[str, ...] = (
    "chat",
    "drafts",
    "compare",
    "timeline",
    "voice",
    "lawyer_module",
    "public_stats",
)
CACHE_TTL_SECONDS = 30.0

_lock = threading.Lock()
_flags_cache: tuple[float, dict[str, bool]] | None = None
_settings_cache: tuple[float, dict[str, dict[str, Any]]] | None = None


def invalidate_runtime_caches() -> None:
    """Clear in-process feature flag and site settings caches."""
    global _flags_cache, _settings_cache
    with _lock:
        _flags_cache = None
        _settings_cache = None


def get_all_feature_flags(db: Session) -> dict[str, bool]:
    """Return all feature flags using a 30-second in-process cache."""
    global _flags_cache
    now = time.monotonic()
    with _lock:
        if _flags_cache is not None and now - _flags_cache[0] < CACHE_TTL_SECONDS:
            return dict(_flags_cache[1])

    rows = db.query(FeatureFlag).all()
    flags = {row.key: bool(row.enabled) for row in rows}
    with _lock:
        _flags_cache = (now, flags)
    return dict(flags)


def is_feature_enabled(db: Session, key: str, *, default: bool = True) -> bool:
    """Check whether a named feature flag is currently enabled."""
    flags = get_all_feature_flags(db)
    return bool(flags.get(key, default))


def get_all_site_settings(db: Session) -> dict[str, dict[str, Any]]:
    """Return all site settings using a 30-second in-process cache."""
    global _settings_cache
    now = time.monotonic()
    with _lock:
        if _settings_cache is not None and now - _settings_cache[0] < CACHE_TTL_SECONDS:
            return {k: dict(v) for k, v in _settings_cache[1].items()}

    rows = db.query(SiteSetting).all()
    settings_map = {row.key: dict(row.value_json or {}) for row in rows}
    with _lock:
        _settings_cache = (now, settings_map)
    return {k: dict(v) for k, v in settings_map.items()}


def get_site_setting(
    db: Session,
    key: str,
    default: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Fetch a single JSON site setting from the cached map."""
    settings_map = get_all_site_settings(db)
    if key in settings_map:
        return dict(settings_map[key])
    return dict(default or {})


def get_maintenance_state(db: Session) -> tuple[bool, str, int]:
    """Return (enabled, message, retry_after_seconds) for maintenance mode."""
    data = get_site_setting(db, "maintenance_mode", default={"enabled": False})
    enabled = bool(data.get("enabled", False))
    message = str(
        data.get("message")
        or "DigiLEx is undergoing scheduled maintenance. Please try again soon."
    )
    try:
        retry_after = max(1, int(data.get("retry_after_seconds", 300)))
    except (TypeError, ValueError):
        retry_after = 300
    return enabled, message, retry_after
