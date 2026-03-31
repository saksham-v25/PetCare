import argparse
import asyncio
import base64
import hashlib
import os
import random
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from PIL import Image


def slug_to_title(value: str) -> str:
    return value.replace("_", " ").replace("-", " ").strip().title()


def breed_from_folder(folder_name: str) -> str:
    # Stanford Dogs folder example: n02085620-Chihuahua
    if "-" in folder_name:
        return slug_to_title(folder_name.split("-", 1)[1])
    return slug_to_title(folder_name)


def build_data_uri(image_path: Path, max_size: int = 640, quality: int = 82) -> str:
    with Image.open(image_path) as img:
        img = img.convert("RGB")
        img.thumbnail((max_size, max_size))
        from io import BytesIO

        buffer = BytesIO()
        img.save(buffer, format="JPEG", quality=quality, optimize=True)
        encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
        return f"data:image/jpeg;base64,{encoded}"


def deterministic_profile(seed_value: str):
    seed = int(hashlib.sha256(seed_value.encode("utf-8")).hexdigest(), 16) % (10**8)
    rng = random.Random(seed)
    return {
        "age": rng.randint(1, 10),
        "gender": rng.choice(["Male", "Female"]),
        "health_status": rng.choice(["Healthy", "Vaccinated", "Needs Check-up"]),
    }


async def import_dogs(dataset_root: Path, limit: int, shelter_email: str):
    backend_dir = Path(__file__).parent
    load_dotenv(backend_dir / ".env")

    mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
    db_name = os.environ.get("DB_NAME", "pet_adoption_db")
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]

    shelter = await db.users.find_one({"email": shelter_email}, {"_id": 0})
    if not shelter:
        raise RuntimeError(
            f"Shelter '{shelter_email}' not found. Create/seed shelter user before import."
        )

    images_dir = dataset_root / "Images"
    if not images_dir.exists():
        raise RuntimeError(
            f"Could not find Images folder at: {images_dir}. "
            "Extract Stanford Dogs dataset and pass its root path."
        )

    # Collect all image files under breed folders.
    image_files = []
    for breed_folder in sorted(images_dir.iterdir()):
        if not breed_folder.is_dir():
            continue
        for img_path in breed_folder.glob("*.jpg"):
            image_files.append(img_path)
        for img_path in breed_folder.glob("*.jpeg"):
            image_files.append(img_path)
        for img_path in breed_folder.glob("*.png"):
            image_files.append(img_path)

    if not image_files:
        raise RuntimeError("No image files found in Stanford Dogs Images directory.")

    inserted = 0
    skipped = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    # Shuffle to diversify breeds quickly.
    random.Random(42).shuffle(image_files)

    for img_path in image_files:
        if inserted >= limit:
            break

        rel_path = str(img_path.relative_to(images_dir)).replace("\\", "/")
        existing = await db.pets.find_one(
            {"source_dataset": "stanford_dogs", "source_rel_path": rel_path}, {"_id": 0}
        )
        if existing:
            skipped += 1
            continue

        breed = breed_from_folder(img_path.parent.name)
        profile = deterministic_profile(rel_path)
        pet_name = f"{breed.split()[0]}-{inserted + 1}"

        try:
            image_data_uri = build_data_uri(img_path)
        except Exception:
            skipped += 1
            continue

        pet_doc = {
            "id": str(uuid.uuid4()),
            "shelter_id": shelter["id"],
            "name": pet_name,
            "breed": breed,
            "age": profile["age"],
            "gender": profile["gender"],
            "health_status": profile["health_status"],
            "adoption_status": "available",
            "description": f"{breed} from Stanford Dogs dataset. Friendly and looking for a loving home.",
            "image": image_data_uri,
            "created_at": now_iso,
            "source_dataset": "stanford_dogs",
            "source_rel_path": rel_path,
        }
        await db.pets.insert_one(pet_doc)
        inserted += 1

    client.close()
    print(f"Import completed: inserted={inserted}, skipped={skipped}, requested_limit={limit}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Import dogs from Stanford Dogs Kaggle dataset into MongoDB."
    )
    parser.add_argument(
        "--dataset-root",
        required=True,
        help="Path to extracted dataset root containing Images/ folder.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="How many dogs to import (default: 50).",
    )
    parser.add_argument(
        "--shelter-email",
        default="shelter2@petcare.com",
        help="Shelter account email that owns imported pets.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    asyncio.run(
        import_dogs(
            dataset_root=Path(args.dataset_root),
            limit=args.limit,
            shelter_email=args.shelter_email,
        )
    )
