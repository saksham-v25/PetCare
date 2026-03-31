from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.rate_limit import rate_limit
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    is_approved_user,
    normalize_role,
    verify_password,
)
from app.db import db
from app.schemas.api import AuthResponse, LoginRequest, ProfileUpdateRequest, SignupRequest


router = APIRouter(tags=["auth"])


@router.post(
    "/auth/register",
    response_model=AuthResponse,
    dependencies=[Depends(rate_limit(limit=12, per_seconds=60))],
)
async def register(payload: SignupRequest):
    email = payload.email.strip().lower()
    existing = await db.users.find_one({"email": email}, {"_id": 0, "id": 1})
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    role = normalize_role(payload.role)
    now = datetime.now(timezone.utc).isoformat()
    user_id = str(uuid.uuid4())
    approved = role in {"adopter", "admin"}

    user_doc = {
        "id": user_id,
        "name": payload.name.strip(),
        "email": email,
        "password": hash_password(payload.password),
        "role": role,
        "approved": approved,
        "location": payload.location,
        "phone": None,
        "bio": None,
        "clinic_name": payload.clinic_name,
        "specialization": payload.specialization,
        "experience_years": payload.experience_years,
        "consultation_fee": payload.consultation_fee,
        "shelter_name": payload.shelter_name,
        "created_at": now,
        "updated_at": now,
    }
    await db.users.insert_one(user_doc.copy())

    if role == "shelter":
        await db.shelters.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "id": user_id,
                    "user_id": user_id,
                    "name": payload.shelter_name or payload.name,
                    "location": payload.location,
                    "approval_status": "approved" if approved else "pending",
                    "updated_at": now,
                },
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )
    elif role == "vet":
        await db.veterinarians.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "id": user_id,
                    "user_id": user_id,
                    "full_name": payload.name,
                    "clinic_name": payload.clinic_name or "PetCare Clinic",
                    "specialization": payload.specialization or "General Veterinary",
                    "experience_years": payload.experience_years or 0,
                    "consultation_fee": payload.consultation_fee or 0,
                    "approval_status": "approved" if approved else "pending",
                    "updated_at": now,
                },
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )

    token = create_access_token(user_id=user_id, email=email, role=role)
    public_user = {k: v for k, v in user_doc.items() if k != "password"}
    return {"token": token, "user": public_user}


@router.post(
    "/auth/login",
    response_model=AuthResponse,
    dependencies=[Depends(rate_limit(limit=20, per_seconds=60))],
)
async def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    user = await db.users.find_one({"email": email}, {"_id": 0})
    if not user or not user.get("password"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not verify_password(payload.password, user["password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not is_approved_user(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account pending approval")

    token = create_access_token(user_id=user["id"], email=user["email"], role=user["role"])
    public_user = {k: v for k, v in user.items() if k != "password"}
    return {"token": token, "user": public_user}


@router.post("/auth/logout")
async def logout(_: dict = Depends(get_current_user)):
    return {"message": "Logged out"}


@router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.put("/auth/profile")
async def update_profile(
    payload: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided")

    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    await db.users.update_one({"id": current_user["id"]}, {"$set": updates})

    role = normalize_role(current_user["role"])
    if role == "shelter":
        shelter_updates = {}
        if "shelter_name" in updates:
            shelter_updates["name"] = updates["shelter_name"]
        if "location" in updates:
            shelter_updates["location"] = updates["location"]
        if shelter_updates:
            shelter_updates["updated_at"] = updates["updated_at"]
            await db.shelters.update_one({"user_id": current_user["id"]}, {"$set": shelter_updates}, upsert=True)
    elif role == "vet":
        vet_updates = {}
        mapping = {
            "name": "full_name",
            "clinic_name": "clinic_name",
            "specialization": "specialization",
            "experience_years": "experience_years",
            "consultation_fee": "consultation_fee",
            "location": "location",
        }
        for key, target in mapping.items():
            if key in updates:
                vet_updates[target] = updates[key]
        if vet_updates:
            vet_updates["updated_at"] = updates["updated_at"]
            await db.veterinarians.update_one({"user_id": current_user["id"]}, {"$set": vet_updates}, upsert=True)

    user = await db.users.find_one({"id": current_user["id"]}, {"_id": 0, "password": 0})
    return {"message": "Profile updated", "user": user}


@router.get("/auth/preferences")
async def get_preferences(current_user: dict = Depends(get_current_user)):
    pref = await db.pet_preferences.find_one({"user_id": current_user["id"]}, {"_id": 0})
    return pref or {"user_id": current_user["id"], "preferences": {}}


@router.put("/auth/preferences")
async def upsert_preferences(payload: dict, current_user: dict = Depends(get_current_user)):
    now = datetime.now(timezone.utc).isoformat()
    await db.pet_preferences.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"preferences": payload or {}, "updated_at": now}, "$setOnInsert": {"created_at": now, "user_id": current_user["id"]}},
        upsert=True,
    )
    return {"message": "Preferences updated"}
