import asyncio

from fastapi.testclient import TestClient

from py_token_bucket_limiter import SlidingWindowLimiter, TokenBucketLimiter, create_demo_app
from py_token_bucket_limiter.cli import build_parser


def test_token_bucket_refill():
    async def scenario():
        clock = {"now": 0.0}
        limiter = TokenBucketLimiter(capacity=2, refill_rate=1.0, clock=lambda: clock["now"])
        assert (await limiter.allow("a")).allowed
        assert (await limiter.allow("a")).allowed
        blocked = await limiter.allow("a")
        assert not blocked.allowed and blocked.retry_after == 1.0
        clock["now"] += 1.0
        assert (await limiter.allow("a")).allowed

    asyncio.run(scenario())


def test_sliding_window_expiry():
    async def scenario():
        clock = {"now": 100.0}
        limiter = SlidingWindowLimiter(limit=2, window_seconds=10, clock=lambda: clock["now"])
        assert (await limiter.allow("k")).allowed
        assert (await limiter.allow("k")).allowed
        assert not (await limiter.allow("k")).allowed
        clock["now"] += 11
        assert (await limiter.allow("k")).allowed

    asyncio.run(scenario())


def test_middleware_429_and_headers():
    app = create_demo_app(capacity=1, refill_rate=0.001)
    with TestClient(app) as client:
        first = client.get("/limited")
        second = client.get("/limited")
        assert first.status_code == 200
        assert first.headers["X-RateLimit-Limit"] == "1"
        assert second.status_code == 429
        assert "Retry-After" in second.headers


def test_api_key_isolation():
    app = create_demo_app(capacity=1, refill_rate=0.001, key_mode="api_key")
    with TestClient(app) as client:
        assert client.get("/limited", headers={"x-api-key": "a"}).status_code == 200
        assert client.get("/limited", headers={"x-api-key": "a"}).status_code == 429
        assert client.get("/limited", headers={"x-api-key": "b"}).status_code == 200


def test_cli_defaults():
    args = build_parser().parse_args([])
    assert args.mode == "token_bucket"
    assert args.capacity == 10
