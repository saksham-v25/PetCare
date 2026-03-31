from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user, normalize_role
from app.db import db
from app.schemas.api import MedicalRecordCreateRequest


router = APIRouter(tags=["medical-records"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@router.post("/medical-records")
async def create_medical_record(
    payload: MedicalRecordCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    role = normalize_role(current_user["role"])
    if role != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")

    pet = await db.pets.find_one({"id": payload.pet_id}, {"_id": 0, "id": 1})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")

    now = _now()
    doc = {
        "id": str(uuid.uuid4()),
        "pet_id": payload.pet_id,
        "vet_id": current_user["id"],
        "diagnosis": payload.diagnosis,
        "prescription": payload.prescription,
        "vaccination_date": payload.vaccination_date.isoformat() if payload.vaccination_date else None,
        "notes": payload.notes,
        "created_at": now,
        "updated_at": now,
    }
    await db.pet_health_records.insert_one(doc.copy())
    # Backward compatibility mirror for existing legacy consumers.
    await db.medical_records.insert_one(doc.copy())
    return doc


@router.get("/medical-records/pet/{pet_id}")
async def get_pet_medical_records(pet_id: str, current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role not in {"vet", "adopter", "shelter", "admin"}:
        raise HTTPException(status_code=403, detail="Access denied")

    rows = await db.pet_health_records.find({"pet_id": pet_id}, {"_id": 0}).sort("created_at", -1).to_list(500)
    if not rows:
        rows = await db.medical_records.find({"pet_id": pet_id}, {"_id": 0}).sort("created_at", -1).to_list(500)

    for item in rows:
        vet = await db.users.find_one({"id": item.get("vet_id")}, {"_id": 0, "password": 0})
        item["vet"] = vet
    return rows
