from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user, normalize_role
from app.db import db
from app.schemas.api import (
    AppointmentCreateRequest,
    AppointmentNotesRequest,
    AppointmentRescheduleRequest,
    VetAvailabilityCreateRequest,
)
from app.services.notifications import create_notification


router = APIRouter(tags=["appointments"])

VET_MUTABLE_APPOINTMENT_STATUSES = {"confirmed", "completed", "cancelled"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _vet_exists_and_approved(vet_id: str) -> dict:
    vet = await db.users.find_one({"id": vet_id, "role": "vet", "approved": True}, {"_id": 0, "password": 0})
    if not vet:
        raise HTTPException(status_code=404, detail="Approved veterinarian not found")
    return vet


async def _vet_has_active_slots(vet_id: str) -> bool:
    slot = await db.vet_availability.find_one({"vet_id": vet_id, "is_active": True}, {"_id": 0, "id": 1})
    return slot is not None


@router.get("/vets")
async def list_vets():
    vets = await db.users.find({"role": "vet", "approved": True}, {"_id": 0, "password": 0}).to_list(300)
    return vets


@router.get("/vets/{vet_id}")
async def get_vet_details(vet_id: str):
    return await _vet_exists_and_approved(vet_id)


@router.post("/vet/availability")
async def create_availability_slot(payload: VetAvailabilityCreateRequest, current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")
    if not current_user.get("approved"):
        raise HTTPException(status_code=403, detail="Vet account is pending approval")
    slot = {
        "id": str(uuid.uuid4()),
        "vet_id": current_user["id"],
        "date": payload.date.isoformat(),
        "start_time": payload.start_time,
        "end_time": payload.end_time,
        "slot_minutes": payload.slot_minutes,
        "is_active": payload.is_active,
        "created_at": _now(),
        "updated_at": _now(),
    }
    await db.vet_availability.insert_one(slot.copy())
    return slot


@router.put("/vet/availability/{slot_id}")
async def update_availability_slot(
    slot_id: str,
    payload: VetAvailabilityCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    role = normalize_role(current_user["role"])
    if role != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")
    if not current_user.get("approved"):
        raise HTTPException(status_code=403, detail="Vet account is pending approval")
    result = await db.vet_availability.update_one(
        {"id": slot_id, "vet_id": current_user["id"]},
        {
            "$set": {
                "date": payload.date.isoformat(),
                "start_time": payload.start_time,
                "end_time": payload.end_time,
                "slot_minutes": payload.slot_minutes,
                "is_active": payload.is_active,
                "updated_at": _now(),
            }
        },
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Availability slot not found")
    return {"message": "Availability updated"}


@router.get("/vet/availability/{vet_id}")
async def list_vet_availability(vet_id: str):
    await _vet_exists_and_approved(vet_id)
    slots = await db.vet_availability.find({"vet_id": vet_id, "is_active": True}, {"_id": 0}).sort("date", 1).to_list(500)
    return slots


@router.post("/appointments")
async def book_appointment(payload: AppointmentCreateRequest, current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")

    await _vet_exists_and_approved(payload.vet_id)
    appointment_date = payload.appointment_date.isoformat()
    now = _now()

    conflict = await db.appointments.find_one(
        {
            "vet_id": payload.vet_id,
            "appointment_date": appointment_date,
            "appointment_time": payload.appointment_time,
            "status": {"$in": ["pending", "confirmed"]},
        },
        {"_id": 0, "id": 1},
    )
    if conflict:
        raise HTTPException(status_code=409, detail="Selected slot is already booked")

    vet_has_slots = await _vet_has_active_slots(payload.vet_id)
    if vet_has_slots:
        active_slot = await db.vet_availability.find_one(
            {
                "vet_id": payload.vet_id,
                "date": appointment_date,
                "start_time": {"$lte": payload.appointment_time},
                "end_time": {"$gt": payload.appointment_time},
                "is_active": True,
            },
            {"_id": 0},
        )
        if active_slot is None:
            raise HTTPException(status_code=400, detail="Selected slot is not available")

    appointment = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "vet_id": payload.vet_id,
        "pet_id": payload.pet_id,
        "pet_name": payload.pet_name,
        "appointment_type": payload.appointment_type,
        "symptoms": payload.symptoms,
        "reason": payload.reason,
        "appointment_date": appointment_date,
        "appointment_time": payload.appointment_time,
        "date": appointment_date,  # compatibility
        "time": payload.appointment_time,  # compatibility
        "status": "pending",
        "consultation_notes": None,
        "follow_up_recommendation": None,
        "created_at": now,
        "updated_at": now,
    }
    await db.appointments.insert_one(appointment.copy())

    await create_notification(
        user_id=payload.vet_id,
        title="New appointment request",
        message=f"{current_user.get('name', 'A user')} booked {appointment_date} at {payload.appointment_time}.",
        kind="info",
        meta={"appointment_id": appointment["id"]},
    )
    return appointment


@router.get("/appointments/my-appointments")
async def list_user_appointments(current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")
    docs = await db.appointments.find({"user_id": current_user["id"]}, {"_id": 0}).sort("appointment_date", -1).to_list(500)
    for doc in docs:
        vet = await db.users.find_one({"id": doc["vet_id"]}, {"_id": 0, "password": 0})
        doc["vet"] = vet
    return docs


@router.get("/vet/appointments")
async def list_vet_appointments(current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")
    if not current_user.get("approved"):
        raise HTTPException(status_code=403, detail="Vet account is pending approval")
    docs = await db.appointments.find({"vet_id": current_user["id"]}, {"_id": 0}).sort("appointment_date", -1).to_list(500)
    for doc in docs:
        user = await db.users.find_one({"id": doc["user_id"]}, {"_id": 0, "password": 0})
        doc["user"] = user
    return docs


@router.put("/appointments/{appointment_id}/status")
async def update_appointment_status(
    appointment_id: str,
    new_status: str,
    current_user: dict = Depends(get_current_user),
):
    role = normalize_role(current_user["role"])
    if role != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")
    if not current_user.get("approved"):
        raise HTTPException(status_code=403, detail="Vet account is pending approval")
    status_value = new_status.strip().lower()
    if status_value not in VET_MUTABLE_APPOINTMENT_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid status")
    result = await db.appointments.update_one(
        {"id": appointment_id, "vet_id": current_user["id"]},
        {"$set": {"status": status_value, "updated_at": _now()}},
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Appointment not found")
    appointment = await db.appointments.find_one({"id": appointment_id}, {"_id": 0})
    if appointment:
        await create_notification(
            user_id=appointment["user_id"],
            title="Appointment status updated",
            message=f"Your appointment is now {status_value}.",
            kind="info",
            meta={"appointment_id": appointment_id},
        )
    return {"message": "Status updated"}


@router.put("/appointments/{appointment_id}/cancel")
async def cancel_appointment_by_adopter(appointment_id: str, current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")
    appointment = await db.appointments.find_one({"id": appointment_id}, {"_id": 0})
    if not appointment or appointment.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.get("status") in {"cancelled", "cancelled_by_admin", "completed"}:
        raise HTTPException(status_code=400, detail="Appointment already closed")

    await db.appointments.update_one(
        {"id": appointment_id},
        {"$set": {"status": "cancelled", "updated_at": _now(), "cancelled_at": _now()}},
    )
    await create_notification(
        user_id=appointment["vet_id"],
        title="Appointment cancelled",
        message="A user cancelled an appointment.",
        kind="warning",
        meta={"appointment_id": appointment_id},
    )
    return {"message": "Appointment cancelled"}


@router.put("/vet/appointments/{appointment_id}/cancel")
async def cancel_appointment_by_vet(appointment_id: str, current_user: dict = Depends(get_current_user)):
    role = normalize_role(current_user["role"])
    if role != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")
    if not current_user.get("approved"):
        raise HTTPException(status_code=403, detail="Vet account is pending approval")
    appointment = await db.appointments.find_one({"id": appointment_id}, {"_id": 0})
    if not appointment or appointment.get("vet_id") != current_user["id"]:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.get("status") in {"cancelled", "cancelled_by_admin", "completed"}:
        raise HTTPException(status_code=400, detail="Appointment already closed")

    await db.appointments.update_one(
        {"id": appointment_id},
        {"$set": {"status": "cancelled", "updated_at": _now(), "cancelled_at": _now()}},
    )
    await create_notification(
        user_id=appointment["user_id"],
        title="Appointment cancelled by vet",
        message="Your veterinarian cancelled this appointment.",
        kind="warning",
        meta={"appointment_id": appointment_id},
    )
    return {"message": "Appointment cancelled by vet"}


@router.put("/appointments/{appointment_id}/reschedule")
async def reschedule_appointment(
    appointment_id: str,
    payload: AppointmentRescheduleRequest,
    current_user: dict = Depends(get_current_user),
):
    role = normalize_role(current_user["role"])
    if role not in {"adopter", "vet"}:
        raise HTTPException(status_code=403, detail="Not authorized")

    appointment = await db.appointments.find_one({"id": appointment_id}, {"_id": 0})
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if role == "adopter" and appointment.get("user_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    if role == "vet" and appointment.get("vet_id") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    if appointment.get("status") in {"completed", "cancelled", "cancelled_by_admin"}:
        raise HTTPException(status_code=400, detail="Cannot reschedule closed appointment")

    conflict = await db.appointments.find_one(
        {
            "id": {"$ne": appointment_id},
            "vet_id": appointment["vet_id"],
            "appointment_date": payload.appointment_date.isoformat(),
            "appointment_time": payload.appointment_time,
            "status": {"$in": ["pending", "confirmed"]},
        },
        {"_id": 0, "id": 1},
    )
    if conflict:
        raise HTTPException(status_code=409, detail="Target slot already booked")

    await db.appointments.update_one(
        {"id": appointment_id},
        {
            "$set": {
                "appointment_date": payload.appointment_date.isoformat(),
                "appointment_time": payload.appointment_time,
                "date": payload.appointment_date.isoformat(),
                "time": payload.appointment_time,
                "status": "pending",
                "updated_at": _now(),
            }
        },
    )
    return {"message": "Appointment rescheduled"}


@router.put("/appointments/{appointment_id}/notes")
async def add_consultation_notes(
    appointment_id: str,
    payload: AppointmentNotesRequest,
    current_user: dict = Depends(get_current_user),
):
    role = normalize_role(current_user["role"])
    if role != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")
    result = await db.appointments.update_one(
        {"id": appointment_id, "vet_id": current_user["id"]},
        {
            "$set": {
                "consultation_notes": payload.consultation_notes,
                "follow_up_recommendation": payload.follow_up_recommendation,
                "updated_at": _now(),
            }
        },
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return {"message": "Consultation notes saved"}
