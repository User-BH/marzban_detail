from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import CurrentAdmin, get_current_admin, require_sudo
from app.schemas import GenericResult, TelegramSettingsIn
from app.services import audit, templates
from app.services.masking import mask_token_display
from app.services.telegram_service import (
    TelegramNotifier,
    get_or_create_settings,
    update_settings,
)

router = APIRouter(prefix="/telegram", tags=["telegram"])


@router.get("/settings")
async def get_settings(
    admin: CurrentAdmin = Depends(get_current_admin), db: AsyncSession = Depends(get_db)
):
    ts = await get_or_create_settings(db)
    from app.core.crypto import decrypt

    return {
        "bot_token_masked": mask_token_display(decrypt(ts.bot_token_encrypted)),
        "has_bot_token": bool(ts.bot_token_encrypted),
        "control_channel_id": ts.control_channel_id,
        "test_mode_enabled": ts.test_mode_enabled,
        "send_to_user_enabled": ts.send_to_user_enabled,
        "send_to_channel_enabled": ts.send_to_channel_enabled,
        "support_username": ts.support_username,
        "warning_message_template": ts.warning_message_template or templates.WARNING_TEMPLATE,
        "block_message_template": ts.block_message_template or templates.BLOCK_TEMPLATE,
        "unblock_message_template": ts.unblock_message_template or templates.UNBLOCK_TEMPLATE,
    }


@router.put("/settings", response_model=GenericResult)
async def put_settings(
    payload: TelegramSettingsIn,
    admin: CurrentAdmin = Depends(require_sudo),
    db: AsyncSession = Depends(get_db),
):
    await update_settings(db, payload.model_dump(exclude_none=True))
    await audit.log_action(
        db, action="update_telegram_settings",
        admin_id=admin.id, admin_username=admin.username,
    )
    return GenericResult(success=True)


@router.post("/test", response_model=GenericResult)
async def test_telegram(
    admin: CurrentAdmin = Depends(require_sudo), db: AsyncSession = Depends(get_db)
):
    ts = await get_or_create_settings(db)
    notifier = TelegramNotifier(ts)
    res = await notifier.test()
    await audit.log_action(
        db, action="telegram_test", success=res.ok, error_message=res.error,
        admin_id=admin.id, admin_username=admin.username,
    )
    return GenericResult(success=res.ok, detail=res.error)
