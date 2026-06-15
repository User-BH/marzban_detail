"""Background worker manager: node-log listeners + IP-limit evaluation loop."""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy import select

from app.config import settings
from app.database import SessionLocal
from app.models import IpLimitService
from app.services import audit
from app.services.ip_limit_service import (
    apply_decision,
    config_from_dict,
    get_notifier,
    state_from_row,
    sync_services,
)
from app.services.ip_limit_engine import decide
from app.services.log_parser import LogParser, is_private_ip
from app.services.masking import mask_text
from app.services.runtime import runtime
from app.services.settings_service import get_ip_limit_config, get_log_config

logger = logging.getLogger("workers")


class WorkerManager:
    def __init__(self) -> None:
        self._tasks: list[asyncio.Task] = []
        self._node_listeners: dict[int, asyncio.Task] = {}
        self._running = False

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._tasks = [
            asyncio.create_task(self._node_supervisor(), name="node-supervisor"),
            asyncio.create_task(self._ip_limit_loop(), name="ip-limit-loop"),
        ]
        logger.info("workers started")

    async def stop(self) -> None:
        self._running = False
        for t in self._tasks + list(self._node_listeners.values()):
            t.cancel()
        await asyncio.gather(*self._tasks, *self._node_listeners.values(),
                             return_exceptions=True)
        self._tasks.clear()
        self._node_listeners.clear()

    # --- Node log listeners ----------------------------------------------
    async def _node_supervisor(self) -> None:
        """Discover nodes and (re)spawn a log listener per node."""
        while self._running:
            try:
                async with SessionLocal() as db:
                    client = await runtime.get_or_build_client(db)
                if client is None:
                    await asyncio.sleep(10)
                    continue
                try:
                    nodes = await client.get_nodes()
                except Exception:
                    nodes = [{"id": 0, "name": "core"}]
                node_ids = {int(n.get("id", 0)) for n in nodes}
                # Spawn listeners for new nodes.
                for nid in node_ids:
                    if nid not in self._node_listeners or self._node_listeners[nid].done():
                        self._node_listeners[nid] = asyncio.create_task(
                            self._listen_node(nid), name=f"node-log-{nid}"
                        )
            except Exception as exc:  # noqa: BLE001
                logger.warning("node supervisor error: %s", exc)
            await asyncio.sleep(30)

    async def _listen_node(self, node_id: int) -> None:
        backoff = 2
        while self._running:
            try:
                async with SessionLocal() as db:
                    client = await runtime.get_or_build_client(db)
                    log_cfg = await get_log_config(db)
                if client is None:
                    await asyncio.sleep(5)
                    continue
                parser = LogParser(log_cfg.get("patterns") or {})
                async for line in client.stream_node_logs(node_id, interval=1):
                    await self._handle_log_line(node_id, line, parser, log_cfg)
                backoff = 2
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                logger.debug("node %s log stream error: %s", node_id, exc)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 60)

    async def _handle_log_line(self, node_id, line, parser, log_cfg) -> None:
        parsed = parser.parse(line)
        if parsed.service_name and parsed.source_ip:
            count_private = False  # default; per-service override handled in loop
            if not is_private_ip(parsed.source_ip) or count_private:
                await runtime.online_tracker.record(
                    parsed.service_name, parsed.source_ip,
                    port=parsed.source_port, node_id=node_id,
                )
        masked = mask_text(
            line,
            tokens=log_cfg.get("mask_tokens", True),
            uuids=log_cfg.get("mask_uuids", True),
            subscription=log_cfg.get("mask_subscription_links", True),
        )
        await runtime.log_broadcaster.publish(
            {"node_id": node_id, "line": masked, "parsed": parsed.as_dict()}
        )

    # --- IP-limit evaluation loop ----------------------------------------
    async def _ip_limit_loop(self) -> None:
        while self._running:
            try:
                await self._evaluate_once()
            except Exception as exc:  # noqa: BLE001
                logger.warning("ip-limit loop error: %s", exc)
            await asyncio.sleep(settings.ip_limit_tick_seconds)

    async def _evaluate_once(self) -> None:
        async with SessionLocal() as db:
            cfg_dict = await get_ip_limit_config(db)
            client = await runtime.get_or_build_client(db)
            if client is None:
                return
            cfg = config_from_dict(cfg_dict)

            # Keep service rows in sync with Marzban notes.
            try:
                users = await client.get_all_users()
                await sync_services(db, users)
            except Exception as exc:  # noqa: BLE001
                logger.debug("sync services failed: %s", exc)

            notifier = await get_notifier(db)
            rows = (await db.execute(select(IpLimitService))).scalars().all()
            for row in rows:
                svc_key = row.service_name or row.marzban_username
                ips = await runtime.online_tracker.unique_ips(svc_key)
                row.last_connected_ips_json = ips
                if ips:
                    from app.models import utcnow

                    row.last_seen_at = utcnow()
                state = state_from_row(row, len(ips))
                decision = decide(state, cfg)
                if decision.value != "none":
                    await runtime.event_broadcaster.publish(
                        {"service": svc_key, "decision": decision.value, "ips": ips}
                    )
                    await apply_decision(db, client, row, decision, cfg, ips, notifier)
            await db.commit()


worker_manager = WorkerManager()
