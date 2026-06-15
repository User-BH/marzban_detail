from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import CurrentAdmin, get_client, get_current_admin
from app.services.marzban_client import FeatureUnavailable

router = APIRouter(prefix="/nodes", tags=["nodes"])


@router.get("")
async def list_nodes(
    admin: CurrentAdmin = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
    client=Depends(get_client),
):
    try:
        nodes = await client.get_nodes()
    except FeatureUnavailable:
        return {"available": False, "nodes": []}

    usage_map = {}
    try:
        usage = await client.get_nodes_usage()
        for item in usage.get("usages", []):
            usage_map[item.get("node_id")] = item
    except FeatureUnavailable:
        pass

    for n in nodes:
        u = usage_map.get(n.get("id"), {})
        n["uplink"] = u.get("uplink")
        n["downlink"] = u.get("downlink")
    return {"available": True, "nodes": nodes}
