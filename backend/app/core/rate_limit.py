from collections import defaultdict, deque
import threading
import time

from fastapi import HTTPException, Request


class InMemoryRateLimiter:
    """Thread-safe sliding-window rate limiter and failed-attempt lockout guard."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        self._lockouts: dict[str, float] = {}

    def clear(self) -> None:
        with self._lock:
            self._events.clear()
            self._failures.clear()
            self._lockouts.clear()

    def _prune(self, dq: deque[float], cutoff: float) -> None:
        while dq and dq[0] <= cutoff:
            dq.popleft()

    def check_rate_limit(self, key: str, limit: int, window_seconds: int) -> None:
        now = time.monotonic()
        with self._lock:
            dq = self._events[key]
            self._prune(dq, now - window_seconds)
            if len(dq) >= limit:
                retry_after = max(1, int(dq[0] + window_seconds - now))
                raise HTTPException(
                    status_code=429,
                    detail="too many requests, please try again later",
                    headers={"Retry-After": str(retry_after)},
                )
            dq.append(now)

    def ensure_not_locked(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            until = self._lockouts.get(key)
            if until is None:
                return
            if now >= until:
                del self._lockouts[key]
                return
            retry_after = max(1, int(until - now))
            raise HTTPException(
                status_code=429,
                detail="too many failed attempts, try again later",
                headers={"Retry-After": str(retry_after)},
            )

    def record_failure(
        self,
        key: str,
        max_failures: int = 5,
        window_seconds: int = 900,
        lockout_seconds: int = 300,
    ) -> None:
        now = time.monotonic()
        with self._lock:
            dq = self._failures[key]
            self._prune(dq, now - window_seconds)
            dq.append(now)
            if len(dq) >= max_failures:
                self._lockouts[key] = now + lockout_seconds

    def reset_failures(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)
            self._lockouts.pop(key, None)


rate_limiter = InMemoryRateLimiter()


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-real-ip") or request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"
