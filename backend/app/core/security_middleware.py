"""Baseline HTTP protections. In-memory limits are single-process only."""
from __future__ import annotations
import json
import time
from collections import defaultdict, deque
from threading import Lock
from uuid import uuid4

class SecurityMiddleware:
    def __init__(self, app, *, max_body_bytes: int = 12 * 1024 * 1024,
                 general_limit: int = 120, auth_limit: int = 20, window_seconds: int = 60):
        self.app = app
        self.max_body_bytes = max_body_bytes
        self.general_limit = general_limit
        self.auth_limit = auth_limit
        self.window_seconds = window_seconds
        self.hits: dict[str, deque] = defaultdict(deque)
        self.lock = Lock()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        length = headers.get(b"content-length")
        if length:
            try:
                if int(length) > self.max_body_bytes:
                    await self._respond(send, 413, {"detail": "Request body is too large"})
                    return
            except ValueError:
                await self._respond(send, 400, {"detail": "Invalid Content-Length"})
                return
        path = scope.get("path", "")
        client = scope.get("client") or ("unknown", 0)
        ip = str(client[0])
        limit = self.auth_limit if path.endswith(("/login", "/register", "/verify", "/orders")) else self.general_limit
        key = f"{ip}:{path.split('/')[1] if path.startswith('/') else path}"
        now = time.monotonic()
        with self.lock:
            bucket = self.hits[key]
            while bucket and now - bucket[0] >= self.window_seconds:
                bucket.popleft()
            if len(bucket) >= limit:
                await self._respond(send, 429, {"detail": "Too many requests. Please retry later."}, [(b"retry-after", str(self.window_seconds).encode())])
                return
            bucket.append(now)

        request_id = headers.get(b"x-request-id", str(uuid4()).encode())
        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                response_headers = list(message.get("headers", []))
                response_headers.extend([
                    (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"),
                    (b"referrer-policy", b"strict-origin-when-cross-origin"),
                    (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
                    (b"cache-control", b"no-store"),
                    (b"x-request-id", request_id),
                ])
                if headers.get(b"x-forwarded-proto") == b"https" or scope.get("scheme") == "https":
                    response_headers.append((b"strict-transport-security", b"max-age=31536000; includeSubDomains"))
                message["headers"] = response_headers
            await send(message)
        await self.app(scope, receive, send_with_headers)

    async def _respond(self, send, status: int, body: dict, extra_headers=None):
        payload = json.dumps(body).encode()
        headers = [(b"content-type", b"application/json"), (b"content-length", str(len(payload)).encode()),
                   (b"cache-control", b"no-store"), (b"x-content-type-options", b"nosniff")]
        headers.extend(extra_headers or [])
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": payload})
