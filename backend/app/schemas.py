from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class AdminOut(BaseModel):
    id: int
    username: str
    is_sudo: bool


class MarzbanConnectionIn(BaseModel):
    base_url: str
    username: str | None = None
    password: str | None = None
    token: str | None = None
    verify_ssl: bool = True


class MarzbanConnectionOut(BaseModel):
    id: int
    name: str
    base_url: str
    username: str | None
    has_token: bool
    verify_ssl: bool
    is_active: bool


class UserActionRequest(BaseModel):
    usernames: list[str]


class IpLimitOverrideIn(BaseModel):
    enabled: bool | None = None
    whitelisted: bool | None = None
    override_allowed_users: int | None = None


class TelegramSettingsIn(BaseModel):
    bot_token: str | None = None
    control_channel_id: str | None = None
    test_mode_enabled: bool | None = None
    send_to_user_enabled: bool | None = None
    send_to_channel_enabled: bool | None = None
    support_username: str | None = None
    warning_message_template: str | None = None
    block_message_template: str | None = None
    unblock_message_template: str | None = None


class GenericResult(BaseModel):
    success: bool
    detail: str | None = None
    data: Any | None = None


class SettingUpdate(BaseModel):
    value: dict
