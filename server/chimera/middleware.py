from __future__ import annotations

import logging
import time
from collections import OrderedDict
from dataclasses import dataclass, field

from aiohttp import web

logger = logging.getLogger("chimera.middleware")


class NonceCache:
    def __init__(self, max_size: int = 10000) -> None:
        self._cache: OrderedDict[str, float] = OrderedDict()
        self._max_size = max_size

    def seen(self, nonce: str) -> bool:
        if not nonce:
            return False
        return nonce in self._cache

    def add(self, nonce: str) -> None:
        if not nonce:
            return
        if nonce in self._cache:
            return
        self._cache[nonce] = time.time()
        while len(self._cache) > self._max_size:
            self._cache.popitem(last=False)

    def evict_expired(self, window_s: int = 30) -> None:
        cutoff = time.time() - window_s
        while self._cache:
            oldest_key = next(iter(self._cache))
            if self._cache[oldest_key] < cutoff:
                self._cache.popitem(last=False)
            else:
                break


@dataclass
class TokenBucket:
    rate: float
    capacity: float
    tokens: float = field(init=False)
    last_refill: float = field(init=False)

    def __post_init__(self) -> None:
        self.tokens = self.capacity
        self.last_refill = time.time()

    def consume(self) -> bool:
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        self.last_refill = now
        if self.tokens >= 1.0:
            self.tokens -= 1.0
            return True
        return False


class RateLimiter:
    def __init__(self, rps: float = 60.0, burst: float = 0) -> None:
        self._rps = rps
        self._burst = burst or rps * 2
        self._buckets: dict[str, TokenBucket] = {}

    def allow(self, client_ip: str) -> bool:
        now = time.time()
        if client_ip not in self._buckets:
            self._buckets[client_ip] = TokenBucket(rate=self._rps, capacity=self._burst)
        
        if len(self._buckets) > 10000:
            self._cleanup_stale(now)

        return self._buckets[client_ip].consume()

    def _cleanup_stale(self, now: float, ttl: float = 3600.0) -> None:
        stale = [ip for ip, b in self._buckets.items() if now - b.last_refill > ttl]
        for ip in stale:
            del self._buckets[ip]


def rate_limit_middleware(rate_limiter: RateLimiter) -> web.middleware:
    @web.middleware
    async def middleware(request: web.Request, handler):
        client_ip = request.remote or "0.0.0.0"
        if not rate_limiter.allow(client_ip):
            logger.warning("rate_limited client=%s path=%s", client_ip, request.path)
            return web.Response(status=429, text="Too Many Requests")
        return await handler(request)
    return middleware


def payload_size_middleware(max_bytes: int) -> web.middleware:
    @web.middleware
    async def middleware(request: web.Request, handler):
        if request.content_length is not None and request.content_length > max_bytes:
            logger.warning(
                "payload_too_large client=%s size=%d max=%d", 
                request.remote, request.content_length, max_bytes
            )
            return web.Response(status=413, text="Payload Too Large")
        return await handler(request)
    return middleware


def request_logging_middleware() -> web.middleware:
    @web.middleware
    async def middleware(request: web.Request, handler):
        start = time.monotonic()
        try:
            response = await handler(request)
            elapsed = (time.monotonic() - start) * 1000
            logger.info(
                "request method=%s path=%s status=%d elapsed_ms=%.1f client=%s",
                request.method, request.path, response.status, elapsed, request.remote,
            )
            return response
        except web.HTTPException as exc:
            elapsed = (time.monotonic() - start) * 1000
            logger.warning(
                "request method=%s path=%s status=%d elapsed_ms=%.1f client=%s",
                request.method, request.path, exc.status, elapsed, request.remote,
            )
            raise
    return middleware
