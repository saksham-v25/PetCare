import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from pathlib import Path
from dotenv import load_dotenv
from passlib.context import CryptContext
from datetime import datetime, timezone
import uuid

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

async def seed_db():
    # Load env from backend folder
    ROOT_DIR = Path(__file__).parent
    backend_env = ROOT_DIR / '.env'
    load_dotenv(backend_env)
    
    mongo_url = os.environ.get('MONGO_URL', "mongodb://localhost:27017")
    db_name = os.environ.get('DB_NAME', "pet_care_db")
    
    print(f"Connecting to MongoDB: {mongo_url}")
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    # --- Users ---
    users_data = [
        {
            "id": str(uuid.uuid4()),
            "name": "Test User",
            "email": "user@test.com",
            "password": hash_password("test123"),
            "role": "adopter",
            "approved": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Shelter Manager",
            "email": "shelter2@petcare.com",
            "password": hash_password("shelter123"),
            "role": "shelter",
            "shelter_name": "PetCare Sanctuary",
            "approved": True,
            "location": "New York",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Dr. Sarah Vet",
            "email": "vet2@petcare.com",
            "password": hash_password("vet123"),
            "role": "vet",
            "specialization": "General Medicine",
            "approved": True,
            "location": "New York",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Super Admin",
            "email": "admin2@petcare.com",
            "password": hash_password("admin123"),
            "role": "admin",
            "approved": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    
    print("Seeding Users...")
    for user in users_data:
        existing = await db.users.find_one({"email": user["email"]})
        if not existing:
            await db.users.insert_one(user)
            print(f"Created user: {user['email']}")
        else:
            print(f"User already exists: {user['email']}")
            
    # Get Shelter ID for Pet seeding
    shelter_user = await db.users.find_one({"email": "shelter2@petcare.com"})
    if not shelter_user:
        print("CRITICAL: Shelter account not found after seeding attempt.")
        return
        
    shelter_id = shelter_user["id"]
    
    # --- Pets ---
    pets_data = [
        {
            "id": str(uuid.uuid4()),
            "shelter_id": shelter_id,
            "name": "Max",
            "breed": "Golden Retriever",
            "age": 2,
            "gender": "Male",
            "health_status": "Healthy",
            "adoption_status": "available",
            "description": "Friendly and outgoing. Loves to play fetch and swim.",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "shelter_id": shelter_id,
            "name": "Luna",
            "breed": "Siamese Cat",
            "age": 1,
            "gender": "Female",
            "health_status": "Healthy",
            "adoption_status": "available",
            "description": "Vocal and affectionate. Enjoys cozy spots and head scratches.",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "shelter_id": shelter_id,
            "name": "Bella",
            "breed": "Beagle",
            "age": 4,
            "gender": "Female",
            "health_status": "Healthy",
            "adoption_status": "available",
            "description": "Curious and sweet. Has a great nose for adventure.",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "shelter_id": shelter_id,
            "name": "Charlie",
            "breed": "Poodle",
            "age": 3,
            "gender": "Male",
            "health_status": "Healthy",
            "adoption_status": "available",
            "description": "Highly intelligent and elegant. Quick to learn new tricks.",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "shelter_id": shelter_id,
            "name": "Milo",
            "breed": "Maine Coon Cat",
            "age": 2,
            "gender": "Male",
            "health_status": "Healthy",
            "adoption_status": "available",
            "description": "A gentle giant. Fluffy, calm, and loves to be around people.",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "shelter_id": shelter_id,
            "name": "Daisy",
            "breed": "Husky",
            "age": 5,
            "gender": "Female",
            "health_status": "Healthy",
            "adoption_status": "available",
            "description": "Loyal and energetic. Prefers cool weather and long walks.",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    
    print("Seeding Pets...")
    for pet in pets_data:
        existing = await db.pets.find_one({"name": pet["name"], "shelter_id": shelter_id})
        if not existing:
            await db.pets.insert_one(pet)
            print(f"Created pet: {pet['name']}")
        else:
            print(f"Pet already exists: {pet['name']}")
            
    print("\nDatabase Seeding Completed Successfully!")
    client.close()

if __name__ == "__main__":
    asyncio.run(seed_db())
