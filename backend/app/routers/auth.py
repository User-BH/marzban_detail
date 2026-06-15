from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.security import create_session_token, verify_password
from app.database import get_db
from app.deps import CurrentAdmin, get_current_admin
from app.models import PanelAdmin
from app.schemas import AdminOut, LoginRequest
from app.services import audit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=AdminOut)
async def login(payload: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)):
    admin = (
        await db.execute(select(PanelAdmin).where(PanelAdmin.username == payload.username))
    ).scalars().first()
    if not admin or not admin.is_active or not verify_password(payload.password, admin.password_hash):
        await audit.log_action(
            db, action="login", target=payload.username, success=False,
            error_message="invalid credentials",
        )
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid username or password")

    token = create_session_token(admin.id, admin.username, admin.is_sudo)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_max_age_seconds,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
    )
    await audit.log_action(
        db, action="login", target=admin.username, success=True,
        admin_id=admin.id, admin_username=admin.username,
    )
    return AdminOut(id=admin.id, username=admin.username, is_sudo=admin.is_sudo)


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(settings.session_cookie_name)
    return {"success": True}


@router.get("/me", response_model=AdminOut)
async def me(admin: CurrentAdmin = Depends(get_current_admin)):
    return AdminOut(id=admin.id, username=admin.username, is_sudo=admin.is_sudo)


@router.get("/ws-token")
async def ws_token(admin: CurrentAdmin = Depends(get_current_admin)):
    """Short-lived token for authenticating WebSocket connections from JS.

    The session lives in an httpOnly cookie that JS cannot read, so the log
    stream WebSocket needs a token it can pass as a query param.
    """
    token = create_session_token(admin.id, admin.username, admin.is_sudo)
    return {"token": token}
