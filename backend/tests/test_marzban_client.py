import httpx
import pytest

from app.services.marzban_client import (
    FeatureUnavailable,
    MarzbanAuthError,
    MarzbanClient,
)


def _client_with_handler(handler):
    transport = httpx.MockTransport(handler)
    client = MarzbanClient(base_url="https://mz.example", token="t")
    client._client = httpx.AsyncClient(transport=transport, base_url="https://mz.example")
    return client


@pytest.mark.asyncio
async def test_404_raises_feature_unavailable():
    def handler(request):
        return httpx.Response(404, json={"detail": "not found"})

    client = _client_with_handler(handler)
    with pytest.raises(FeatureUnavailable):
        await client.get_nodes_usage()
    await client.close()


@pytest.mark.asyncio
async def test_401_without_credentials_raises_auth_error():
    def handler(request):
        return httpx.Response(401, json={"detail": "unauthorized"})

    client = _client_with_handler(handler)
    with pytest.raises(MarzbanAuthError):
        await client.get_system()
    await client.close()


@pytest.mark.asyncio
async def test_login_missing_credentials():
    client = MarzbanClient(base_url="https://mz.example")
    with pytest.raises(MarzbanAuthError):
        await client.login()


@pytest.mark.asyncio
async def test_get_users_pagination():
    pages = [
        {"users": [{"username": "a"}, {"username": "b"}], "total": 3},
        {"users": [{"username": "c"}], "total": 3},
    ]
    calls = {"n": 0}

    def handler(request):
        idx = calls["n"]
        calls["n"] += 1
        return httpx.Response(200, json=pages[min(idx, len(pages) - 1)])

    client = _client_with_handler(handler)
    users = await client.get_all_users(page_size=2)
    assert [u["username"] for u in users] == ["a", "b", "c"]
    await client.close()


def test_ws_url_builds_wss_and_token():
    client = MarzbanClient(base_url="https://x24.example", token="SECRET")
    url = client.node_logs_ws_url(25, interval=1)
    assert url == "wss://x24.example/api/node/25/logs?interval=1&token=SECRET"
