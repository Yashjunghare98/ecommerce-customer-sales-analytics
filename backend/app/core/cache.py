"""Lightweight in-memory TTL cache for read-only analytics aggregations."""
import functools
import time
from typing import Any, Callable

_STORE: dict[tuple, tuple[float, Any]] = {}
DEFAULT_TTL_SECONDS = 300  # 5 minutes


def ttl_cache(ttl: int = DEFAULT_TTL_SECONDS) -> Callable:
    """Cache service function return values by function name + non-Session arguments."""
    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            # Skip index 0 (`db: Session`) when building the cache key
            key_args = args[1:] if args else ()
            key = (fn.__module__, fn.__qualname__, key_args, tuple(sorted(kwargs.items())))
            now = time.monotonic()
            cached = _STORE.get(key)
            if cached and (now - cached[0]) < ttl:
                return cached[1]
            result = fn(*args, **kwargs)
            _STORE[key] = (now, result)
            return result
        return wrapper
    return decorator