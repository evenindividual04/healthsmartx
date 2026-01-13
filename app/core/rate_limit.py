"""Rate limiting middleware using token bucket algorithm."""

import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Callable

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


@dataclass
class TokenBucket:
    """Token bucket for rate limiting."""

    capacity: int  # Max tokens
    rate: float  # Tokens per second
    tokens: float = field(default=0.0)
    last_update: float = field(default_factory=time.time)

    def __post_init__(self):
        self.tokens = float(self.capacity)

    def consume(self, tokens: int = 1) -> bool:
        """
        Try to consume tokens from the bucket.

        Returns True if tokens were consumed, False if rate limited.
        """
        now = time.time()
        elapsed = now - self.last_update
        self.last_update = now

        # Refill tokens based on time elapsed
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)

        if self.tokens >= tokens:
            self.tokens -= tokens
            return True
        return False

    def time_until_available(self) -> float:
        """Return seconds until at least 1 token is available."""
        if self.tokens >= 1:
            return 0.0
        return (1.0 - self.tokens) / self.rate


class RateLimiter:
    """
    Rate limiter with per-IP and per-user limits.

    Uses the token bucket algorithm for smooth rate limiting.
    """

    def __init__(
        self,
        requests_per_minute: int = 60,
        burst_size: int = 10,
    ):
        """
        Initialize rate limiter.

        Args:
            requests_per_minute: Sustained request rate
            burst_size: Maximum burst of requests allowed
        """
        self.rate = requests_per_minute / 60.0  # Convert to per-second
        self.capacity = burst_size
        self._buckets: dict[str, TokenBucket] = defaultdict(
            lambda: TokenBucket(capacity=self.capacity, rate=self.rate)
        )

    def is_allowed(self, key: str) -> tuple[bool, float]:
        """
        Check if request is allowed for the given key.

        Returns:
            Tuple of (is_allowed, retry_after_seconds)
        """
        bucket = self._buckets[key]
        if bucket.consume():
            return True, 0.0
        return False, bucket.time_until_available()

    def cleanup_old_buckets(self, max_age_seconds: float = 3600):
        """Remove buckets that haven't been used recently."""
        now = time.time()
        stale_keys = [
            key
            for key, bucket in self._buckets.items()
            if now - bucket.last_update > max_age_seconds
        ]
        for key in stale_keys:
            del self._buckets[key]

    def reset(self):
        """Reset all rate limit buckets. For testing purposes only."""
        self._buckets.clear()


def get_client_key(request: Request) -> str:
    """
    Get a unique key for the client making the request.

    Prioritizes authenticated user, falls back to IP.
    """
    # Check for authenticated user (from auth middleware)
    if hasattr(request.state, "user") and request.state.user:
        return f"user:{request.state.user.user_id}"

    # Fall back to IP address
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        # Take the first IP in the chain (original client)
        ip = forwarded.split(",")[0].strip()
    else:
        ip = request.client.host if request.client else "unknown"

    return f"ip:{ip}"


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for rate limiting.

    Applies rate limiting based on IP address or authenticated user.
    Uses a shared limiter instance for testability.
    """

    # Paths that are exempt from rate limiting
    EXEMPT_PATHS = {"/health", "/", "/docs", "/openapi.json", "/redoc"}
    # Path prefixes that are exempt
    EXEMPT_PREFIXES = ("/auth/",)  # Auth endpoints exempt for login flows

    # Shared limiter instance (can be reset in tests)
    _shared_limiter: RateLimiter | None = None

    def __init__(
        self,
        app,
        requests_per_minute: int = 60,
        burst_size: int = 10,
    ):
        super().__init__(app)
        # Use shared limiter for testability
        if RateLimitMiddleware._shared_limiter is None:
            RateLimitMiddleware._shared_limiter = RateLimiter(
                requests_per_minute=requests_per_minute,
                burst_size=burst_size,
            )
        self.limiter = RateLimitMiddleware._shared_limiter

    @classmethod
    def reset_limiter(cls):
        """Reset the shared rate limiter. For testing purposes only."""
        if cls._shared_limiter is not None:
            cls._shared_limiter.reset()

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request through rate limiter."""
        # Skip rate limiting for exempt paths
        if request.url.path in self.EXEMPT_PATHS:
            return await call_next(request)

        # Skip rate limiting for exempt prefixes
        for prefix in self.EXEMPT_PREFIXES:
            if request.url.path.startswith(prefix):
                return await call_next(request)

        client_key = get_client_key(request)
        is_allowed, retry_after = self.limiter.is_allowed(client_key)

        if not is_allowed:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "RATE_LIMITED",
                    "detail": "Too many requests. Please slow down.",
                    "retry_after": round(retry_after, 2),
                },
                headers={"Retry-After": str(int(retry_after) + 1)},
            )

        response = await call_next(request)
        return response


# Default rate limiter instance (60 req/min with burst of 10)
default_rate_limiter = RateLimiter(requests_per_minute=60, burst_size=10)
