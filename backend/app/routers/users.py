from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import CurrentAdmin, get_client, get_current_admin
from app.schemas import GenericResult
from app.services import audit
from app.services.marzban_client import MarzbanError
from app.services.users_service import enrich_users

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/{username}")
async def get_user_detail(
    username: str,
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
    client=Depends(get_client),
):
    try:
        user = await client.get_user(username)
    except MarzbanError as exc:
        raise HTTPException(404, str(exc))
    enriched = await enrich_users(db, [user])
    return enriched[0]


@router.post("/{username}/reset", response_model=GenericResult)
async def reset_usage(
    username: str,
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
    client=Depends(get_client),
):
    try:
        await client.reset_user_usage(username)
        ok, err = True, None
    except MarzbanError as exc:
        ok, err = False, str(exc)
    await audit.log_action(
        db, action="reset_usage", target=username, success=ok, error_message=err,
        admin_id=admin.id, admin_username=admin.username,
    )
    return GenericResult(success=ok, detail=err)


@router.post("/{username}/enable", response_model=GenericResult)
async def enable_user(
    username: str,
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
    client=Depends(get_client),
):
    return await _set_status(db, client, admin, username, "active", "enable_user")


@router.post("/{username}/disable", response_model=GenericResult)
async def disable_user(
    username: str,
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
    client=Depends(get_client),
):
    return await _set_status(db, client, admin, username, "disabled", "disable_user")


async def _set_status(db, client, admin, username, status, action):
    try:
        await client.set_user_status(username, status)
        ok, err = True, None
    except MarzbanError as exc:
        ok, err = False, str(exc)
    await audit.log_action(
        db, action=action, target=username, success=ok, error_message=err,
        admin_id=admin.id, admin_username=admin.username,
    )
    return GenericResult(success=ok, detail=err)


@router.get("/{username}/usage")
async def user_usage(
    username: str,
    admin: CurrentAdmin = Depends(get_current_admin),
    client=Depends(get_client),
):
    try:
        return await client.get_user_usage(username)
    except MarzbanError as exc:
        raise HTTPException(404, str(exc))
