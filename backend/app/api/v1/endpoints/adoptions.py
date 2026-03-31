from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException

from app import legacy
from app.core.security import get_current_user, normalize_role
from app.db import db
from app.schemas.api import AdoptionRequestCreate
from app.services.notifications import create_notification


router = APIRouter(tags=["adoptions"])

OPEN_ADOPTION_STATUSES = {"pending", "approved", "payment_received"}
CLOSED_ADOPTION_STATUSES = {"rejected", "cancelled", "cancelled_by_adopter", "cancelled_by_shelter", "cancelled_by_admin", "delivered"}
VALID_STATUS_UPDATES = {"pending", "approved", "rejected", "cancelled"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _enrich_request(doc: dict) -> dict:
    pet = await db.pets.find_one({"id": doc["pet_id"]}, {"_id": 0})
    user = await db.users.find_one({"id": doc["user_id"]}, {"_id": 0, "password": 0})
    return {**doc, "pet": pet, "user": user}


@router.post("/adoption-requests")
async def create_adoption_request(payload: AdoptionRequestCreate, current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")

    pet = await db.pets.find_one({"id": payload.pet_id}, {"_id": 0})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    if pet.get("availability_status") not in {"available"} and pet.get("adoption_status") not in {"available"}:
        raise HTTPException(status_code=400, detail="Pet is not available")

    existing = await db.adoption_requests.find_one({"user_id": current_user["id"], "pet_id": payload.pet_id}, {"_id": 0, "status": 1})
    if existing and existing.get("status") not in CLOSED_ADOPTION_STATUSES:
        raise HTTPException(status_code=409, detail="You already have an active request for this pet")

    conflict = await db.adoption_requests.find_one(
        {"pet_id": payload.pet_id, "status": {"$in": ["approved", "payment_received", "delivered"]}},
        {"_id": 0, "id": 1},
    )
    if conflict:
        raise HTTPException(status_code=409, detail="Pet already matched to another adopter")

    now = _now()
    doc = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "pet_id": payload.pet_id,
        "status": "pending",
        "message": payload.message,
        "created_at": now,
        "updated_at": now,
    }
    await db.adoption_requests.insert_one(doc.copy())
    await db.pets.update_one(
        {"id": payload.pet_id},
        {"$set": {"adoption_status": "pending", "updated_at": now}},
    )

    if pet.get("shelter_id"):
        await create_notification(
            user_id=pet["shelter_id"],
            title="New adoption request",
            message=f"{current_user.get('name', 'A user')} applied for {pet.get('name', 'a pet')}.",
            kind="info",
            meta={"request_id": doc["id"], "pet_id": payload.pet_id},
        )
    return doc


@router.get("/adoption-requests/my-requests")
async def get_my_requests(current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")
    requests = await db.adoption_requests.find({"user_id": current_user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(300)
    return [await _enrich_request(doc) for doc in requests]


@router.get("/shelter/adoption-requests")
async def get_shelter_requests(current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")
    if not current_user.get("approved"):
        raise HTTPException(status_code=403, detail="Shelter account is pending approval")
    pets = await db.pets.find({"shelter_id": current_user["id"]}, {"_id": 0, "id": 1}).to_list(500)
    pet_ids = [pet["id"] for pet in pets]
    if not pet_ids:
        return []
    docs = await db.adoption_requests.find({"pet_id": {"$in": pet_ids}}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return [await _enrich_request(doc) for doc in docs]


@router.put("/adoption-requests/{request_id}/status")
async def update_adoption_status(
    request_id: str,
    new_status: str,
    current_user: dict = Depends(get_current_user),
):
    role = normalize_role(current_user["role"])
    if role != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")
    if not current_user.get("approved"):
        raise HTTPException(status_code=403, detail="Shelter account is pending approval")
    status_value = (new_status or "").strip().lower()
    if status_value not in VALID_STATUS_UPDATES:
        raise HTTPException(status_code=422, detail="Invalid status")

    request_doc = await db.adoption_requests.find_one({"id": request_id}, {"_id": 0})
    if not request_doc:
        raise HTTPException(status_code=404, detail="Request not found")
    pet = await db.pets.find_one({"id": request_doc["pet_id"]}, {"_id": 0})
    if not pet or pet.get("shelter_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized for this pet")

    if request_doc.get("status") in {"delivered", "cancelled_by_admin", "cancelled_by_shelter"}:
        raise HTTPException(status_code=400, detail="Request cannot be changed")

    now = _now()
    await db.adoption_requests.update_one(
        {"id": request_id},
        {"$set": {"status": status_value, "updated_at": now}},
    )

    if status_value == "approved":
        await db.adoption_requests.update_many(
            {"pet_id": request_doc["pet_id"], "id": {"$ne": request_id}, "status": {"$in": OPEN_ADOPTION_STATUSES}},
            {"$set": {"status": "rejected", "updated_at": now, "rejected_reason": "Pet approved for another adopter"}},
        )
        await db.pets.update_one(
            {"id": request_doc["pet_id"]},
            {"$set": {"availability_status": "reserved", "adoption_status": "reserved", "reserved_for_user_id": request_doc["user_id"], "reserved_at": now, "updated_at": now}},
        )
        await db.adoption_requests.update_one(
            {"id": request_id},
            {"$set": {"approved_at": request_doc.get("approved_at") or now, "updated_at": now}},
        )
        await create_notification(
            user_id=request_doc["user_id"],
            title="Adoption request approved",
            message=f"Your request for {pet.get('name', 'the pet')} has been approved.",
            kind="success",
            meta={"request_id": request_id, "pet_id": request_doc["pet_id"]},
        )
    elif status_value == "pending":
        await db.pets.update_one(
            {"id": request_doc["pet_id"]},
            {"$set": {"availability_status": "available", "adoption_status": "pending", "reserved_for_user_id": None, "reserved_at": None, "updated_at": now}},
        )
    elif status_value in {"rejected", "cancelled"}:
        await db.pets.update_one(
            {"id": request_doc["pet_id"]},
            {"$set": {"availability_status": "available", "adoption_status": "available", "reserved_for_user_id": None, "reserved_at": None, "updated_at": now}},
        )
        await create_notification(
            user_id=request_doc["user_id"],
            title="Adoption request update",
            message=f"Your request for {pet.get('name', 'the pet')} is now {status_value}.",
            kind="warning" if status_value == "rejected" else "info",
            meta={"request_id": request_id, "pet_id": request_doc["pet_id"]},
        )

    return {"message": "Status updated"}


@router.put("/adoption-requests/{request_id}/cancel")
async def cancel_adoption_request_by_adopter(request_id: str, current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")
    request_doc = await db.adoption_requests.find_one({"id": request_id}, {"_id": 0})
    if not request_doc or request_doc.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=404, detail="Request not found")
    if request_doc.get("status") in CLOSED_ADOPTION_STATUSES:
        raise HTTPException(status_code=400, detail="Request already closed")

    now = _now()
    await db.adoption_requests.update_one(
        {"id": request_id},
        {"$set": {"status": "cancelled_by_adopter", "updated_at": now, "cancelled_at": now}},
    )
    await db.pets.update_one(
        {"id": request_doc["pet_id"]},
        {"$set": {"availability_status": "available", "adoption_status": "available", "reserved_for_user_id": None, "reserved_at": None, "updated_at": now}},
    )
    if pet := await db.pets.find_one({"id": request_doc["pet_id"]}, {"_id": 0, "name": 1, "shelter_id": 1}):
        if pet.get("shelter_id"):
            await create_notification(
                user_id=pet["shelter_id"],
                title="Adoption request cancelled",
                message=f"{current_user.get('name', 'An adopter')} cancelled their request for {pet.get('name', 'the pet')}.",
                kind="warning",
                meta={"request_id": request_id, "pet_id": request_doc["pet_id"]},
            )
    return {"message": "Adoption request cancelled"}


@router.put("/shelter/adoption-requests/{request_id}/cancel")
async def cancel_adoption_request_by_shelter(request_id: str, current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")
    if not current_user.get("approved"):
        raise HTTPException(status_code=403, detail="Shelter account is pending approval")
    request_doc = await db.adoption_requests.find_one({"id": request_id}, {"_id": 0})
    if not request_doc:
        raise HTTPException(status_code=404, detail="Request not found")
    pet = await db.pets.find_one({"id": request_doc["pet_id"]}, {"_id": 0})
    if not pet or pet.get("shelter_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")

    now = _now()
    await db.adoption_requests.update_one(
        {"id": request_id},
        {"$set": {"status": "cancelled_by_shelter", "updated_at": now, "cancelled_at": now}},
    )
    await db.pets.update_one(
        {"id": request_doc["pet_id"]},
        {"$set": {"availability_status": "available", "adoption_status": "available", "reserved_for_user_id": None, "reserved_at": None, "updated_at": now}},
    )
    await create_notification(
        user_id=request_doc["user_id"],
        title="Adoption request cancelled",
        message=f"The shelter cancelled your request for {pet.get('name', 'the pet')}.",
        kind="warning",
        meta={"request_id": request_id, "pet_id": request_doc["pet_id"]},
    )
    return {"message": "Adoption request cancelled by shelter"}


@router.post("/adoption/confirm-handover")
async def confirm_handover(payload: legacy.HandoverConfirmRequest, current_user: dict = Depends(get_current_user)):
    # Preserve existing QR handover behavior from legacy implementation.
    current_payload = {"user_id": current_user["id"], "role": current_user["role"]}
    return await legacy.confirm_handover(payload, current_payload)


@router.post("/adoption/mock-secure-adoption/{pet_id}")
async def mock_secure_adoption_checkout(pet_id: str, current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")

    pet = await db.pets.find_one({"id": pet_id}, {"_id": 0})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")

    existing = await db.adoption_requests.find_one({"user_id": current_user["id"], "pet_id": pet_id}, {"_id": 0})
    if existing and existing.get("status") in {"payment_received", "delivered"}:
        return {
            "message": "Mock payment successful. Adoption secured.",
            "request_id": existing["id"],
            "status": existing["status"],
            "payment_id": existing.get("payment_id") or f"mock_pay_{existing['id'][:8]}",
        }

    conflict = await db.adoption_requests.find_one(
        {"pet_id": pet_id, "status": {"$in": ["approved", "payment_received", "delivered"]}, "user_id": {"$ne": current_user["id"]}},
        {"_id": 0, "id": 1},
    )
    if conflict:
        raise HTTPException(status_code=409, detail="Pet already matched to another adopter")

    now = _now()
    if existing:
        await db.adoption_requests.update_one(
            {"id": existing["id"]},
            {
                "$set": {
                    "status": "payment_received",
                    "approved_at": existing.get("approved_at") or now,
                    "payment_status": "captured",
                    "payment_provider": "mock_gateway",
                    "payment_id": f"mock_pay_{existing['id'][:8]}",
                    "paid_at": now,
                    "updated_at": now,
                }
            },
        )
        request_id = existing["id"]
    else:
        request_id = str(uuid.uuid4())
        await db.adoption_requests.insert_one(
            {
                "id": request_id,
                "user_id": current_user["id"],
                "pet_id": pet_id,
                "status": "payment_received",
                "message": "Secure adoption checkout completed",
                "created_at": now,
                "updated_at": now,
                "approved_at": now,
                "payment_status": "captured",
                "payment_provider": "mock_gateway",
                "payment_id": f"mock_pay_{request_id[:8]}",
                "paid_at": now,
            }
        )

    await db.pets.update_one(
        {"id": pet_id},
        {
            "$set": {
                "availability_status": "reserved",
                "adoption_status": "reserved",
                "reserved_for_user_id": current_user["id"],
                "reserved_at": now,
                "updated_at": now,
            }
        },
    )

    if pet.get("shelter_id"):
        await create_notification(
            user_id=pet["shelter_id"],
            title="Pet reserved for adoption",
            message=f"{pet.get('name', 'A pet')} has been reserved through secure adoption checkout.",
            kind="info",
            meta={"request_id": request_id, "pet_id": pet_id},
        )

    return {
        "message": "Mock payment successful. Adoption secured.",
        "request_id": request_id,
        "status": "payment_received",
        "payment_id": f"mock_pay_{request_id[:8]}",
    }


@router.get("/adoption-checkins/my")
async def get_my_checkins(current_user: dict = Depends(get_current_user)):
    current_payload = {"user_id": current_user["id"], "role": current_user["role"]}
    return await legacy.get_my_checkins(current_payload)


@router.put("/adoption-checkins/{checkin_id}/complete")
async def complete_checkin(checkin_id: str, payload: legacy.CheckInCompleteRequest, current_user: dict = Depends(get_current_user)):
    current_payload = {"user_id": current_user["id"], "role": current_user["role"]}
    return await legacy.complete_checkin(checkin_id, payload, current_payload)
