"""Process-wide runtime state: Marzban client, online-IP tracker, broadcasters.

Kept deliberately simple (in-memory) for the MVP. For multi-process production
deployments these would move to Redis, but the interfaces here are the seam.
"""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.crypto import decrypt
from app.models import MarzbanConnection
from app.services.marzban_client import MarzbanClient
from app.services.mock_data import MockMarzbanClient


@dataclass
class _IpSeen:
    ip: str
    last_seen: float
    port: int | None = None
    node_id: int | None = None


class OnlineTracker:
    """Rolling-window tracker of unique source IPs per service name."""

    def __init__(self, window_seconds: int) -> None:
        self.window_seconds = window_seconds
        self._by_service: dict[str, dict[str, _IpSeen]] = defaultdict(dict)
        self._lock = asyncio.Lock()

    async def record(
        self, service_name: str, ip: str, port: int | None = None, node_id: int | None = None
    ) -> None:
        async with self._lock:
            self._by_service[service_name][ip] = _IpSeen(
                ip=ip, last_seen=time.time(), port=port, node_id=node_id
            )

    def _prune(self, service_name: str) -> None:
        cutoff = time.time() - self.window_seconds
        entries = self._by_service.get(service_name, {})
        stale = [ip for ip, s in entries.items() if s.last_seen < cutoff]
        for ip in stale:
            entries.pop(ip, None)

    async def unique_ips(self, service_name: str) -> list[str]:
        async with self._lock:
            self._prune(service_name)
            return list(self._by_service.get(service_name, {}).keys())

    async def snapshot(self) -> dict[str, list[str]]:
        async with self._lock:
            out: dict[str, list[str]] = {}
            for svc in list(self._by_service.keys()):
                self._prune(svc)
                out[svc] = list(self._by_service[svc].keys())
            return out


class Broadcaster:
    """Fan-out async pub/sub for streaming log lines / events to clients."""

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue] = set()

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subscribers.discard(q)

    async def publish(self, message: Any) -> None:
        for q in list(self._subscribers):
            try:
                q.put_nowait(message)
            except asyncio.QueueFull:
                # Drop oldest to keep the stream live for slow consumers.
                try:
                    q.get_nowait()
                    q.put_nowait(message)
                except asyncio.QueueEmpty:
                    pass


@dataclass
class Runtime:
    client: MarzbanClient | MockMarzbanClient | None = None
    online_tracker: OnlineTracker = field(
        default_factory=lambda: OnlineTracker(settings.ip_limit_window_seconds)
    )
    log_broadcaster: Broadcaster = field(default_factory=Broadcaster)
    event_broadcaster: Broadcaster = field(default_factory=Broadcaster)
    stats_cache: dict[str, Any] = field(default_factory=dict)
    feature_flags: dict[str, bool] = field(default_factory=dict)

    async def get_or_build_client(
        self, db: AsyncSession
    ) -> MarzbanClient | MockMarzbanClient | None:
        if self.client is not None:
            return self.client
        if settings.mock_mode:
            self.client = MockMarzbanClient()
            return self.client

        conn = await self._load_connection(db)
        if conn is None:
            return None
        self.client = MarzbanClient(
            base_url=conn.base_url,
            username=conn.username,
            password=decrypt(conn.password_encrypted),
            token=decrypt(conn.token_encrypted),
            verify_ssl=conn.verify_ssl,
        )
        return self.client

    async def _load_connection(self, db: AsyncSession) -> MarzbanConnection | None:
        result = await db.execute(
            select(MarzbanConnection)
            .where(MarzbanConnection.is_active.is_(True))
            .order_by(MarzbanConnection.id.desc())
        )
        return result.scalars().first()

    async def reset_client(self) -> None:
        if self.client is not None:
            try:
                await self.client.close()
            except Exception:
                pass
        self.client = None


runtime = Runtime()
