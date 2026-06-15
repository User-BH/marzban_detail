from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.config import settings
from app.core.security import hash_password
from app.database import SessionLocal, init_db
from app.models import PanelAdmin
from app.routers import (
    audit,
    auth,
    ip_limit,
    logs,
    nodes,
    settings as settings_router,
    stats,
    telegram,
    users,
)
from app.services.runtime import runtime
from app.workers.manager import worker_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("app")


async def _bootstrap_admin() -> None:
    async with SessionLocal() as db:
        existing = (await db.execute(select(PanelAdmin).limit(1))).scalars().first()
        if existing is None:
            admin = PanelAdmin(
                username=settings.bootstrap_admin_username,
                password_hash=hash_password(settings.bootstrap_admin_password),
                is_sudo=True,
            )
            db.add(admin)
            await db.commit()
            logger.info("bootstrap admin created: %s", settings.bootstrap_admin_username)


async def _bootstrap_connection() -> None:
    if not settings.marzban_base_url:
        return
    from app.core.crypto import encrypt
    from app.models import MarzbanConnection

    async with SessionLocal() as db:
        existing = (await db.execute(select(MarzbanConnection).limit(1))).scalars().first()
        if existing is None:
            db.add(
                MarzbanConnection(
                    name="default",
                    base_url=settings.marzban_base_url,
                    username=settings.marzban_username,
                    password_encrypted=encrypt(settings.marzban_password)
                    if settings.marzban_password else None,
                    verify_ssl=settings.marzban_verify_ssl,
                    is_active=True,
                )
            )
            await db.commit()
            logger.info("bootstrap Marzban connection created from env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await _bootstrap_admin()
    await _bootstrap_connection()
    await worker_manager.start()
    try:
        yield
    finally:
        await worker_manager.stop()
        await runtime.reset_client()


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_prefix = settings.api_prefix
for r in (auth, stats, users, nodes, logs, ip_limit, settings_router, telegram, audit):
    app.include_router(r.router, prefix=_prefix)


@app.get("/health")
async def health():
    return {"status": "ok", "mock_mode": settings.mock_mode}
