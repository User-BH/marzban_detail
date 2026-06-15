"""Telegram Bot API integration for warnings/blocks/unblocks and tests."""

from __future__ import annotations

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import decrypt, encrypt
from app.models import TelegramSettings
from app.services import templates


class TelegramResult:
    def __init__(self, ok: bool, error: str | None = None) -> None:
        self.ok = ok
        self.error = error


async def get_or_create_settings(db: AsyncSession) -> TelegramSettings:
    row = (await db.execute(select(TelegramSettings).limit(1))).scalars().first()
    if row is None:
        row = TelegramSettings()
        db.add(row)
        await db.commit()
        await db.refresh(row)
    return row


async def update_settings(db: AsyncSession, payload: dict) -> TelegramSettings:
    row = await get_or_create_settings(db)
    if "bot_token" in payload and payload["bot_token"]:
        row.bot_token_encrypted = encrypt(payload["bot_token"])
    for field in (
        "control_channel_id",
        "test_mode_enabled",
        "send_to_user_enabled",
        "send_to_channel_enabled",
        "support_username",
        "warning_message_template",
        "block_message_template",
        "unblock_message_template",
    ):
        if field in payload and payload[field] is not None:
            setattr(row, field, payload[field])
    await db.commit()
    await db.refresh(row)
    return row


async def _send_message(bot_token: str, chat_id: str, text: str) -> TelegramResult:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                url, json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
            )
        data = resp.json()
        if resp.status_code == 200 and data.get("ok"):
            return TelegramResult(True)
        return TelegramResult(False, error=data.get("description") or resp.text)
    except httpx.HTTPError as exc:
        return TelegramResult(False, error=str(exc))


class TelegramNotifier:
    """High-level helper bound to the current settings row."""

    def __init__(self, ts: TelegramSettings) -> None:
        self.ts = ts
        self.bot_token = decrypt(ts.bot_token_encrypted)

    @property
    def configured(self) -> bool:
        return bool(self.bot_token and self.ts.control_channel_id)

    def _tpl(self, name: str, default: str) -> str:
        custom = getattr(self.ts, name, None)
        return custom or default

    async def send_to_channel(self, text: str) -> TelegramResult:
        if not self.bot_token or not self.ts.control_channel_id:
            return TelegramResult(False, "telegram not configured")
        if not self.ts.send_to_channel_enabled:
            return TelegramResult(False, "channel sending disabled")
        return await _send_message(self.bot_token, self.ts.control_channel_id, text)

    async def send_to_user(self, telegram_id: int | str, text: str) -> TelegramResult:
        if not self.bot_token:
            return TelegramResult(False, "telegram not configured")
        if self.ts.test_mode_enabled or not self.ts.send_to_user_enabled:
            return TelegramResult(False, "user sending disabled (test mode)")
        return await _send_message(self.bot_token, str(telegram_id), text)

    async def test(self) -> TelegramResult:
        if not self.bot_token or not self.ts.control_channel_id:
            return TelegramResult(False, "bot_token and control_channel_id required")
        return await self.send_to_channel("✅ Test message from Marzban Detail Panel")

    def render_warning(self, **kw) -> str:
        return templates.render(
            self._tpl("warning_message_template", templates.WARNING_TEMPLATE),
            support_username=self.ts.support_username,
            **kw,
        )

    def render_block(self, **kw) -> str:
        return templates.render(
            self._tpl("block_message_template", templates.BLOCK_TEMPLATE),
            support_username=self.ts.support_username,
            **kw,
        )

    def render_unblock(self, **kw) -> str:
        return templates.render(
            self._tpl("unblock_message_template", templates.UNBLOCK_TEMPLATE),
            support_username=self.ts.support_username,
            **kw,
        )
