from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PanelAdmin(Base):
    """Admin account used to authenticate into the side panel itself."""

    __tablename__ = "panel_admins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_sudo: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AppSetting(Base):
    """Generic key/value store for panel settings (JSON values)."""

    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    value: Mapped[dict | list | str | int | float | bool | None] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class MarzbanConnection(Base):
    __tablename__ = "marzban_connections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), default="default")
    base_url: Mapped[str] = mapped_column(String(512))
    username: Mapped[str | None] = mapped_column(String(128), nullable=True)
    password_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    token_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    verify_ssl: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class TelegramSettings(Base):
    __tablename__ = "telegram_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bot_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    control_channel_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    test_mode_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    send_to_user_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    send_to_channel_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    support_username: Mapped[str] = mapped_column(String(64), default="@User_BH")
    warning_message_template: Mapped[str | None] = mapped_column(Text, nullable=True)
    block_message_template: Mapped[str | None] = mapped_column(Text, nullable=True)
    unblock_message_template: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class IpLimitService(Base):
    """One row per Marzban service/user that participates in IP-limit logic."""

    __tablename__ = "ip_limit_services"
    __table_args__ = (UniqueConstraint("marzban_username", name="uq_iplimit_username"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    marzban_username: Mapped[str] = mapped_column(String(255), index=True)
    service_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    telegram_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    allowed_users: Mapped[int | None] = mapped_column(Integer, nullable=True)
    override_allowed_users: Mapped[int | None] = mapped_column(Integer, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    whitelisted: Mapped[bool] = mapped_column(Boolean, default=False)
    note_valid: Mapped[bool] = mapped_column(Boolean, default=False)

    violation_count: Mapped[int] = mapped_column(Integer, default=0)
    warning_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    blocked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_connected_ips_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    current_action: Mapped[str | None] = mapped_column(String(32), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    @property
    def effective_allowed_users(self) -> int | None:
        if self.override_allowed_users is not None:
            return self.override_allowed_users
        return self.allowed_users


class IpLimitEvent(Base):
    __tablename__ = "ip_limit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    service_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    marzban_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    telegram_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    node_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    event_type: Mapped[str] = mapped_column(String(48), index=True)
    connected_ips_json: Mapped[list | None] = mapped_column(JSON, nullable=True)
    allowed_users: Mapped[int | None] = mapped_column(Integer, nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )


class OnlineIpSnapshot(Base):
    __tablename__ = "online_ip_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    service_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    node_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    ip: Mapped[str] = mapped_column(String(64))
    port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    destination: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )


class TrafficSnapshot(Base):
    __tablename__ = "traffic_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    mem_used: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mem_total: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cpu_usage: Mapped[float | None] = mapped_column(nullable=True)
    cpu_cores: Mapped[int | None] = mapped_column(Integer, nullable=True)
    incoming_bandwidth_speed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    outgoing_bandwidth_speed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_user: Mapped[int | None] = mapped_column(Integer, nullable=True)
    users_active: Mapped[int | None] = mapped_column(Integer, nullable=True)
    online_users: Mapped[int | None] = mapped_column(Integer, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    admin_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    admin_username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    action: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str | None] = mapped_column(String(255), nullable=True)
    detail: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )
    level: Mapped[str] = mapped_column(String(16), default="info")
    title: Mapped[str] = mapped_column(String(255))
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
