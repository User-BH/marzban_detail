from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings as app_settings
from app.core.crypto import encrypt
from app.database import get_db
from app.deps import CurrentAdmin, get_current_admin, require_sudo
from app.models import MarzbanConnection
from app.schemas import (
    GenericResult,
    MarzbanConnectionIn,
    MarzbanConnectionOut,
    SettingUpdate,
)
from app.services import audit, settings_service
from app.services.marzban_client import MarzbanAuthError, MarzbanClient
from app.services.runtime import runtime

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/connection", response_model=MarzbanConnectionOut | None)
async def get_connection(
    admin: CurrentAdmin = Depends(get_current_admin), db: AsyncSession = Depends(get_db)
):
    row = (
        await db.execute(
            select(MarzbanConnection).where(MarzbanConnection.is_active.is_(True))
            .order_by(MarzbanConnection.id.desc())
        )
    ).scalars().first()
    if row is None:
        return None
    return MarzbanConnectionOut(
        id=row.id, name=row.name, base_url=row.base_url, username=row.username,
        has_token=bool(row.token_encrypted), verify_ssl=row.verify_ssl,
        is_active=row.is_active,
    )


@router.put("/connection", response_model=GenericResult)
async def set_connection(
    payload: MarzbanConnectionIn,
    admin: CurrentAdmin = Depends(require_sudo),
    db: AsyncSession = Depends(get_db),
):
    # Validate by attempting a login / token check before saving.
    token = payload.token
    try:
        test = MarzbanClient(
            base_url=payload.base_url, username=payload.username,
            password=payload.password, token=payload.token, verify_ssl=payload.verify_ssl,
        )
        if not token and payload.username and payload.password:
            token = await test.login()
        await test.get_system()
        await test.close()
    except MarzbanAuthError as exc:
        raise HTTPException(400, f"authentication failed: {exc}")
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(400, f"could not reach Marzban: {exc}")

    # Deactivate previous connections.
    existing = (await db.execute(select(MarzbanConnection))).scalars().all()
    for e in existing:
        e.is_active = False

    conn = MarzbanConnection(
        name="default", base_url=payload.base_url, username=payload.username,
        password_encrypted=encrypt(payload.password) if payload.password else None,
        token_encrypted=encrypt(token) if token else None,
        verify_ssl=payload.verify_ssl, is_active=True,
    )
    db.add(conn)
    await db.commit()
    await runtime.reset_client()
    await audit.log_action(
        db, action="set_connection", target=payload.base_url,
        admin_id=admin.id, admin_username=admin.username,
    )
    return GenericResult(success=True, detail="connection saved")


@router.get("/ip-limit")
async def get_ip_limit_settings(
    admin: CurrentAdmin = Depends(get_current_admin), db: AsyncSession = Depends(get_db)
):
    return await settings_service.get_ip_limit_config(db)


@router.put("/ip-limit", response_model=GenericResult)
async def update_ip_limit_settings(
    payload: SettingUpdate,
    admin: CurrentAdmin = Depends(require_sudo),
    db: AsyncSession = Depends(get_db),
):
    merged = await settings_service.set_setting(db, settings_service.IP_LIMIT_KEY, payload.value)
    await audit.log_action(
        db, action="update_ip_limit_settings", detail=payload.value,
        admin_id=admin.id, admin_username=admin.username,
    )
    return GenericResult(success=True, data=merged)


@router.get("/log")
async def get_log_settings(
    admin: CurrentAdmin = Depends(get_current_admin), db: AsyncSession = Depends(get_db)
):
    return await settings_service.get_log_config(db)


@router.put("/log", response_model=GenericResult)
async def update_log_settings(
    payload: SettingUpdate,
    admin: CurrentAdmin = Depends(require_sudo),
    db: AsyncSession = Depends(get_db),
):
    merged = await settings_service.set_setting(db, settings_service.LOG_KEY, payload.value)
    return GenericResult(success=True, data=merged)


@router.get("/runtime")
async def runtime_info(admin: CurrentAdmin = Depends(get_current_admin)):
    return {
        "mock_mode": app_settings.mock_mode,
        "overview_refresh_seconds": app_settings.overview_refresh_seconds,
        "online_refresh_seconds": app_settings.online_refresh_seconds,
        "feature_flags": runtime.feature_flags,
    }
