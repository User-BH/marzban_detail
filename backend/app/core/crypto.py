"""Symmetric encryption for secrets at rest (Marzban tokens, bot tokens).

Uses Fernet (AES-128-CBC + HMAC). The key is taken from settings.encryption_key
if provided, otherwise derived deterministically from secret_key so the panel
still works out-of-the-box in development. In production set ENCRYPTION_KEY.
"""

from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


def _build_fernet() -> Fernet:
    key = settings.encryption_key
    if key:
        # Allow either a valid Fernet key or arbitrary string.
        try:
            return Fernet(key.encode() if isinstance(key, str) else key)
        except (ValueError, TypeError):
            raw = hashlib.sha256(key.encode()).digest()
            return Fernet(base64.urlsafe_b64encode(raw))
    raw = hashlib.sha256(settings.secret_key.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(raw))


_fernet = _build_fernet()


def encrypt(value: str | None) -> str | None:
    if value is None:
        return None
    return _fernet.encrypt(value.encode()).decode()


def decrypt(token: str | None) -> str | None:
    if token is None:
        return None
    try:
        return _fernet.decrypt(token.encode()).decode()
    except (InvalidToken, ValueError):
        return None
