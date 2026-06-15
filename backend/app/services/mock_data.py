"""In-memory mock implementation of the Marzban client for offline/demo use.

Mirrors the subset of MarzbanClient that the panel relies on. Generates a
stable set of fake users, nodes and system stats, and synthesizes access-log
lines so the IP-limit worker can be exercised without a real Marzban.
"""

from __future__ import annotations

import asyncio
import random
import time
from typing import AsyncIterator

_SERVICE_NAMES = [
    "hfZQWq", "Vnoid-Grm11", "Mehdi-12", "Agha-Frdin", "betzan5995",
    "Reza-Pro", "Sara-VIP", "test-user", "noNote-svc", "unlimited-x",
]

_STATUSES = ["active", "active", "active", "disabled", "limited", "expired", "on_hold"]


def _make_users() -> list[dict]:
    users: list[dict] = []
    for i, name in enumerate(_SERVICE_NAMES):
        uid = 1000 + i
        status = _STATUSES[i % len(_STATUSES)]
        unlimited = i % 3 == 0
        data_limit = 0 if unlimited else (50 + i * 10) * 1024**3
        used = int(data_limit * random.uniform(0.1, 0.95)) if data_limit else random.randint(1, 80) * 1024**3
        note = ""
        if name != "noNote-svc":
            allowed = 1 if i % 2 == 0 else 2
            note = f'{{"name": "{name}", "id": {5000000000 + i}, "user": {allowed}}}'
        users.append(
            {
                "username": f"{uid}.{name}",
                "status": status,
                "used_traffic": used,
                "lifetime_used_traffic": used + random.randint(0, 20) * 1024**3,
                "data_limit": data_limit,
                "expire": int(time.time()) + (i - 3) * 86400,
                "online_at": "2026-05-28T00:00:00",
                "online_count": random.randint(0, 4),
                "admin": {"username": "sudo"},
                "note": note,
                "proxies": {"vless": {}, "vmess": {}} if i % 2 == 0 else {"trojan": {}},
                "inbounds": {
                    "vless": ["VLESS TCP REALITY"],
                    "vmess": ["VMESS WS"],
                } if i % 2 == 0 else {"trojan": ["TROJAN TCP"]},
                "subscription_url": f"/sub/{uid}.{name}/token",
            }
        )
    return users


class MockMarzbanClient:
    def __init__(self, *args, **kwargs) -> None:
        self.base_url = "mock://localhost"
        self.verify_ssl = True
        self._token = "mock-token"
        self._users = {u["username"]: u for u in _make_users()}

    @property
    def token(self) -> str | None:
        return self._token

    async def login(self) -> str:
        return self._token

    async def close(self) -> None:
        return None

    async def get_system(self) -> dict:
        active = sum(1 for u in self._users.values() if u["status"] == "active")
        return {
            "version": "0.8.4-mock",
            "mem_total": 8 * 1024**3,
            "mem_used": int(random.uniform(2, 5) * 1024**3),
            "cpu_cores": 4,
            "cpu_usage": round(random.uniform(5, 65), 1),
            "total_user": len(self._users),
            "users_active": active,
            "online_users": sum(1 for u in self._users.values() if u["online_count"] > 0),
            "incoming_bandwidth": random.randint(10, 900) * 1024**2,
            "outgoing_bandwidth": random.randint(10, 900) * 1024**2,
            "incoming_bandwidth_speed": random.randint(1, 50) * 1024**2,
            "outgoing_bandwidth_speed": random.randint(1, 50) * 1024**2,
        }

    async def get_core(self) -> dict:
        return {"version": "1.8.10-mock", "started": True, "logs_websocket": "/api/core/logs"}

    async def get_core_config(self) -> dict:
        return {"log": {"loglevel": "warning"}, "inbounds": [], "outbounds": []}

    async def get_users(self, offset=0, limit=100, status=None, search=None, sort=None) -> dict:
        items = list(self._users.values())
        if status:
            items = [u for u in items if u["status"] == status]
        if search:
            items = [u for u in items if search.lower() in u["username"].lower()]
        total = len(items)
        return {"users": items[offset: offset + limit], "total": total}

    async def get_all_users(self, page_size: int = 200) -> list[dict]:
        # Re-randomize online counts each poll so the UI feels live.
        for u in self._users.values():
            u["online_count"] = random.randint(0, 4)
        return list(self._users.values())

    async def get_user(self, username: str) -> dict:
        if username not in self._users:
            from app.services.marzban_client import MarzbanError

            raise MarzbanError(f"user not found: {username}")
        return self._users[username]

    async def update_user(self, username: str, payload: dict) -> dict:
        self._users[username].update(payload)
        return self._users[username]

    async def set_user_status(self, username: str, status: str) -> dict:
        return await self.update_user(username, {"status": status})

    async def reset_user_usage(self, username: str) -> dict:
        self._users[username]["used_traffic"] = 0
        return self._users[username]

    async def get_user_usage(self, username: str) -> dict:
        return {"username": username, "usages": []}

    async def get_users_usage(self) -> dict:
        return {"usages": []}

    async def get_nodes(self) -> list[dict]:
        return [
            {"id": 1, "name": "Main", "status": "connected", "xray_version": "1.8.10",
             "usage_coefficient": 1.0, "address": "10.0.0.1"},
            {"id": 25, "name": "NL-Edge", "status": "connected", "xray_version": "1.8.10",
             "usage_coefficient": 1.5, "address": "10.0.0.25"},
            {"id": 7, "name": "DE-Backup", "status": "error", "xray_version": "1.8.4",
             "usage_coefficient": 1.0, "address": "10.0.0.7"},
        ]

    async def get_nodes_usage(self) -> dict:
        return {"usages": [
            {"node_id": 1, "node_name": "Main", "uplink": 5 * 1024**3, "downlink": 20 * 1024**3},
            {"node_id": 25, "node_name": "NL-Edge", "uplink": 8 * 1024**3, "downlink": 30 * 1024**3},
        ]}

    def node_logs_ws_url(self, node_id: int, interval: int = 1) -> str:
        return f"ws://mock/api/node/{node_id}/logs?interval={interval}&token=mock"

    async def stream_node_logs(self, node_id: int, interval: int = 1) -> AsyncIterator[str]:
        """Emit synthetic access-log lines, occasionally over-limit for a service."""
        public_ips = ["2.180.29.76", "83.123.187.225", "89.199.28.28", "217.218.29.108",
                      "5.112.30.11", "151.240.8.9"]
        while True:
            user = random.choice(list(self._users.values()))
            email = user["username"]
            n = random.randint(1, 3)
            for _ in range(n):
                ip = random.choice(public_ips)
                port = random.randint(20000, 60000)
                ts = time.strftime("%Y/%m/%d %H:%M:%S")
                yield (
                    f"{ts}.000000 from {ip}:{port} accepted "
                    f"tcp:149.154.167.223:443 [Netherlands >> DIRECT] email: {email}"
                )
            await asyncio.sleep(interval)
