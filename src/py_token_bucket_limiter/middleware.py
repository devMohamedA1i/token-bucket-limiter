"""FastAPI middleware for token-bucket and sliding-window limits."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .core import SlidingWindowLimiter, TokenBucketLimiter


def _key_for(request, mode):
    if mode == "api_key":
        return (
            request.headers.get("x-api-key") or request.headers.get("authorization") or "anonymous"
        )
    if mode == "path":
        return request.url.path
    client = request.client.host if request.client else "unknown"
    return f"{client}:{request.url.path}"


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        limiter=None,
        mode="token_bucket",
        key_mode="ip",
        capacity=10,
        refill_rate=1.0,
        limit=10,
        window_seconds=60.0,
    ):
        super().__init__(app)
        self.mode = mode
        self.key_mode = key_mode
        self.limiter = limiter or (
            TokenBucketLimiter(capacity, refill_rate)
            if mode == "token_bucket"
            else SlidingWindowLimiter(limit, window_seconds)
        )

    async def dispatch(self, request, call_next):
        key = _key_for(request, self.key_mode)
        decision = await self.limiter.allow(key)
        headers = {
            "X-RateLimit-Limit": str(decision.limit),
            "X-RateLimit-Remaining": str(decision.remaining),
        }
        if not decision.allowed:
            headers["Retry-After"] = str(max(1, int(decision.retry_after + 0.999)))
            return JSONResponse(
                status_code=429, content={"error": "rate limit exceeded"}, headers=headers
            )
        response = await call_next(request)
        for name, value in headers.items():
            response.headers[name] = value
        return response


def create_demo_app(**kwargs):
    app = FastAPI(title="py-token-bucket-limiter demo", version="0.1.0")
    app.add_middleware(RateLimitMiddleware, **kwargs)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.get("/limited")
    async def limited():
        return {"ok": True}

    return app
