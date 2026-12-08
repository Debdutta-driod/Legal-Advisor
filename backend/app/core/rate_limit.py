"""Sliding-window anti-scraping rate limiter."""

from collections import defaultdict, deque
import time
from fastapi import Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.core.security import AuthenticatedPrincipal, get_current_principal


class SlidingWindowRateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, bucket_key: str, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        q = self._hits[bucket_key]
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded; automated scraping or bulk access is prohibited",
            )
        q.append(now)


_rate_limiter = SlidingWindowRateLimiter()


def get_rate_limiter() -> SlidingWindowRateLimiter:
    return _rate_limiter


def enforce_standard_rate_limit(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    settings: Settings = Depends(get_settings),
    limiter: SlidingWindowRateLimiter = Depends(get_rate_limiter),
) -> None:
    limiter.check(
        bucket_key=f"std:{principal.user_id}:{principal.ip_address}",
        max_requests=settings.rate_limit_requests_per_minute,
        window_seconds=60,
    )


def enforce_case_study_rate_limit(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    settings: Settings = Depends(get_settings),
    limiter: SlidingWindowRateLimiter = Depends(get_rate_limiter),
) -> None:
    limiter.check(
        bucket_key=f"case_study:{principal.user_id}",
        max_requests=settings.rate_limit_case_study_per_hour,
        window_seconds=3600,
    )
