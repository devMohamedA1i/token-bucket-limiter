# py-token-bucket-limiter

Distributed-ready rate limiting for FastAPI with token-bucket and sliding-window algorithms, per-IP/per-API-key quotas, and standard rate-limit headers.

Built in Python for FastAPI and modern backend engineering—production-ready, async-friendly, and tested offline without external services.

## Problem

Unbounded endpoints are easy to overload or abuse. This package gives APIs predictable overload behaviour: burst capacity where appropriate, strict windows where fairness matters, and `Retry-After` on rejection.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Run the demo API:

```bash
py-token-bucket-limiter --mode token_bucket --capacity 5 --refill-rate 1 --port 8080
```

3. Call until limited:

```bash
curl -i localhost:8080/limited
```

## Architecture

`TokenBucketLimiter` refills continuously up to capacity. `SlidingWindowLimiter` keeps per-key timestamps and expires them continuously. `RedisFixedWindowStore` accepts any async Redis-like client with `incr` and `expire`. Middleware extracts an IP, API-key, or path key and returns `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and 429 responses with `Retry-After`.

## Usage

```python
from fastapi import FastAPI
from py_token_bucket_limiter import RateLimitMiddleware

app = FastAPI()
app.add_middleware(
    RateLimitMiddleware, mode="sliding_window", key_mode="api_key", limit=100, window_seconds=60
)
```

CLI flags: `--host`, `--port`, `--mode {token_bucket,sliding_window}`, `--key-mode {ip,api_key,path}`, `--capacity`, `--refill-rate`, `--limit`, and `--window-seconds`.

## License

Apache-2.0. See [LICENSE](LICENSE).
