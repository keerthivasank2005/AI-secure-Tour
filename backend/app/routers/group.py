from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from datetime import datetime, timezone
import random

from app.core.security import get_current_user, normalize_role

from app.models.schemas import (
    GroupCreateRequest,
    GroupJoinRequest,
    GroupSessionResponse,
    GroupMemberStatus
)
from app.ai_engine.features import haversine_distance_meters
from app.db.session import db

router = APIRouter(prefix="/group", tags=["Group Travel Safety Mesh"])


@router.post("/create", response_model=GroupSessionResponse)
async def create_group_mesh(
    payload: GroupCreateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    leader_id = current_user["sub"]
    join_code = f"TOUR-{random.randint(1000, 9999)}"
    
    group_data = {
        "id": db.next_id("group"),
        "group_name": payload.group_name,
        "join_code": join_code,
        "leader_id": leader_id,
        "max_radius_meters": payload.max_radius_meters,
        "is_active": True,
        "members": [
            {
                "user_id": leader_id,
                "user_name": payload.leader_name,
                "latitude": payload.latitude if payload.latitude is not None else 13.0600,
                "longitude": payload.longitude if payload.longitude is not None else 80.2500,
                "distance_from_leader": 0.0,
                "is_drifted": False,
                "safety_level": "SAFE",
                "last_updated": datetime.now(timezone.utc)
            }
        ]
    }
    
    db.map_set("group_sessions", join_code, group_data)

    return GroupSessionResponse(
        id=group_data["id"],
        group_name=group_data["group_name"],
        join_code=join_code,
        leader_id=group_data["leader_id"],
        max_radius_meters=group_data["max_radius_meters"],
        members=[GroupMemberStatus(**m) for m in group_data["members"]],
        is_active=True,
        drift_alert_count=0
    )


@router.post("/join", response_model=GroupSessionResponse)
async def join_group_mesh(
    payload: GroupJoinRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    user_id = current_user["sub"]
    join_code = payload.join_code.strip().upper()
    group = db.map_get("group_sessions", join_code)
    if group is None:
        raise HTTPException(status_code=404, detail=f"Group with code '{join_code}' not found")

    leader = group["members"][0]
    
    dist_meters = haversine_distance_meters(
        leader["latitude"], leader["longitude"],
        payload.latitude, payload.longitude
    )
    is_drifted = dist_meters > group["max_radius_meters"]

    member_idx = -1
    for i, m in enumerate(group["members"]):
        if m["user_id"] == user_id:
            member_idx = i
            break

    member_data = {
        "user_id": user_id,
        "user_name": payload.user_name,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "distance_from_leader": round(dist_meters, 1),
        "is_drifted": is_drifted,
        "safety_level": "WARNING" if is_drifted else "SAFE",
        "last_updated": datetime.now(timezone.utc)
    }

    if member_idx >= 0:
        group["members"][member_idx] = member_data
    else:
        group["members"].append(member_data)

    drift_count = sum(1 for m in group["members"] if m["is_drifted"])

    db.map_set("group_sessions", join_code, group)

    return GroupSessionResponse(
        id=group["id"],
        group_name=group["group_name"],
        join_code=join_code,
        leader_id=group["leader_id"],
        max_radius_meters=group["max_radius_meters"],
        members=[GroupMemberStatus(**m) for m in group["members"]],
        is_active=group["is_active"],
        drift_alert_count=drift_count
    )


@router.get("/{join_code}", response_model=GroupSessionResponse)
async def get_group_status(
    join_code: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    code = join_code.strip().upper()
    group = db.map_get("group_sessions", code)
    if group is None:
        raise HTTPException(status_code=404, detail="Group session not found")
    member_ids = {m["user_id"] for m in group.get("members", [])}
    if current_user["sub"] not in member_ids and normalize_role(current_user.get("role")) not in {"OPERATOR", "ADMIN"}:
        raise HTTPException(status_code=403, detail="Not a member of this group.")
    
    drift_count = sum(1 for m in group["members"] if m["is_drifted"])

    return GroupSessionResponse(
        id=group["id"],
        group_name=group["group_name"],
        join_code=code,
        leader_id=group["leader_id"],
        max_radius_meters=group["max_radius_meters"],
        members=[GroupMemberStatus(**m) for m in group["members"]],
        is_active=group["is_active"],
        drift_alert_count=drift_count
    )
