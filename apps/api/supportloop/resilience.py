"""Bounded request admission and durable combined provider dispatch reservations."""

import hashlib
import hmac
import os
import secrets
import threading
import time

from starlette.responses import JSONResponse
from .provider import ProviderFailure


class RequestLimiter:
    def __init__(
        self,
        clock=time.monotonic,
        global_limit=300,
        network_limit=120,
        owner_limit=90,
        capacity=4096,
    ):
        self.clock = clock
        self.limits = (global_limit, network_limit, owner_limit)
        self.capacity = capacity
        self.buckets = {}
        self.lock = threading.Lock()
        self.salt = secrets.token_bytes(32)

    def check(self, host, token, *, voice=False):
        window = int(self.clock() // 60)
        network = hmac.new(
            self.salt, (host or "unknown").encode(), hashlib.sha256
        ).hexdigest()
        owner = hashlib.sha256(token.encode()).hexdigest() if len(token) == 64 else None
        keys = [("global", self.limits[0]), ("network:" + network, self.limits[1])]
        if owner:
            keys.append(("owner:" + owner, self.limits[2]))
        if voice:
            keys.append(("voice:" + str(owner or network), 4))
        with self.lock:
            self.buckets = {k: v for k, v in self.buckets.items() if v[0] == window}
            if (
                len(self.buckets) + sum(k not in self.buckets for k, _ in keys)
                > self.capacity
            ):
                return 60
            if any(self.buckets.get(k, (window, 0))[1] >= limit for k, limit in keys):
                return max(1, 60 - int(self.clock() % 60))
            for key, _ in keys:
                self.buckets[key] = (window, self.buckets.get(key, (window, 0))[1] + 1)
        return 0


def reserve_dispatch(db, kind, items=0, limit=None):
    limit = (
        min(100, max(1, int(os.getenv("MODEL_REQUESTS_PER_DAY", "100"))))
        if limit is None
        else limit
    )
    result = db.execute(
        "SELECT supportloop.reserve_dispatch(%s,%s,%s,%s) AS result",
        (kind, limit, limit, items),
    ).fetchone()["result"]
    if result == "minute_limit":
        raise ProviderFailure("rate_limit")
    return result == "reserved"


class BodyLimitMiddleware:
    """Enforce actual bytes, including requests without Content-Length."""

    def __init__(self, app, limit=20000):
        self.app = app
        self.limit = limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("POST", "PUT", "PATCH"):
            return await self.app(scope, receive, send)
        import asyncio

        parts = []
        size = 0
        try:
            async with asyncio.timeout(10):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    size += len(chunk)
                    if size > self.limit:
                        return await JSONResponse(
                            {"detail": "Request too large."}, status_code=413
                        )(scope, receive, send)
                    parts.append(chunk)
                    if not message.get("more_body"):
                        break
        except TimeoutError:
            return await JSONResponse(
                {"detail": "Request body timed out."}, status_code=408
            )(scope, receive, send)
        body = b"".join(parts)
        used = False

        async def buffered():
            nonlocal used
            if not used:
                used = True
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()

        return await self.app(scope, buffered, send)


def usage(db):
    row = db.execute(
        "SELECT * FROM supportloop.dispatch_budget WHERE day=(now() AT TIME ZONE 'America/Los_Angeles')::date"
    ).fetchone()
    limit = min(100, max(1, int(os.getenv("MODEL_REQUESTS_PER_DAY", "100"))))
    return {
        "limit": limit,
        "reserved": row["total_calls"] if row else 0,
        "text_calls": row["text_calls"] if row else 0,
        "embedding_batches": row["embedding_calls"] if row else 0,
        "known_embedding_items": row["embedding_items_known"] if row else 0,
        "legacy_embedding_batches": row["legacy_embedding_calls"] if row else 0,
        "resets": "Midnight Pacific",
        "unit": "outbound provider dispatch reservations (failed attempts remain counted); embedding batch items tracked separately",
    }


def retention_enabled(db):
    ready = db.execute(
        "SELECT to_regprocedure('supportloop.cleanup_expired(integer)') IS NOT NULL AND to_regclass('cron.job') IS NOT NULL AS ready"
    ).fetchone()["ready"]
    if not ready:
        return False
    return db.execute(
        "SELECT EXISTS(SELECT 1 FROM cron.job WHERE jobname='supportloop-retention' AND active AND schedule='*/5 * * * *' AND command='SELECT supportloop.cleanup_expired(200)') AS enabled"
    ).fetchone()["enabled"]
