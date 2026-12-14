import asyncio

from circus.guard import LocalOnly


def _call(headers):
    seen = {}

    async def app(scope, receive, send):
        seen["passed"] = True

    sent = []

    async def send(msg):
        sent.append(msg)

    scope = {"type": "http", "headers": [(k.encode(), v.encode()) for k, v in headers.items()]}
    asyncio.run(LocalOnly(app, 17608)(scope, None, send))
    return seen.get("passed", False), sent


def test_own_pages_pass():
    assert _call({"host": "127.0.0.1:17608"})[0]
    assert _call({"host": "localhost:17608", "origin": "http://localhost:17608"})[0]


def test_other_sites_are_refused():
    ok, sent = _call({"host": "127.0.0.1:17608", "origin": "https://evil.example"})
    assert not ok and sent[0]["status"] == 403
    assert not _call({"host": "evil.example:17608"})[0]          # DNS rebinding
