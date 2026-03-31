import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile

from app import legacy
from app.core.security import get_current_user, normalize_role
from app.db import db
from app.schemas.api import PetUpdateRequest
from app.services.notifications import create_notification


router = APIRouter(tags=["pets"])

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
UPLOAD_DIR = Path(__file__).resolve().parents[4] / "uploads" / "pets"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _to_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _save_pet_image(image: UploadFile) -> str:
    if image.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=415, detail="Unsupported image type")
    raw = await image.read()
    if len(raw) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Image too large (max 5MB)")
    ext = os.path.splitext(image.filename or "")[1].lower() or ".jpg"
    filename = f"{uuid.uuid4()}{ext}"
    dst = UPLOAD_DIR / filename
    dst.write_bytes(raw)
    return f"/uploads/pets/{filename}"


def _bool_filter(value: Optional[bool], field: str, query: dict) -> None:
    if value is None:
        return
    if field == "vaccinated":
        query["vaccination_status"] = "complete" if value else {"$ne": "complete"}


async def _ensure_pet_owner_or_admin(pet_id: str, current_user: dict) -> dict:
    pet = await db.pets.find_one({"id": pet_id}, {"_id": 0})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    role = normalize_role(current_user.get("role", ""))
    if role != "admin" and pet.get("shelter_id") != current_user.get("id"):
        raise HTTPException(status_code=403, detail="Not authorized")
    return pet


@router.post("/pets")
async def create_pet(
    name: str = Form(...),
    breed: str = Form(...),
    age: int = Form(...),
    gender: str = Form("unknown"),
    health_status: str = Form("unknown"),
    description: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    species: str = Form("dog"),
    size: str = Form("unknown"),
    color: Optional[str] = Form(None),
    temperament_tags: Optional[str] = Form(None),
    vaccination_status: str = Form("unknown"),
    sterilization_status: str = Form("unknown"),
    deworming_status: str = Form("unknown"),
    health_notes: Optional[str] = Form(None),
    adoption_fee: int = Form(0),
    location: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user),
):
    role = normalize_role(current_user["role"])
    if role not in {"shelter", "admin"}:
        raise HTTPException(status_code=403, detail="Shelter access required")
    if role == "shelter" and not current_user.get("approved"):
        raise HTTPException(status_code=403, detail="Shelter account is pending approval")
    if age < 0 or age > 40:
        raise HTTPException(status_code=422, detail="Invalid age")

    shelter_id = current_user["id"] if role == "shelter" else (current_user.get("id") or current_user.get("user_id"))
    image_urls = []
    if image:
        image_urls.append(await _save_pet_image(image))

    now = _to_iso()
    pet_doc = {
        "id": str(uuid.uuid4()),
        "name": name.strip(),
        "species": species.strip().lower(),
        "breed": breed.strip(),
        "age": age,
        "gender": gender.strip().lower(),
        "size": size.strip().lower(),
        "color": color.strip() if color else None,
        "description": description,
        "temperament_tags": [tag.strip() for tag in (temperament_tags or "").split(",") if tag.strip()],
        "vaccination_status": vaccination_status,
        "sterilization_status": sterilization_status,
        "deworming_status": deworming_status,
        "health_notes": health_notes,
        "health_status": health_status,
        "adoption_fee": max(0, adoption_fee),
        "location": location or current_user.get("location"),
        "availability_status": "available",
        "adoption_status": "available",
        "image": image_urls[0] if image_urls else None,
        "image_urls": image_urls,
        "shelter_id": shelter_id,
        "created_at": now,
        "updated_at": now,
    }
    await db.pets.insert_one(pet_doc.copy())
    return pet_doc


@router.get("/pets")
async def list_pets(
    species: Optional[str] = None,
    breed: Optional[str] = None,
    min_age: Optional[int] = Query(default=None, ge=0, le=40),
    max_age: Optional[int] = Query(default=None, ge=0, le=40),
    gender: Optional[str] = None,
    size: Optional[str] = None,
    location: Optional[str] = None,
    min_fee: Optional[int] = Query(default=None, ge=0),
    max_fee: Optional[int] = Query(default=None, ge=0),
    vaccinated: Optional[bool] = None,
    availability: Optional[str] = None,
    status: Optional[str] = None,  # compatibility
    limit: int = Query(default=100, ge=1, le=300),
):
    query = {}
    if species:
        query["species"] = species.strip().lower()
    if breed:
        query["breed"] = {"$regex": breed.strip(), "$options": "i"}
    if min_age is not None or max_age is not None:
        query["age"] = {}
        if min_age is not None:
            query["age"]["$gte"] = min_age
        if max_age is not None:
            query["age"]["$lte"] = max_age
    if gender:
        query["gender"] = gender.strip().lower()
    if size:
        query["size"] = size.strip().lower()
    if location:
        query["location"] = {"$regex": location.strip(), "$options": "i"}
    if min_fee is not None or max_fee is not None:
        query["adoption_fee"] = {}
        if min_fee is not None:
            query["adoption_fee"]["$gte"] = min_fee
        if max_fee is not None:
            query["adoption_fee"]["$lte"] = max_fee
    _bool_filter(vaccinated, "vaccinated", query)
    if availability:
        query["availability_status"] = availability
    if status:
        query["adoption_status"] = status

    pets = await db.pets.find(query, {"_id": 0}).sort("created_at", -1).to_list(limit)
    return pets


@router.get("/pets/{pet_id}")
async def get_pet(pet_id: str):
    pet = await db.pets.find_one({"id": pet_id}, {"_id": 0})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    return pet


@router.put("/pets/{pet_id}")
async def update_pet(
    pet_id: str,
    payload: PetUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    pet = await _ensure_pet_owner_or_admin(pet_id, current_user)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No updates provided")
    updates["updated_at"] = _to_iso()
    if "availability_status" in updates:
        updates["adoption_status"] = updates["availability_status"]
    await db.pets.update_one({"id": pet["id"]}, {"$set": updates})
    return {"message": "Pet updated"}


@router.put("/pets/{pet_id}/status")
async def update_pet_status(
    pet_id: str,
    status: str,
    current_user: dict = Depends(get_current_user),
):
    pet = await _ensure_pet_owner_or_admin(pet_id, current_user)
    value = status.strip().lower()
    if value not in {"available", "reserved", "adopted", "unavailable", "pending"}:
        raise HTTPException(status_code=422, detail="Invalid status")
    await db.pets.update_one(
        {"id": pet["id"]},
        {"$set": {"availability_status": value, "adoption_status": value, "updated_at": _to_iso()}},
    )
    return {"message": "Status updated"}


@router.delete("/pets/{pet_id}")
async def delete_pet(
    pet_id: str,
    current_user: dict = Depends(get_current_user),
):
    pet = await _ensure_pet_owner_or_admin(pet_id, current_user)
    role = normalize_role(current_user.get("role", ""))
    cancellation_status = "cancelled_by_admin" if role == "admin" else "cancelled_by_shelter"
    await db.adoption_requests.update_many(
        {"pet_id": pet["id"], "status": {"$in": ["pending", "approved", "payment_received"]}},
        {"$set": {"status": cancellation_status, "updated_at": _to_iso(), "cancelled_at": _to_iso()}},
    )
    await db.appointments.update_many(
        {"pet_id": pet["id"], "status": {"$in": ["pending", "confirmed"]}},
        {"$set": {"status": cancellation_status, "updated_at": _to_iso(), "cancelled_at": _to_iso()}},
    )
    await db.pets.delete_one({"id": pet["id"]})
    await db.favorites.delete_many({"pet_id": pet["id"]})
    return {"message": "Pet deleted"}


@router.get("/shelter/pets")
async def get_shelter_pets(current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")
    if not current_user.get("approved"):
        raise HTTPException(status_code=403, detail="Shelter account is pending approval")
    pets = await db.pets.find({"shelter_id": current_user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(300)
    return pets


@router.post("/pets/{pet_id}/favorite")
async def favorite_pet(
    pet_id: str,
    current_user: dict = Depends(get_current_user),
):
    role = normalize_role(current_user["role"])
    if role not in {"adopter", "user"}:
        raise HTTPException(status_code=403, detail="User access required")
    pet = await db.pets.find_one({"id": pet_id}, {"_id": 0, "name": 1})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")

    now = _to_iso()
    await db.favorites.update_one(
        {"user_id": current_user["id"], "pet_id": pet_id},
        {
            "$set": {"updated_at": now},
            "$setOnInsert": {
                "id": str(uuid.uuid4()),
                "user_id": current_user["id"],
                "pet_id": pet_id,
                "created_at": now,
            },
        },
        upsert=True,
    )
    return {"message": "Pet saved to favorites"}


@router.delete("/pets/{pet_id}/favorite")
async def unfavorite_pet(
    pet_id: str,
    current_user: dict = Depends(get_current_user),
):
    role = normalize_role(current_user["role"])
    if role not in {"adopter", "user"}:
        raise HTTPException(status_code=403, detail="User access required")
    await db.favorites.delete_one({"user_id": current_user["id"], "pet_id": pet_id})
    return {"message": "Pet removed from favorites"}


@router.get("/favorites/pets")
async def list_favorites(current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role not in {"adopter", "user"}:
        raise HTTPException(status_code=403, detail="User access required")
    docs = await db.favorites.find({"user_id": current_user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(300)
    pet_ids = [item["pet_id"] for item in docs]
    pets = await db.pets.find({"id": {"$in": pet_ids}}, {"_id": 0}).to_list(len(pet_ids) or 1)
    pet_map = {pet["id"]: pet for pet in pets}
    return [pet_map[item["pet_id"]] for item in docs if item["pet_id"] in pet_map]


@router.get("/pets/{pet_id}/passport")
async def get_pet_passport(pet_id: str, current_user: dict = Depends(get_current_user)):
    payload = {"user_id": current_user["id"], "role": current_user["role"], "location": current_user.get("location")}
    return await legacy.get_pet_passport(pet_id, payload)


@router.post("/pets/{pet_id}/passport/scan-delivery")
async def confirm_delivery_by_qr_scan(pet_id: str, payload: legacy.DeliveryScanRequest, current_user: dict = Depends(get_current_user)):
    current_payload = {"user_id": current_user["id"], "role": current_user["role"], "location": current_user.get("location")}
    return await legacy.confirm_delivery_by_qr_scan(pet_id, payload, current_payload)


@router.post("/pets/{pet_id}/pet-unavailable-notify")
async def notify_pet_unavailable(
    pet_id: str,
    current_user: dict = Depends(get_current_user),
):
    pet = await _ensure_pet_owner_or_admin(pet_id, current_user)
    favorite_docs = await db.favorites.find({"pet_id": pet_id}, {"_id": 0, "user_id": 1}).to_list(500)
    for fav in favorite_docs:
        await create_notification(
            user_id=fav["user_id"],
            title="Pet no longer available",
            message=f"{pet.get('name', 'A pet')} is no longer available for adoption.",
            kind="warning",
            meta={"pet_id": pet_id},
        )
    return {"message": "Notifications sent", "count": len(favorite_docs)}
