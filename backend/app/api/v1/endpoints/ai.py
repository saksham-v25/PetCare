from datetime import datetime, timezone
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from app import legacy
from app.core.rate_limit import rate_limit
from app.core.security import get_current_user
from app.db import db
from app.schemas.api import HealthAssistantRequest, SmartMatchRequest
from app.services.ai.health_assistant import build_health_guidance
from app.services.ai.recommendation_engine import build_recommendations


router = APIRouter(tags=["ai"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _public_pet_query() -> Dict[str, Any]:
    return {
        "$or": [
            {"availability_status": "available"},
            {"adoption_status": "available"},
        ]
    }


async def _log_ai_call(
    user_id: str,
    route: str,
    request_payload: dict,
    response_payload: dict,
    feature: str,
    urgency_level: Optional[str] = None,
) -> str:
    doc = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "route": route,
        "feature": feature,
        "request": request_payload,
        "response": response_payload,
        "urgency_level": urgency_level,
        "created_at": _now(),
    }
    await db.health_assistant_logs.insert_one(doc.copy())
    return doc["id"]


async def _store_preferences(user_id: str, profile: dict, source: str = "quiz") -> None:
    now = _now()
    existing = await db.pet_preferences.find_one({"user_id": user_id}, {"_id": 0}) or {}
    merged_preferences = dict(existing.get("preferences") or {})
    merged_preferences["smart_match"] = profile
    merged_preferences["smart_match_source"] = source
    await db.pet_preferences.update_one(
        {"user_id": user_id},
        {
            "$set": {
                "user_id": user_id,
                "preferences": merged_preferences,
                "updated_at": now,
            },
            "$setOnInsert": {"created_at": now},
        },
        upsert=True,
    )


async def _fetch_user_affinity(user_id: str) -> tuple[list[dict], list[dict]]:
    favorites = await db.favorites.find({"user_id": user_id}, {"_id": 0}).to_list(200)
    favorite_ids = [item["pet_id"] for item in favorites]
    favorite_pets = []
    if favorite_ids:
        favorite_pets = await db.pets.find({"id": {"$in": favorite_ids}}, {"_id": 0}).to_list(200)
    adoption_history = await db.adoption_requests.find(
        {"user_id": user_id, "status": {"$in": ["approved", "payment_received", "delivered"]}},
        {"_id": 0},
    ).to_list(200)
    adopted_pet_ids = [item["pet_id"] for item in adoption_history]
    adopted_pets = []
    if adopted_pet_ids:
        adopted_pets = await db.pets.find({"id": {"$in": adopted_pet_ids}}, {"_id": 0}).to_list(200)
    return favorite_pets, adopted_pets


@router.post("/ai/smart-match", dependencies=[Depends(rate_limit(limit=30, per_seconds=60))])
async def smart_match_recommendations(
    request: SmartMatchRequest,
    current_user: dict = Depends(get_current_user),
):
    result = await _generate_recommendation_response(request, current_user)
    await _log_ai_call(current_user["id"], "/ai/smart-match", request.model_dump(), result, "smart-match")
    return result


async def _generate_recommendation_response(request: SmartMatchRequest, current_user: dict) -> Dict[str, Any]:
    profile = request.model_dump()
    await _store_preferences(current_user["id"], profile, source="quiz")
    pets = await db.pets.find(_public_pet_query(), {"_id": 0}).sort("created_at", -1).to_list(300)
    if not pets:
        summary = "No pets are available right now."
        return {"matches": [], "recommendations": [], "summary": summary, "explanation": summary, "profile": profile}

    favorite_pets, adopted_pets = await _fetch_user_affinity(current_user["id"])
    recommendation = await build_recommendations(
        pets,
        request,
        user_context=current_user,
        favorite_pets=favorite_pets,
        adoption_history=adopted_pets,
    )
    return {
        "matches": recommendation["matches"],
        "recommendations": recommendation["recommendations"],
        "explanation": recommendation["summary"],
        "summary": recommendation["summary"],
        "profile": recommendation["profile"],
    }


@router.post("/ai/recommend-pets", dependencies=[Depends(rate_limit(limit=30, per_seconds=60))])
async def recommend_pets(
    request: SmartMatchRequest,
    current_user: dict = Depends(get_current_user),
):
    result = await _generate_recommendation_response(request, current_user)
    await _log_ai_call(current_user["id"], "/ai/recommend-pets", request.model_dump(), result, "smart-match")
    return result


@router.post("/ai/predict-disease", dependencies=[Depends(rate_limit(limit=20, per_seconds=60))])
async def predict_disease(
    request: HealthAssistantRequest,
    current_user: dict = Depends(get_current_user),
):
    guidance = build_health_guidance(request)
    await _log_ai_call(
        current_user["id"],
        "/ai/predict-disease",
        request.model_dump(),
        guidance,
        "health-assistant",
        urgency_level=guidance.get("urgency_level"),
    )
    return guidance


@router.post("/ai/triage", dependencies=[Depends(rate_limit(limit=20, per_seconds=60))])
async def triage_pet_case(
    request: HealthAssistantRequest,
    current_user: dict = Depends(get_current_user),
):
    guidance = build_health_guidance(request)
    category = "MONITOR"
    if guidance["urgency_level"] == "urgent":
        category = "URGENT"
    elif guidance["urgency_level"] == "immediate":
        category = "EMERGENCY"
    response = {
        "level": f"Level {3 if category == 'EMERGENCY' else 2 if category == 'URGENT' else 1}",
        "category": category,
        "triage": guidance["prediction"],
        "actions": guidance["immediate_actions"],
        "urgency_score": guidance["urgency_score"],
        "possible_concerns": guidance["possible_concerns"],
        "disclaimer": guidance["disclaimer"],
        "vet_on_call": None if category != "EMERGENCY" else "Call your emergency vet immediately",
        "nearest_24x7_clinic": None,
        "route_url": None,
    }
    await _log_ai_call(
        current_user["id"],
        "/ai/triage",
        request.model_dump(),
        response,
        "health-assistant",
        urgency_level=guidance.get("urgency_level"),
    )
    return response


@router.get("/ai/health-history")
async def get_health_history(
    route: Optional[str] = None,
    limit: int = 25,
    current_user: dict = Depends(get_current_user),
):
    query: Dict[str, Any] = {"user_id": current_user["id"]}
    if route:
        query["route"] = route
    logs = await db.health_assistant_logs.find(query, {"_id": 0}).sort("created_at", -1).to_list(max(1, min(limit, 100)))
    return logs


@router.post("/ai/safe-home", dependencies=[Depends(rate_limit(limit=12, per_seconds=60))])
async def safe_home_video_analyzer(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    payload = {"user_id": current_user["id"], "role": current_user["role"], "location": current_user.get("location")}
    result = await legacy.safe_home_video_analyzer(request, payload)
    await _log_ai_call(
        current_user["id"],
        "/ai/safe-home",
        {"content_type": request.headers.get("content-type")},
        result if isinstance(result, dict) else {"result": str(result)},
        "safe-home",
    )
    return result
