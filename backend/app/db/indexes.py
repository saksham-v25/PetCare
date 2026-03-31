from app.db import db


async def ensure_indexes() -> None:
    async def _safe_index(create_call):
        try:
            await create_call
        except Exception:
            # Startup should stay resilient even on legacy duplicate data.
            pass

    await _safe_index(db.users.create_index("id", unique=True))
    await _safe_index(db.users.create_index("email", unique=True))
    await _safe_index(db.users.create_index([("role", 1), ("approved", 1)]))

    await _safe_index(db.pets.create_index("id", unique=True))
    await _safe_index(db.pets.create_index([("shelter_id", 1), ("created_at", -1)]))
    await _safe_index(db.pets.create_index([("availability_status", 1), ("species", 1), ("breed", 1)]))

    await _safe_index(db.adoption_requests.create_index("id", unique=True))
    await _safe_index(db.adoption_requests.create_index([("user_id", 1), ("pet_id", 1)], unique=True))
    await _safe_index(db.adoption_requests.create_index([("pet_id", 1), ("status", 1)]))

    await _safe_index(db.appointments.create_index("id", unique=True))
    await _safe_index(db.appointments.create_index([("vet_id", 1), ("appointment_date", 1), ("appointment_time", 1)]))
    await _safe_index(db.appointments.create_index([("user_id", 1), ("created_at", -1)]))

    await _safe_index(db.favorites.create_index([("user_id", 1), ("pet_id", 1)], unique=True))
    await _safe_index(db.notifications.create_index([("user_id", 1), ("created_at", -1)]))
    await _safe_index(db.notifications.create_index([("user_id", 1), ("read", 1)]))

    await _safe_index(db.vet_availability.create_index([("vet_id", 1), ("date", 1), ("start_time", 1)], unique=True))

    await _safe_index(db.pet_preferences.create_index([("user_id", 1)], unique=True))
    await _safe_index(db.health_assistant_logs.create_index([("user_id", 1), ("created_at", -1)]))
    await _safe_index(db.health_assistant_logs.create_index([("route", 1), ("created_at", -1)]))
