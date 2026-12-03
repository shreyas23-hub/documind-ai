import asyncio
from app.core.security_middleware import SecurityMiddleware


async def call_middleware(middleware, *, headers=None, path="/api/v1/test", client=("10.0.0.1", 1234), scheme="http"):
    sent = []
    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}
    async def send(message):
        sent.append(message)
    scope = {
        "type": "http", "method": "GET", "path": path,
        "headers": headers or [], "client": client, "scheme": scheme,
    }
    await middleware(scope, receive, send)
    return sent


async def ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def test_request_id_is_preserved_when_supplied():
    sent = asyncio.run(call_middleware(
        SecurityMiddleware(ok_app),
        headers=[(b"x-request-id", b"qa-request-123")],
    ))
    headers = dict(sent[0]["headers"])
    assert headers[b"x-request-id"] == b"qa-request-123"


def test_http_request_does_not_receive_hsts():
    sent = asyncio.run(call_middleware(SecurityMiddleware(ok_app), scheme="http"))
    headers = dict(sent[0]["headers"])
    assert b"strict-transport-security" not in headers


def test_rate_limit_isolated_by_client_address():
    middleware = SecurityMiddleware(ok_app, general_limit=1)
    first = asyncio.run(call_middleware(middleware, client=("10.0.0.1", 1)))
    second = asyncio.run(call_middleware(middleware, client=("10.0.0.2", 1)))
    assert first[0]["status"] == 200
    assert second[0]["status"] == 200
