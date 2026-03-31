import asyncio
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import uuid

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext


pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


async def seed_db():
    root = Path(__file__).parent
    load_dotenv(root / ".env")

    mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.environ.get("DB_NAME", "pet_care_db")
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]

    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    users = [
        {
            "id": "seed-admin",
            "name": "PetCare Admin",
            "email": "admin2@petcare.com",
            "password": hash_password("admin123"),
            "role": "admin",
            "approved": True,
            "created_at": now_iso,
            "updated_at": now_iso,
        },
        {
            "id": "seed-adopter",
            "name": "Ananya User",
            "email": "user@test.com",
            "password": hash_password("test123"),
            "role": "adopter",
            "approved": True,
            "location": "Mumbai",
            "created_at": now_iso,
            "updated_at": now_iso,
        },
        {
            "id": "seed-shelter",
            "name": "Happy Paws Shelter",
            "email": "shelter2@petcare.com",
            "password": hash_password("shelter123"),
            "role": "shelter",
            "shelter_name": "Happy Paws Shelter",
            "location": "Mumbai",
            "approved": True,
            "created_at": now_iso,
            "updated_at": now_iso,
        },
        {
            "id": "seed-vet",
            "name": "Dr. Mira Shah",
            "email": "vet2@petcare.com",
            "password": hash_password("vet123"),
            "role": "vet",
            "specialization": "Small Animal Medicine",
            "clinic_name": "City Vet Care",
            "experience_years": 8,
            "consultation_fee": 499,
            "location": "Mumbai",
            "approved": True,
            "created_at": now_iso,
            "updated_at": now_iso,
        },
    ]

    for user in users:
        await db.users.update_one(
            {"email": user["email"]},
            {"$set": user, "$setOnInsert": {"id": user["id"]}},
            upsert=True,
        )

    await db.shelters.update_one(
        {"user_id": "seed-shelter"},
        {
            "$set": {
                "id": "seed-shelter",
                "user_id": "seed-shelter",
                "name": "Happy Paws Shelter",
                "location": "Mumbai",
                "approval_status": "approved",
                "updated_at": now_iso,
            },
            "$setOnInsert": {"created_at": now_iso},
        },
        upsert=True,
    )
    await db.veterinarians.update_one(
        {"user_id": "seed-vet"},
        {
            "$set": {
                "id": "seed-vet",
                "user_id": "seed-vet",
                "full_name": "Dr. Mira Shah",
                "clinic_name": "City Vet Care",
                "specialization": "Small Animal Medicine",
                "experience_years": 8,
                "consultation_fee": 499,
                "approval_status": "approved",
                "updated_at": now_iso,
            },
            "$setOnInsert": {"created_at": now_iso},
        },
        upsert=True,
    )

    pets = [
        {
            "id": "seed-pet-1",
            "name": "Max",
            "species": "dog",
            "breed": "Golden Retriever",
            "age": 2,
            "gender": "male",
            "size": "large",
            "color": "gold",
            "description": "Friendly and playful family dog.",
            "temperament_tags": ["friendly", "active"],
            "vaccination_status": "complete",
            "sterilization_status": "sterilized",
            "deworming_status": "complete",
            "health_notes": "Healthy",
            "health_status": "Healthy",
            "adoption_fee": 799,
            "location": "Mumbai",
            "availability_status": "available",
            "adoption_status": "available",
            "shelter_id": "seed-shelter",
            "image_urls": [],
            "image": None,
            "created_at": now_iso,
            "updated_at": now_iso,
        },
        {
            "id": "seed-pet-2",
            "name": "Luna",
            "species": "cat",
            "breed": "Siamese",
            "age": 1,
            "gender": "female",
            "size": "small",
            "color": "cream",
            "description": "Calm and affectionate indoor cat.",
            "temperament_tags": ["calm", "gentle"],
            "vaccination_status": "complete",
            "sterilization_status": "sterilized",
            "deworming_status": "complete",
            "health_notes": "Healthy",
            "health_status": "Healthy",
            "adoption_fee": 599,
            "location": "Mumbai",
            "availability_status": "available",
            "adoption_status": "available",
            "shelter_id": "seed-shelter",
            "image_urls": [],
            "image": None,
            "created_at": now_iso,
            "updated_at": now_iso,
        },
    ]
    for pet in pets:
        await db.pets.update_one({"id": pet["id"]}, {"$set": pet}, upsert=True)

    await db.favorites.update_one(
        {"user_id": "seed-adopter", "pet_id": "seed-pet-1"},
        {
            "$set": {"updated_at": now_iso},
            "$setOnInsert": {
                "id": str(uuid.uuid4()),
                "user_id": "seed-adopter",
                "pet_id": "seed-pet-1",
                "created_at": now_iso,
            },
        },
        upsert=True,
    )

    adoption_id = "seed-adoption-1"
    await db.adoption_requests.update_one(
        {"id": adoption_id},
        {
            "$set": {
                "id": adoption_id,
                "user_id": "seed-adopter",
                "pet_id": "seed-pet-1",
                "status": "pending",
                "message": "I would love to adopt Max.",
                "created_at": now_iso,
                "updated_at": now_iso,
            }
        },
        upsert=True,
    )

    tomorrow = (now + timedelta(days=1)).date().isoformat()
    await db.vet_availability.update_one(
        {"id": "seed-slot-1"},
        {
            "$set": {
                "id": "seed-slot-1",
                "vet_id": "seed-vet",
                "date": tomorrow,
                "start_time": "10:00",
                "end_time": "13:00",
                "slot_minutes": 30,
                "is_active": True,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
        },
        upsert=True,
    )

    await db.appointments.update_one(
        {"id": "seed-appointment-1"},
        {
            "$set": {
                "id": "seed-appointment-1",
                "user_id": "seed-adopter",
                "vet_id": "seed-vet",
                "pet_id": "seed-pet-1",
                "pet_name": "Max",
                "appointment_type": "consultation",
                "symptoms": "Mild itching",
                "reason": "Skin check",
                "appointment_date": tomorrow,
                "appointment_time": "10:30",
                "date": tomorrow,
                "time": "10:30",
                "status": "pending",
                "created_at": now_iso,
                "updated_at": now_iso,
            }
        },
        upsert=True,
    )

    await db.notifications.update_one(
        {"user_id": "seed-adopter", "title": "Welcome to PetCare"},
        {
            "$set": {
                "message": "Your demo account is ready.",
                "kind": "info",
                "read": False,
                "meta": {},
                "updated_at": now_iso,
            },
            "$setOnInsert": {
                "id": str(uuid.uuid4()),
                "user_id": "seed-adopter",
                "title": "Welcome to PetCare",
                "created_at": now_iso,
            },
        },
        upsert=True,
    )

    print("Seed data created/updated successfully.")
    client.close()


if __name__ == "__main__":
    asyncio.run(seed_db())
