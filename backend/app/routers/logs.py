from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.security import decode_session_token
from app.database import get_db
from app.deps import CurrentAdmin, get_current_admin
from app.models import OnlineIpSnapshot
from app.services.runtime import runtime

router = APIRouter(prefix="/logs", tags=["logs"])


def _matches(payload: dict, filters: dict) -> bool:
    line = (payload.get("line") or "").lower()
    parsed = payload.get("parsed") or {}
    if filters.get("node") and str(payload.get("node_id")) != str(filters["node"]):
        return False
    if filters.get("ip") and filters["ip"] not in line:
        return False
    if filters.get("email"):
        email = (parsed.get("email") or "").lower()
        if filters["email"].lower() not in email:
            return False
    if filters.get("username") or filters.get("service"):
        needle = (filters.get("username") or filters.get("service")).lower()
        svc = (parsed.get("service_name") or "").lower()
        if needle not in svc and needle not in line:
            return False
    if filters.get("level") and filters["level"].lower() not in line:
        return False
    return True


@router.websocket("/stream")
async def stream_logs(websocket: WebSocket):
    # Authenticate via cookie or ?token= query param.
    token = websocket.cookies.get(settings.session_cookie_name) or websocket.query_params.get("token")
    if not token or not decode_session_token(token):
        await websocket.close(code=4401)
        return
    await websocket.accept()

    filters = {
        k: websocket.query_params.get(k)
        for k in ("node", "ip", "email", "username", "service", "level")
        if websocket.query_params.get(k)
    }

    queue = runtime.log_broadcaster.subscribe()
    try:
        while True:
            payload = await queue.get()
            if _matches(payload, filters):
                await websocket.send_text(json.dumps(payload, ensure_ascii=False))
    except WebSocketDisconnect:
        pass
    except asyncio.CancelledError:
        pass
    finally:
        runtime.log_broadcaster.unsubscribe(queue)


@router.get("/snapshots")
async def recent_snapshots(
    limit: int = Query(200, le=2000),
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(
            select(OnlineIpSnapshot).order_by(desc(OnlineIpSnapshot.seen_at)).limit(limit)
        )
    ).scalars().all()
    return [
        {
            "service_name": r.service_name,
            "node_id": r.node_id,
            "ip": r.ip,
            "port": r.port,
            "destination": r.destination,
            "email": r.email,
            "seen_at": r.seen_at.isoformat() if r.seen_at else None,
        }
        for r in rows
    ]
