"""Redis token-bucket rate limiting.

Buckets are independent; a request must pass every applicable bucket and the
most restrictive one sets the response headers. The token bucket allows
legitimate bursts while enforcing the sustained rate.

Specification: Chapter 22 §22.7, system requirements §3.1.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Final

from redis.asyncio import Redis

from nou.core.redis import RATE_LIMIT_PREFIX

# name: (capacity, refill tokens per second, window seconds)
# capacity is the burst; refill is capacity/window.
BUCKETS: Final[dict[str, tuple[int, float, int]]] = {
    "global": (10_000, 10_000.0, 1),
    "tenant_default": (1_000, 1_000 / 60, 60),
    "user_default": (300, 300 / 60, 60),
    "ip_default": (100, 100 / 60, 60),
    "auth_otp": (1, 1 / 60, 60),
    "auth_login": (5, 5 / 60, 60),
    "payment_initiate": (5, 5 / 60, 60),
    "payment_callback": (100, 100.0, 1),
    "api_key_default": (500, 500 / 60, 60),
    "public_report": (10, 10 / 3600, 3600),
}

# Lua keeps the read-modify-write atomic across API replicas.
_TOKEN_BUCKET_LUA: Final = """
local key      = KEYS[1]
local capacity = tonumber(ARGV[1])
local refill   = tonumber(ARGV[2])
local now      = tonumber(ARGV[3])
local cost     = tonumber(ARGV[4])

local bucket = redis.call('HMGET', key, 'tokens', 'ts')
local tokens = tonumber(bucket[1])
local ts     = tonumber(bucket[2])

if tokens == nil then
  tokens = capacity
  ts = now
end

local elapsed = math.max(0, now - ts)
tokens = math.min(capacity, tokens + elapsed * refill)

local allowed = 0
if tokens >= cost then
  tokens = tokens - cost
  allowed = 1
end

redis.call('HSET', key, 'tokens', tokens, 'ts', now)
redis.call('PEXPIRE', key, math.ceil((capacity / refill) * 1000) + 1000)

local reset_ms = 0
if tokens < cost then
  reset_ms = math.ceil(((cost - tokens) / refill) * 1000)
end

return { allowed, math.floor(tokens), reset_ms }
"""


@dataclass(frozen=True, slots=True)
class RateLimitDecision:
    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int
    bucket: str

    @property
    def headers(self) -> dict[str, str]:
        headers = {
            "X-RateLimit-Limit": str(self.limit),
            "X-RateLimit-Remaining": str(max(self.remaining, 0)),
            "X-RateLimit-Reset": str(int(time.time()) + self.retry_after_seconds),
        }
        if not self.allowed:
            headers["Retry-After"] = str(max(self.retry_after_seconds, 1))
        return headers


class RateLimiter:
    """Evaluate a request against one or more buckets."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def check(
        self,
        bucket: str,
        identifier: str,
        *,
        cost: int = 1,
        capacity_override: int | None = None,
        refill_override: float | None = None,
    ) -> RateLimitDecision:
        if bucket not in BUCKETS:
            raise ValueError(f"unknown rate-limit bucket: {bucket}")
        capacity, refill, _window = BUCKETS[bucket]
        capacity = capacity_override or capacity
        refill = refill_override or refill
        key = f"{RATE_LIMIT_PREFIX}:{bucket}:{identifier}"
        now = time.time()

        raw = await self._redis.eval(
            _TOKEN_BUCKET_LUA,
            1,
            key,
            capacity,
            refill,
            now,
            cost,
        )
        allowed, remaining, reset_ms = (int(part) for part in raw)  # type: ignore[misc]
        return RateLimitDecision(
            allowed=bool(allowed),
            limit=capacity,
            remaining=remaining,
            retry_after_seconds=max(1, round(reset_ms / 1000)),
            bucket=bucket,
        )

    async def check_all(
        self, checks: list[tuple[str, str]]
    ) -> RateLimitDecision:
        """Check every applicable bucket; return the most restrictive decision."""
        decisions: list[RateLimitDecision] = []
        for bucket, identifier in checks:
            decisions.append(await self.check(bucket, identifier))
        if not decisions:
            raise ValueError("at least one rate-limit check is required")
        denied = [d for d in decisions if not d.allowed]
        if denied:
            return max(denied, key=lambda d: d.retry_after_seconds)
        return min(decisions, key=lambda d: d.remaining)


async def reset_bucket(redis: Redis, bucket: str, identifier: str) -> None:
    """Test helper; never exposed over the API."""
    await redis.delete(f"{RATE_LIMIT_PREFIX}:{bucket}:{identifier}")
