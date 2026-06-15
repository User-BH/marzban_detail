"""Async client for the official Marzban REST/WebSocket API.

Designed to degrade gracefully: when an endpoint is missing on the installed
Marzban version, methods raise FeatureUnavailable instead of crashing, and
callers disable the corresponding feature flag.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, AsyncIterator

import httpx


class MarzbanError(Exception):
    pass


class MarzbanAuthError(MarzbanError):
    pass


class FeatureUnavailable(MarzbanError):
    """Raised when the installed Marzban version lacks an endpoint."""

    def __init__(self, feature: str) -> None:
        super().__init__(f"feature unavailable: {feature}")
        self.feature = feature


class MarzbanClient:
    def __init__(
        self,
        base_url: str,
        username: str | None = None,
        password: str | None = None,
        token: str | None = None,
        verify_ssl: bool = True,
        timeout: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self._token = token
        self.verify_ssl = verify_ssl
        self.timeout = timeout
        self._client: httpx.AsyncClient | None = None
        self._lock = asyncio.Lock()

    @property
    def token(self) -> str | None:
        return self._token

    async def _http(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                verify=self.verify_ssl,
                timeout=self.timeout,
            )
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    # --- Auth -------------------------------------------------------------
    async def login(self) -> str:
        if not self.username or not self.password:
            raise MarzbanAuthError("username/password required to obtain token")
        client = await self._http()
        resp = await client.post(
            "/api/admin/token",
            data={"username": self.username, "password": self.password},
        )
        if resp.status_code in (401, 403):
            raise MarzbanAuthError("invalid Marzban credentials")
        resp.raise_for_status()
        data = resp.json()
        self._token = data.get("access_token")
        if not self._token:
            raise MarzbanAuthError("no access_token in response")
        return self._token

    async def _ensure_token(self) -> None:
        if not self._token and self.username and self.password:
            async with self._lock:
                if not self._token:
                    await self.login()

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"} if self._token else {}

    async def _request(
        self, method: str, path: str, *, retry_auth: bool = True, **kwargs: Any
    ) -> httpx.Response:
        await self._ensure_token()
        client = await self._http()
        resp = await client.request(method, path, headers=self._headers(), **kwargs)
        if resp.status_code in (401, 403) and retry_auth and self.username:
            self._token = None
            await self._ensure_token()
            resp = await client.request(method, path, headers=self._headers(), **kwargs)
        if resp.status_code == 404:
            raise FeatureUnavailable(f"{method} {path}")
        if resp.status_code in (401, 403):
            raise MarzbanAuthError(f"unauthorized: {method} {path}")
        resp.raise_for_status()
        return resp

    # --- System / core ----------------------------------------------------
    async def get_system(self) -> dict:
        return (await self._request("GET", "/api/system")).json()

    async def get_core(self) -> dict:
        return (await self._request("GET", "/api/core")).json()

    async def get_core_config(self) -> dict:
        return (await self._request("GET", "/api/core/config")).json()

    # --- Users ------------------------------------------------------------
    async def get_users(
        self,
        offset: int = 0,
        limit: int = 100,
        status: str | None = None,
        search: str | None = None,
        sort: str | None = None,
    ) -> dict:
        params: dict[str, Any] = {"offset": offset, "limit": limit}
        if status:
            params["status"] = status
        if search:
            params["search"] = search
        if sort:
            params["sort"] = sort
        return (await self._request("GET", "/api/users", params=params)).json()

    async def get_all_users(self, page_size: int = 200) -> list[dict]:
        """Fetch every user across pages."""
        offset = 0
        out: list[dict] = []
        while True:
            data = await self.get_users(offset=offset, limit=page_size)
            batch = data.get("users", [])
            out.extend(batch)
            total = data.get("total", len(out))
            offset += page_size
            if offset >= total or not batch:
                break
        return out

    async def get_user(self, username: str) -> dict:
        return (await self._request("GET", f"/api/user/{username}")).json()

    async def update_user(self, username: str, payload: dict) -> dict:
        return (
            await self._request("PUT", f"/api/user/{username}", json=payload)
        ).json()

    async def set_user_status(self, username: str, status: str) -> dict:
        """Enable/disable a user via status field."""
        return await self.update_user(username, {"status": status})

    async def reset_user_usage(self, username: str) -> dict:
        return (
            await self._request("POST", f"/api/user/{username}/reset")
        ).json()

    async def get_user_usage(self, username: str) -> dict:
        return (await self._request("GET", f"/api/user/{username}/usage")).json()

    async def get_users_usage(self) -> dict:
        return (await self._request("GET", "/api/users/usage")).json()

    # --- Nodes ------------------------------------------------------------
    async def get_nodes(self) -> list[dict]:
        return (await self._request("GET", "/api/nodes")).json()

    async def get_nodes_usage(self) -> dict:
        return (await self._request("GET", "/api/nodes/usage")).json()

    # --- Log websockets ---------------------------------------------------
    def core_logs_ws_url(self, interval: int = 1) -> str:
        return self._ws_url("/api/core/logs", interval)

    def node_logs_ws_url(self, node_id: int, interval: int = 1) -> str:
        return self._ws_url(f"/api/node/{node_id}/logs", interval)

    def _ws_url(self, path: str, interval: int) -> str:
        scheme = "wss" if self.base_url.startswith("https") else "ws"
        host = self.base_url.split("://", 1)[-1]
        token = self._token or ""
        return f"{scheme}://{host}{path}?interval={interval}&token={token}"

    async def stream_node_logs(
        self, node_id: int, interval: int = 1
    ) -> AsyncIterator[str]:
        """Yield raw log lines from a node's WebSocket log endpoint."""
        import websockets  # local import keeps optional dep lazy

        await self._ensure_token()
        url = self.node_logs_ws_url(node_id, interval)
        ssl_ctx = None if self.verify_ssl else _insecure_ssl()
        async with websockets.connect(url, ssl=ssl_ctx, ping_interval=20) as ws:
            async for message in ws:
                if isinstance(message, bytes):
                    message = message.decode("utf-8", errors="replace")
                for line in message.splitlines():
                    if line.strip():
                        yield line


def _insecure_ssl():
    import ssl

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def token_expired(expires_at: datetime | None) -> bool:
    if expires_at is None:
        return True
    return datetime.now(timezone.utc) >= expires_at
