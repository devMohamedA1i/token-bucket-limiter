import asyncio

import pytest

from py_token_bucket_limiter.core import SlidingWindowLimiter, TokenBucketLimiter


def test_rejects_negative_and_nan_cost():
    tb = TokenBucketLimiter(capacity=5, refill_rate=1.0)
    sw = SlidingWindowLimiter(limit=5, window_seconds=60.0)
    for bad in (-1, float("nan"), float("inf"), True):
        with pytest.raises(ValueError):
            asyncio.run(tb.allow("k", cost=bad))
        with pytest.raises(ValueError):
            asyncio.run(sw.allow("k", cost=bad))
