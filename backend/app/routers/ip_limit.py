from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import CurrentAdmin, get_client, get_current_admin, require_sudo
from app.models import IpLimitEvent, IpLimitService
from app.schemas import GenericResult, IpLimitOverrideIn
from app.services import audit
from app.services.ip_limit_service import config_from_dict, get_notifier
from app.services.runtime import runtime
from app.services.settings_service import get_ip_limit_config
from app.services.templates import format_ip_list

router = APIRouter(prefix="/ip-limit", tags=["ip-limit"])


def _service_status(row: IpLimitService, now: datetime) -> str:
    if row.whitelisted:
        return "whitelisted"
    blocked_until = row.blocked_until
    if blocked_until is not None:
        if blocked_until.tzinfo is None:
            blocked_until = blocked_until.replace(tzinfo=timezone.utc)
        if blocked_until > now:
            return "blocked"
    if row.warning_sent_at:
        return "warning"
    allowed = row.effective_allowed_users
    ips = row.last_connected_ips_json or []
    if allowed and len(ips) > allowed:
        return "violating"
    return "ok"


@router.get("/services")
async def list_services(
    filter: str = Query("all"),
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    rows = (await db.execute(select(IpLimitService))).scalars().all()
    snapshot = await runtime.online_tracker.snapshot()
    out = []
    for r in rows:
        svc_key = r.service_name or r.marzban_username
        live_ips = snapshot.get(svc_key, [])
        status = _service_status(r, now)
        item = {
            "id": r.id,
            "marzban_username": r.marzban_username,
            "service_name": r.service_name,
            "telegram_id": r.telegram_id,
            "allowed_users": r.allowed_users,
            "override_allowed_users": r.override_allowed_users,
            "effective_allowed_users": r.effective_allowed_users,
            "enabled": r.enabled,
            "whitelisted": r.whitelisted,
            "note_valid": r.note_valid,
            "current_unique_ips": len(live_ips),
            "connected_ips": live_ips,
            "violation_count": r.violation_count,
            "warning_sent_at": r.warning_sent_at.isoformat() if r.warning_sent_at else None,
            "blocked_until": r.blocked_until.isoformat() if r.blocked_until else None,
            "last_seen_at": r.last_seen_at.isoformat() if r.last_seen_at else None,
            "current_action": r.current_action,
            "violation_status": status,
        }
        out.append(item)

    f = filter.lower()
    if f == "violating_now":
        out = [i for i in out if i["violation_status"] == "violating"]
    elif f == "warning_sent":
        out = [i for i in out if i["warning_sent_at"]]
    elif f == "blocked":
        out = [i for i in out if i["violation_status"] == "blocked"]
    elif f == "missing_telegram_id":
        out = [i for i in out if i["telegram_id"] is None]
    elif f == "invalid_note":
        out = [i for i in out if not i["note_valid"]]
    elif f == "whitelisted":
        out = [i for i in out if i["whitelisted"]]
    return {"total": len(out), "services": out}


async def _get_row(db: AsyncSession, service_id: int) -> IpLimitService:
    row = await db.get(IpLimitService, service_id)
    if row is None:
        raise HTTPException(404, "service not found")
    return row


@router.patch("/services/{service_id}", response_model=GenericResult)
async def update_service(
    service_id: int,
    payload: IpLimitOverrideIn,
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    row = await _get_row(db, service_id)
    if payload.enabled is not None:
        row.enabled = payload.enabled
    if payload.whitelisted is not None:
        row.whitelisted = payload.whitelisted
    if payload.override_allowed_users is not None:
        row.override_allowed_users = payload.override_allowed_users
    await db.commit()
    await audit.log_action(
        db, action="manual_override", target=row.marzban_username,
        detail=payload.model_dump(exclude_none=True),
        admin_id=admin.id, admin_username=admin.username,
    )
    return GenericResult(success=True)


@router.post("/services/{service_id}/unblock", response_model=GenericResult)
async def unblock_now(
    service_id: int,
    admin: CurrentAdmin = Depends(require_sudo),
    db: AsyncSession = Depends(get_db),
    client=Depends(get_client),
):
    row = await _get_row(db, service_id)
    restore = row.previous_status or "active"
    try:
        await client.set_user_status(row.marzban_username, restore)
        ok, err = True, None
    except Exception as exc:  # noqa: BLE001
        ok, err = False, str(exc)
    row.blocked_until = None
    row.warning_sent_at = None
    row.current_action = None
    await db.commit()
    await audit.log_ip_event(
        db, event_type="admin_unblock", service_name=row.service_name,
        marzban_username=row.marzban_username, telegram_id=row.telegram_id,
        success=ok, error_message=err,
    )
    await audit.log_action(
        db, action="admin_unblock", target=row.marzban_username, success=ok,
        error_message=err, admin_id=admin.id, admin_username=admin.username,
    )
    return GenericResult(success=ok, detail=err)


@router.post("/services/{service_id}/reset-violations", response_model=GenericResult)
async def reset_violations(
    service_id: int,
    admin: CurrentAdmin = Depends(require_sudo),
    db: AsyncSession = Depends(get_db),
):
    row = await _get_row(db, service_id)
    row.violation_count = 0
    await db.commit()
    await audit.log_ip_event(
        db, event_type="reset_violation_count", service_name=row.service_name,
        marzban_username=row.marzban_username,
    )
    await audit.log_action(
        db, action="reset_violation_count", target=row.marzban_username,
        admin_id=admin.id, admin_username=admin.username,
    )
    return GenericResult(success=True)


@router.post("/services/{service_id}/test-warning", response_model=GenericResult)
async def send_test_warning(
    service_id: int,
    to_user: bool = Query(False),
    admin: CurrentAdmin = Depends(require_sudo),
    db: AsyncSession = Depends(get_db),
):
    row = await _get_row(db, service_id)
    notifier = await get_notifier(db)
    if notifier is None:
        raise HTTPException(400, "telegram not configured")
    cfg = config_from_dict(await get_ip_limit_config(db))
    snapshot = await runtime.online_tracker.snapshot()
    ips = snapshot.get(row.service_name or row.marzban_username, [])
    msg = notifier.render_warning(
        service_name=row.service_name or row.marzban_username,
        grace_minutes=cfg.warning_grace_minutes,
        connected_ips=format_ip_list(ips),
    )
    if to_user:
        if not row.telegram_id:
            raise HTTPException(400, "no telegram_id for this service")
        res = await notifier.send_to_user(row.telegram_id, msg)
    else:
        res = await notifier.send_to_channel(msg)
    await audit.log_ip_event(
        db, event_type="telegram_test_sent" if res.ok else "telegram_test_failed",
        service_name=row.service_name, marzban_username=row.marzban_username,
        telegram_id=row.telegram_id, message=msg, success=res.ok, error_message=res.error,
    )
    return GenericResult(success=res.ok, detail=res.error)


@router.get("/events")
async def list_events(
    service: str | None = None,
    limit: int = Query(200, le=2000),
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    q = select(IpLimitEvent).order_by(desc(IpLimitEvent.created_at)).limit(limit)
    if service:
        q = q.where(IpLimitEvent.service_name == service)
    rows = (await db.execute(q)).scalars().all()
    return [
        {
            "id": r.id, "event_type": r.event_type, "service_name": r.service_name,
            "marzban_username": r.marzban_username, "telegram_id": r.telegram_id,
            "node_id": r.node_id, "connected_ips": r.connected_ips_json,
            "allowed_users": r.allowed_users, "message": r.message,
            "success": r.success, "error_message": r.error_message,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
