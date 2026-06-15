from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import CurrentAdmin, get_client, get_current_admin
from app.services.marzban_client import FeatureUnavailable
from app.services.users_service import enrich_users
from app.utils import categorize

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/overview")
async def overview(
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
    client=Depends(get_client),
):
    features = {"system": True, "core": True, "nodes": True}
    try:
        system = await client.get_system()
    except FeatureUnavailable:
        system = {}
        features["system"] = False

    try:
        core = await client.get_core()
    except (FeatureUnavailable, Exception):
        core = {}
        features["core"] = False

    users = await client.get_all_users()
    summary = categorize.summarize_users(users)

    return {
        "summary": summary.as_dict(),
        "system": {
            "version": system.get("version"),
            "mem_used": system.get("mem_used"),
            "mem_total": system.get("mem_total"),
            "cpu_usage": system.get("cpu_usage"),
            "cpu_cores": system.get("cpu_cores"),
            "incoming_bandwidth_speed": system.get("incoming_bandwidth_speed"),
            "outgoing_bandwidth_speed": system.get("outgoing_bandwidth_speed"),
            "incoming_bandwidth": system.get("incoming_bandwidth"),
            "outgoing_bandwidth": system.get("outgoing_bandwidth"),
        },
        "core": {
            "version": core.get("version"),
            "started": core.get("started"),
        },
        "features": features,
    }


@router.get("/users")
async def users_for_tab(
    tab: str = "all",
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
    client=Depends(get_client),
):
    from app.services.users_service import filter_for_tab

    users = await client.get_all_users()
    enriched = await enrich_users(db, users)
    filtered = filter_for_tab(enriched, tab)
    return {"total": len(filtered), "users": filtered}
