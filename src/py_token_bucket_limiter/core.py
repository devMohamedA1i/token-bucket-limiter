"""Token-bucket and sliding-window rate limiting."""

from __future__ import annotations

import asyncio
import math
import time
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RateDecision:
    allowed: bool
    limit: int
    remaining: int
    retry_after: float = 0.0

    def to_dict(self):
        return {
            "allowed": self.allowed,
            "limit": self.limit,
            "remaining": self.remaining,
            "retry_after": self.retry_after,
        }


def _validate_cost(cost) -> float:
    if isinstance(cost, bool):
        raise ValueError("cost must be a non-negative finite number")
    val = float(cost)
    if not math.isfinite(val) or val < 0:
        raise ValueError("cost must be a non-negative finite number")
    return val


class TokenBucketLimiter:
    def __init__(self, capacity=10, refill_rate=1.0, clock=time.monotonic):
        if capacity < 1 or refill_rate <= 0:
            raise ValueError("capacity and refill_rate must be positive")
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate)
        self.clock = clock
        self._buckets = {}
        self._lock = asyncio.Lock()

    async def allow(self, key, cost=1.0):
        cost_val = _validate_cost(cost)
        now = self.clock()
        async with self._lock:
            tokens, updated = self._buckets.get(key, (self.capacity, now))
            elapsed = max(0.0, now - updated)
            tokens = min(self.capacity, tokens + elapsed * self.refill_rate)
            if tokens >= cost_val:
                tokens -= cost_val
                self._buckets[key] = (tokens, now)
                return RateDecision(True, int(self.capacity), int(tokens), 0.0)
            self._buckets[key] = (tokens, now)
            retry_after = (cost_val - tokens) / self.refill_rate
            return RateDecision(False, int(self.capacity), int(tokens), retry_after)


class SlidingWindowLimiter:
    def __init__(self, limit=10, window_seconds=60.0, clock=time.time):
        if limit < 1 or window_seconds <= 0:
            raise ValueError("limit and window_seconds must be positive")
        self.limit = int(limit)
        self.window_seconds = float(window_seconds)
        self.clock = clock
        self._events = {}
        self._lock = asyncio.Lock()

    async def allow(self, key, cost=1):
        cost_val = int(_validate_cost(cost))
        now = self.clock()
        cutoff = now - self.window_seconds
        async with self._lock:
            events = self._events.setdefault(key, deque())
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) + cost_val <= self.limit:
                events.extend([now] * cost_val)
                return RateDecision(True, self.limit, self.limit - len(events), 0.0)
            retry_after = max(0.0, events[0] + self.window_seconds - now) if events else 0.0
            return RateDecision(False, self.limit, max(0, self.limit - len(events)), retry_after)


class RedisFixedWindowStore:
    """Simple Redis fixed-window counter used as a distributed fallback."""

    def __init__(self, client, prefix="rate:"):
        self.client = client
        self.prefix = prefix

    async def allow(self, key, limit, window_seconds):
        if int(limit) < 1 or float(window_seconds) <= 0:
            raise ValueError("limit and window_seconds must be positive")
        bucket = int(time.time() // window_seconds)
        redis_key = f"{self.prefix}{key}:{bucket}"
        count = await self.client.incr(redis_key)
        if count == 1:
            await self.client.expire(redis_key, int(window_seconds) + 1)
        remaining = max(0, limit - count)
        return RateDecision(
            count <= limit, limit, remaining, 0.0 if count <= limit else float(window_seconds)
        )
