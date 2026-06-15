"""Mask sensitive data (tokens, UUIDs, subscription links) in log/UI output."""

from __future__ import annotations

import re

_UUID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
)
_TOKEN_QS_RE = re.compile(r"(token=)([^&\s\"']+)", re.IGNORECASE)
_SUB_LINK_RE = re.compile(r"(https?://[^\s]+/sub/)([^\s\"']+)", re.IGNORECASE)
_BEARER_RE = re.compile(r"(Bearer\s+)([A-Za-z0-9\-\._~\+\/]+=*)", re.IGNORECASE)


def _mask_mid(value: str, keep: int = 4) -> str:
    if len(value) <= keep * 2:
        return "*" * len(value)
    return value[:keep] + "***" + value[-keep:]


def mask_text(text: str, *, tokens=True, uuids=True, subscription=True) -> str:
    if not text:
        return text
    if tokens:
        text = _TOKEN_QS_RE.sub(lambda m: m.group(1) + _mask_mid(m.group(2)), text)
        text = _BEARER_RE.sub(lambda m: m.group(1) + _mask_mid(m.group(2)), text)
    if uuids:
        text = _UUID_RE.sub(lambda m: _mask_mid(m.group(0), keep=4), text)
    if subscription:
        text = _SUB_LINK_RE.sub(lambda m: m.group(1) + _mask_mid(m.group(2)), text)
    return text


def mask_token_display(token: str | None) -> str | None:
    """For showing a stored token in settings UI: only ends visible."""
    if not token:
        return None
    return _mask_mid(token, keep=4)
