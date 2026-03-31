import argparse
import csv
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv
from pymongo import MongoClient


def parse_args():
    parser = argparse.ArgumentParser(
        description="Import pets from CSV where image links are reachable image URLs."
    )
    parser.add_argument("--csv-path", required=True, help="Absolute path to CSV file.")
    parser.add_argument(
        "--shelter-email",
        default="shelter2@petcare.com",
        help="Shelter email that will own imported pets.",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=int,
        default=12,
        help="HTTP timeout for image link checks.",
    )
    return parser.parse_args()


def is_working_image_url(url: str, timeout_seconds: int) -> bool:
    if not url:
        return False

    headers = {"User-Agent": "pet-care-csv-import/1.0"}

    try:
        response = requests.head(url, allow_redirects=True, timeout=timeout_seconds, headers=headers)
        content_type = (response.headers.get("content-type") or "").lower()
        if response.status_code < 400 and "image" in content_type:
            return True
    except Exception:
        pass

    try:
        response = requests.get(url, stream=True, allow_redirects=True, timeout=timeout_seconds, headers=headers)
        content_type = (response.headers.get("content-type") or "").lower()
        return response.status_code < 400 and "image" in content_type
    except Exception:
        return False


def normalize_age(age_raw: str, unit_raw: str) -> int:
    try:
        age_val = float(age_raw)
    except Exception:
        return 1

    unit = (unit_raw or "").strip().lower()
    if unit in ["month", "months"]:
        return max(0, int(round(age_val / 12)))
    return max(0, int(round(age_val)))


def main():
    args = parse_args()
    csv_path = Path(args.csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    root = Path(__file__).parent
    load_dotenv(root / ".env")

    mongo_url = os.environ.get("MONGO_URL")
    db_name = os.environ.get("DB_NAME")
    if not mongo_url or not db_name:
        raise RuntimeError("MONGO_URL and DB_NAME must be present in backend/.env")

    client = MongoClient(mongo_url)
    db = client[db_name]

    shelter = db.users.find_one({"email": args.shelter_email}, {"_id": 0, "id": 1, "role": 1})
    if not shelter or shelter.get("role") != "shelter":
        raise RuntimeError(f"Shelter not found for email: {args.shelter_email}")

    inserted = 0
    skipped_bad_link = 0
    skipped_duplicate = 0

    with csv_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            name = (row.get("name") or "").strip()
            breed = (row.get("breed") or "").strip()
            gender = (row.get("gender") or "Unknown").strip().title()
            description = (row.get("description") or "").strip()
            image = (row.get("images") or "").strip()
            age = normalize_age(row.get("age") or "1", row.get("ageUnit") or "years")

            if not name or not breed or not image:
                skipped_bad_link += 1
                continue

            if not is_working_image_url(image, args.timeout_seconds):
                skipped_bad_link += 1
                continue

            duplicate = db.pets.find_one(
                {"shelter_id": shelter["id"], "name": name, "breed": breed},
                {"_id": 1},
            )
            if duplicate:
                skipped_duplicate += 1
                continue

            pet_doc = {
                "id": str(uuid.uuid4()),
                "shelter_id": shelter["id"],
                "name": name,
                "breed": breed,
                "age": age,
                "gender": gender,
                "health_status": "Healthy",
                "adoption_status": "available",
                "description": description,
                "image": image,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "source_dataset": "pet_entry_csv",
                "source_rel_path": str(csv_path),
            }
            db.pets.insert_one(pet_doc)
            inserted += 1

    client.close()
    print(
        f"Import complete. inserted={inserted}, "
        f"skipped_bad_link={skipped_bad_link}, skipped_duplicate={skipped_duplicate}"
    )


if __name__ == "__main__":
    main()

