import asyncio
from app.core.security_middleware import SecurityMiddleware

async def invoke(app, headers=None, path="/api/v1/demo", client=("127.0.0.1", 1234)):
    sent = []
    async def receive(): return {"type": "http.request", "body": b"", "more_body": False}
    async def send(message): sent.append(message)
    scope = {"type": "http", "method": "GET", "path": path, "headers": headers or [], "client": client, "scheme": "https"}
    await app(scope, receive, send)
    return sent

async def ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})

def test_security_headers_added():
    sent = asyncio.run(invoke(SecurityMiddleware(ok_app)))
    headers = dict(sent[0]["headers"])
    assert headers[b"x-frame-options"] == b"DENY"
    assert headers[b"x-content-type-options"] == b"nosniff"
    assert b"strict-transport-security" in headers
    assert b"x-request-id" in headers

def test_oversized_content_length_rejected():
    sent = asyncio.run(invoke(SecurityMiddleware(ok_app, max_body_bytes=10), [(b"content-length", b"11")]))
    assert sent[0]["status"] == 413

def test_rate_limit_returns_429():
    middleware = SecurityMiddleware(ok_app, general_limit=1)
    asyncio.run(invoke(middleware))
    sent = asyncio.run(invoke(middleware))
    assert sent[0]["status"] == 429
