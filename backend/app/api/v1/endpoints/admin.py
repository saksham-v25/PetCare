from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user, normalize_role
from app.db import db
from app.services.notifications import create_notification


router = APIRouter(tags=["admin"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_admin(current_user: dict) -> None:
    if normalize_role(current_user.get("role", "")) != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")


@router.get("/admin/pending-users")
async def get_pending_users(current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    users = await db.users.find(
        {"approved": False, "role": {"$in": ["shelter", "vet"]}, "approval_status": {"$ne": "rejected"}},
        {"_id": 0, "password": 0},
    ).sort("created_at", -1).to_list(500)
    return users


@router.post("/admin/approve-user/{user_id}")
async def approve_user(user_id: str, current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"approved": True, "approval_status": "approved", "updated_at": _now()}},
    )
    if user.get("role") == "shelter":
        await db.shelters.update_one(
            {"user_id": user_id},
            {"$set": {"approval_status": "approved", "updated_at": _now()}},
            upsert=True,
        )
    if user.get("role") == "vet":
        await db.veterinarians.update_one(
            {"user_id": user_id},
            {"$set": {"approval_status": "approved", "updated_at": _now()}},
            upsert=True,
        )
    await create_notification(
        user_id=user_id,
        title="Account approved",
        message="Your account has been approved by admin.",
        kind="success",
    )
    return {"message": "User approved"}


@router.post("/admin/reject-user/{user_id}")
async def reject_user(user_id: str, current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"approved": False, "approval_status": "rejected", "updated_at": _now()}},
    )
    if user.get("role") == "shelter":
        await db.shelters.update_one(
            {"user_id": user_id},
            {"$set": {"approval_status": "rejected", "updated_at": _now()}},
            upsert=True,
        )
    if user.get("role") == "vet":
        await db.veterinarians.update_one(
            {"user_id": user_id},
            {"$set": {"approval_status": "rejected", "updated_at": _now()}},
            upsert=True,
        )
    await create_notification(
        user_id=user_id,
        title="Account rejected",
        message="Your account request was not approved. Please contact support.",
        kind="error",
    )
    return {"message": "User rejected"}


@router.delete("/admin/delete-user/{user_id}")
async def delete_user(user_id: str, current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    role = normalize_role(user.get("role", "adopter"))

    if role == "shelter":
        pets = await db.pets.find({"shelter_id": user_id}, {"_id": 0, "id": 1}).to_list(1000)
        pet_ids = [pet["id"] for pet in pets]
        if pet_ids:
            await db.adoption_requests.delete_many({"pet_id": {"$in": pet_ids}})
            await db.favorites.delete_many({"pet_id": {"$in": pet_ids}})
            await db.appointments.delete_many({"pet_id": {"$in": pet_ids}})
            await db.pets.delete_many({"id": {"$in": pet_ids}})

    if role == "vet":
        await db.appointments.update_many(
            {"vet_id": user_id, "status": {"$in": ["pending", "confirmed"]}},
            {"$set": {"status": "cancelled_by_admin", "updated_at": _now()}},
        )
        await db.vet_availability.delete_many({"vet_id": user_id})

    if role == "adopter":
        await db.favorites.delete_many({"user_id": user_id})
        await db.adoption_requests.delete_many({"user_id": user_id})
        await db.appointments.delete_many({"user_id": user_id})

    result = await db.users.delete_one({"id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    await db.shelters.delete_many({"user_id": user_id})
    await db.veterinarians.delete_many({"user_id": user_id})
    await db.notifications.delete_many({"user_id": user_id})
    return {"message": "User deleted"}


@router.get("/admin/users")
async def list_all_users(current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    users = await db.users.find({}, {"_id": 0, "password": 0}).sort("created_at", -1).to_list(1000)
    return users


@router.get("/admin/pets")
async def list_all_pets(current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    pets = await db.pets.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return pets


@router.delete("/admin/pets/{pet_id}")
async def remove_pet_listing(pet_id: str, current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    pet = await db.pets.find_one({"id": pet_id}, {"_id": 0, "name": 1, "shelter_id": 1})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    pet_name = pet.get("name", "the pet")
    await db.adoption_requests.update_many(
        {"pet_id": pet_id, "status": {"$in": ["pending", "approved", "payment_received"]}},
        {"$set": {"status": "cancelled_by_admin", "updated_at": _now(), "cancelled_at": _now()}},
    )
    await db.appointments.update_many(
        {"pet_id": pet_id, "status": {"$in": ["pending", "confirmed"]}},
        {"$set": {"status": "cancelled_by_admin", "updated_at": _now(), "cancelled_at": _now()}},
    )
    result = await db.pets.delete_one({"id": pet_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Pet not found")
    await db.favorites.delete_many({"pet_id": pet_id})
    if pet.get("shelter_id"):
        await create_notification(
            user_id=pet["shelter_id"],
            title="Pet listing removed",
            message=f"Your listing for {pet_name} was removed by admin.",
            kind="warning",
            meta={"pet_id": pet_id},
        )
    return {"message": "Pet listing removed"}


@router.get("/admin/analytics")
async def get_analytics(current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    total_users = await db.users.count_documents({})
    total_pets = await db.pets.count_documents({})
    total_adoptions = await db.adoption_requests.count_documents({"status": {"$in": ["approved", "delivered", "payment_received"]}})
    total_appointments = await db.appointments.count_documents({})
    pending_approvals = await db.users.count_documents({"approved": False, "role": {"$in": ["shelter", "vet"]}, "approval_status": {"$ne": "rejected"}})

    month_prefix = datetime.now(timezone.utc).strftime("%Y-%m")
    payments_this_month = await db.payments.count_documents({"status": "captured", "captured_at": {"$regex": f"^{month_prefix}"}})
    revenue_rows = await db.payments.aggregate(
        [
            {"$match": {"status": "captured", "captured_at": {"$regex": f"^{month_prefix}"}}},
            {"$group": {"_id": None, "total_paise": {"$sum": "$amount_paise"}}},
        ]
    ).to_list(1)
    revenue_inr = round(((revenue_rows[0]["total_paise"] if revenue_rows else 0) / 100), 2)
    return {
        "total_users": total_users,
        "total_pets": total_pets,
        "total_adoptions": total_adoptions,
        "total_appointments": total_appointments,
        "pending_approvals": pending_approvals,
        "payments_this_month": payments_this_month,
        "monthly_revenue_inr": revenue_inr,
    }


@router.get("/admin/platform-stats")
async def platform_stats(current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    by_role = await db.users.aggregate(
        [{"$group": {"_id": "$role", "count": {"$sum": 1}}}]
    ).to_list(20)
    adoption_status = await db.adoption_requests.aggregate(
        [{"$group": {"_id": "$status", "count": {"$sum": 1}}}]
    ).to_list(20)
    appointment_status = await db.appointments.aggregate(
        [{"$group": {"_id": "$status", "count": {"$sum": 1}}}]
    ).to_list(20)
    return {
        "users_by_role": by_role,
        "adoptions_by_status": adoption_status,
        "appointments_by_status": appointment_status,
    }


@router.get("/admin/adoption-requests")
async def get_all_adoption_requests_admin(current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    rows = await db.adoption_requests.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return rows


@router.put("/admin/adoption-requests/{request_id}/cancel")
async def cancel_adoption_request_by_admin(request_id: str, current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    req = await db.adoption_requests.find_one({"id": request_id}, {"_id": 0})
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    pet = await db.pets.find_one({"id": req["pet_id"]}, {"_id": 0, "name": 1, "shelter_id": 1})
    pet_name = (pet or {}).get("name", "the pet")
    await db.adoption_requests.update_one(
        {"id": request_id},
        {"$set": {"status": "cancelled_by_admin", "updated_at": _now(), "cancelled_at": _now()}},
    )
    await db.pets.update_one(
        {"id": req["pet_id"]},
        {"$set": {"availability_status": "available", "adoption_status": "available", "reserved_for_user_id": None, "reserved_at": None, "updated_at": _now()}},
    )
    await create_notification(
        user_id=req["user_id"],
        title="Adoption request cancelled by admin",
        message=f"Your adoption request for {pet_name} was cancelled by admin.",
        kind="warning",
        meta={"request_id": request_id, "pet_id": req["pet_id"]},
    )
    if pet and pet.get("shelter_id"):
        await create_notification(
            user_id=pet["shelter_id"],
            title="Adoption request cancelled by admin",
            message=f"Admin cancelled the adoption request for {pet_name}.",
            kind="warning",
            meta={"request_id": request_id, "pet_id": req["pet_id"]},
        )
    return {"message": "Request cancelled by admin"}


@router.get("/admin/appointments")
async def get_all_appointments_admin(current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    rows = await db.appointments.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return rows


@router.put("/admin/appointments/{appointment_id}/cancel")
async def cancel_appointment_by_admin(appointment_id: str, current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    row = await db.appointments.find_one({"id": appointment_id}, {"_id": 0})
    if not row:
        raise HTTPException(status_code=404, detail="Appointment not found")
    await db.appointments.update_one(
        {"id": appointment_id},
        {"$set": {"status": "cancelled_by_admin", "updated_at": _now(), "cancelled_at": _now()}},
    )
    await create_notification(
        user_id=row["user_id"],
        title="Appointment cancelled by admin",
        message="An administrator cancelled your appointment.",
        kind="warning",
        meta={"appointment_id": appointment_id},
    )
    await create_notification(
        user_id=row["vet_id"],
        title="Appointment cancelled by admin",
        message="An administrator cancelled an appointment on your calendar.",
        kind="warning",
        meta={"appointment_id": appointment_id},
    )
    return {"message": "Appointment cancelled by admin"}


@router.get("/admin/payments/summary")
async def admin_payments_summary(current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    rows = await db.payments.find({"status": "captured"}, {"_id": 0}).sort("captured_at", -1).to_list(2000)
    by_role_inr = {"adopter": 0.0, "shelter": 0.0, "vet": 0.0}
    for item in rows:
        role = item.get("role") or "adopter"
        by_role_inr[role] = by_role_inr.get(role, 0.0) + (float(item.get("amount_paise", 0)) / 100)
    return {
        "total_revenue_inr": round(sum(by_role_inr.values()), 2),
        "by_role_inr": {k: round(v, 2) for k, v in by_role_inr.items()},
        "donation_tracker": [],
    }


@router.post("/admin/migrate-pet-images-to-cloudinary")
async def migrate_pet_images_to_cloudinary(current_user: dict = Depends(get_current_user)):
    _require_admin(current_user)
    # Migration is currently a no-op in refactored API. Keep endpoint for backward compatibility.
    return {"message": "Migration endpoint kept for compatibility", "migrated": 0}
