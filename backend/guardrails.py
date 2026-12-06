"""Public-demo origin checks, bounded process-local quotas and safe request logs.

Quotas reset with the process; they are not authentication or a billing cap.
"""
import json
import logging
import math
import os
import threading
import time
from collections import deque
from urllib.parse import urlsplit
from uuid import uuid4

from starlette.responses import JSONResponse

log = logging.getLogger("retailiq.requests")
if not log.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    log.addHandler(handler)
log.setLevel(logging.INFO)
log.propagate = False


class RequestBudget:
    def __init__(self, per_client=20, total=60, extraction=8, window=3600, clock=time.monotonic):
        self.limits = per_client, total, extraction
        self.window, self.clock = window, clock
        self.lock = threading.Lock()
        self.events = {}

    def reset(self):
        with self.lock:
            self.events.clear()

    def allow(self, client, extraction=False):
        now = self.clock()
        keys = [("client:"+client, self.limits[0]), ("global", self.limits[1])]
        if extraction:
            keys.append(("extraction", self.limits[2]))
        with self.lock:
            for key in list(self.events):
                queue = self.events[key]
                while queue and queue[0] <= now-self.window:
                    queue.popleft()
                if not queue:
                    del self.events[key]
            if len(self.events) >= 1024 and "client:"+client not in self.events:
                return False, self.window
            for key, maximum in keys:
                queue = self.events.get(key, ())
                if len(queue) >= maximum:
                    return False, max(1, math.ceil(self.window-(now-queue[0])))
            for key, _ in keys:
                self.events.setdefault(key, deque()).append(now)
        return True, 0


budget = RequestBudget(
    per_client=max(1, int(os.getenv("RETAILIQ_PAID_REQUESTS_PER_CLIENT", "20"))),
    total=max(1, int(os.getenv("RETAILIQ_PAID_REQUESTS_PER_HOUR", "60"))),
    extraction=max(1, int(os.getenv("RETAILIQ_EXTRACTIONS_PER_HOUR", "8"))),
)


class PublicDemoGuardrails:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] not in {"http", "websocket"}:
            return await self.app(scope, receive, send)
        headers = {k.decode("latin1").lower(): v.decode("latin1") for k, v in scope.get("headers", [])}
        websocket = scope["type"] == "websocket"
        mutation = websocket or scope.get("method") in {"POST", "PUT", "PATCH", "DELETE"}
        origin = headers.get("origin")
        try:
            parsed = urlsplit(origin) if origin else None
            origin_ok = parsed is None or (parsed.scheme in {"http", "https"} and parsed.netloc.lower() == headers.get("host", "").lower())
        except ValueError:
            origin_ok = False
        path = scope.get("path", "")
        paid = websocket or (scope.get("method") == "POST" and path.startswith(("/api/ingest/", "/api/feedback/")))
        allowed, retry = True, 0
        if paid and origin_ok:
            # Do not trust a client-supplied forwarded-IP header. Global quota also
            # bounds requests when a trusted proxy reports a shared client address.
            allowed, retry = budget.allow(str((scope.get("client") or ("unknown",))[0]), path.startswith("/api/ingest/"))
        if websocket:
            if not origin_ok or not allowed:
                await send({"type": "websocket.close", "code": 1008, "reason": "Origin or demo quota restriction"})
                return
            return await self.app(scope, receive, send)
        request_id = uuid4().hex
        started, status = time.perf_counter(), 500

        async def instrumented(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                message["headers"] = list(message.get("headers", []))+[
                    (b"x-request-id", request_id.encode()), (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"strict-origin-when-cross-origin")]
            await send(message)

        try:
            if mutation and not origin_ok:
                await JSONResponse({"detail": "Use this app from its own site."}, status_code=403)(scope, receive, instrumented)
            elif not allowed:
                await JSONResponse({"detail": "The shared demo request allowance is temporarily exhausted. Please retry later."}, status_code=429, headers={"Retry-After": str(retry)})(scope, receive, instrumented)
            else:
                await self.app(scope, receive, instrumented)
        finally:
            category = "/".join(path.split("/")[:3]) if path.startswith("/api/") else "static"
            log.info(json.dumps({"event": "http_request", "request_id": request_id, "method": scope.get("method"), "category": category,
                                 "status": status, "elapsed_ms": round((time.perf_counter()-started)*1000, 2)}))
