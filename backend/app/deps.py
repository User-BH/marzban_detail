"""Shared FastAPI dependencies: auth, current admin, Marzban client."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.security import decode_session_token
from app.database import get_db
from app.services.runtime import runtime


@dataclass
class CurrentAdmin:
    id: int
    username: str
    is_sudo: bool


async def get_current_admin(request: Request) -> CurrentAdmin:
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        auth = request.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth[7:]
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    payload = decode_session_token(token)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid session")
    return CurrentAdmin(
        id=int(payload["sub"]),
        username=payload.get("username", ""),
        is_sudo=bool(payload.get("is_sudo", False)),
    )


async def require_sudo(admin: CurrentAdmin = Depends(get_current_admin)) -> CurrentAdmin:
    if not admin.is_sudo:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "sudo admin required")
    return admin


async def get_client(db: AsyncSession = Depends(get_db)):
    client = await runtime.get_or_build_client(db)
    if client is None:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "no Marzban connection configured",
        )
    return client
