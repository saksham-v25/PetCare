import argparse
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv
from pymongo import MongoClient


def estimate_age_from_lifespan(lifespan_text: Optional[str]) -> int:
    if not lifespan_text:
        return 3
    numbers = [int(token) for token in "".join(ch if ch.isdigit() else " " for ch in lifespan_text).split() if token.isdigit()]
    if not numbers:
        return 3
    low = min(numbers)
    high = max(numbers)
    return max(1, min(int(round((low + high) / 2)), 12))


def dog_api_get(path: str, api_key: str, base_url: str, params: Optional[Dict[str, Any]] = None) -> Any:
    headers = {"x-api-key": api_key}
    response = requests.get(f"{base_url}{path}", headers=headers, params=params or {}, timeout=20)
    response.raise_for_status()
    return response.json()


def parse_args():
    parser = argparse.ArgumentParser(description="Import dogs from TheDogAPI into MongoDB pets collection.")
    parser.add_argument("--limit", type=int, default=30, help="Number of dogs to insert (default: 30)")
    parser.add_argument("--start-page", type=int, default=0, help="TheDogAPI page to start from (default: 0)")
    parser.add_argument(
        "--shelter-email",
        default="shelter2@petcare.com",
        help="Shelter account email that will own imported pets",
    )
    parser.add_argument(
        "--replace-existing",
        action="store_true",
        help="Delete all existing pets before import",
    )
    return parser.parse_args()


def main():
    backend_dir = Path(__file__).parent
    load_dotenv(backend_dir / ".env")

    mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.environ.get("DB_NAME", "pet_care_db")
    dog_api_key = os.environ.get("DOG_API_KEY", "").strip()
    dog_api_base_url = os.environ.get("DOG_API_BASE_URL", "https://api.thedogapi.com").rstrip("/")

    if not dog_api_key:
        raise RuntimeError("DOG_API_KEY is missing in backend/.env")

    args = parse_args()
    target_limit = max(1, min(args.limit, 100))
    page = max(0, args.start_page)

    mongo = MongoClient(mongo_url)
    db = mongo[db_name]

    shelter = db.users.find_one({"email": args.shelter_email, "role": "shelter"}, {"_id": 0})
    if not shelter:
        raise RuntimeError(f"Shelter '{args.shelter_email}' not found")

    if args.replace_existing:
        deleted = db.pets.delete_many({})
        print(f"Deleted existing pets: {deleted.deleted_count}")

    inserted = 0
    skipped = 0
    sampled: List[Dict[str, Any]] = []
    now_iso = datetime.now(timezone.utc).isoformat()

    while inserted < target_limit:
        breeds = dog_api_get("/v1/breeds", dog_api_key, dog_api_base_url, params={"limit": 50, "page": page})
        if not isinstance(breeds, list) or not breeds:
            break

        for breed in breeds:
            if inserted >= target_limit:
                break

            breed_name = (breed.get("name") or "").strip()
            if not breed_name:
                skipped += 1
                continue

            breed_id = breed.get("id")
            duplicate = db.pets.find_one(
                {
                    "shelter_id": shelter["id"],
                    "source_dataset": "dog_api",
                    "source_breed_id": breed_id,
                },
                {"_id": 0, "id": 1},
            )
            if duplicate:
                skipped += 1
                continue

            image_url = None
            image_id = breed.get("reference_image_id")
            if image_id:
                try:
                    image_payload = dog_api_get(f"/v1/images/{image_id}", dog_api_key, dog_api_base_url)
                    image_url = image_payload.get("url")
                except Exception:
                    image_url = None

            life_span = breed.get("life_span") or "10 - 12 years"
            temperament = breed.get("temperament") or "Friendly, adaptable"
            bred_for = breed.get("bred_for") or "Companionship"
            origin = breed.get("origin") or "Unknown"
            breed_group = breed.get("breed_group") or "Companion"
            weight_metric = ((breed.get("weight") or {}).get("metric") or "").strip()
            height_metric = ((breed.get("height") or {}).get("metric") or "").strip()
            age_guess = estimate_age_from_lifespan(life_span)
            gender = "Male" if (inserted % 2 == 0) else "Female"
            adoption_fee = [499, 799, 999][inserted % 3]
            energy = "High" if "Active" in temperament or "Energetic" in temperament else "Moderate"

            pet_doc = {
                "id": str(uuid.uuid4()),
                "shelter_id": shelter["id"],
                "name": f"{breed_name.split()[0]}-{inserted + 1}",
                "breed": breed_name,
                "age": age_guess,
                "gender": gender,
                "health_status": "Healthy",
                "adoption_status": "available",
                "description": (
                    f"{breed_name} from {origin}. Temperament: {temperament}. "
                    f"Bred for: {bred_for}. Life span: {life_span}. "
                    f"Weight: {weight_metric} kg, Height: {height_metric} cm. "
                    f"Energy level: {energy}."
                ),
                "image": image_url,
                "created_at": now_iso,
                "source_dataset": "dog_api",
                "source_breed_id": breed_id,
                "source_image_id": image_id,
                "adoption_fee_inr": adoption_fee,
                "temperament": temperament,
                "life_span": life_span,
                "breed_group": breed_group,
                "origin": origin,
                "bred_for": bred_for,
                "weight_metric": weight_metric,
                "height_metric": height_metric,
                "energy_level": energy,
            }
            db.pets.insert_one(pet_doc)
            inserted += 1
            sampled.append({"name": pet_doc["name"], "breed": pet_doc["breed"], "adoption_fee_inr": adoption_fee})

        page += 1

    print(
        f"Dog API import completed: inserted={inserted}, skipped={skipped}, "
        f"requested_limit={target_limit}, shelter={args.shelter_email}"
    )
    if sampled:
        print("Sample inserted entries:")
        for item in sampled[:10]:
            print(f"- {item['name']} ({item['breed']}) fee=Rs {item['adoption_fee_inr']}")

    mongo.close()


if __name__ == "__main__":
    main()
