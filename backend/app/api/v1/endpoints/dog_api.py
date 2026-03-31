from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["dog-api"])

router.add_api_route("/dog-api/breeds", legacy.get_dog_api_breeds, methods=["GET"])
router.add_api_route("/dog-api/breeds/{breed_id}", legacy.get_dog_api_breed_by_id, methods=["GET"])
router.add_api_route("/dog-api/images/{image_id}", legacy.get_dog_api_image, methods=["GET"])
router.add_api_route("/dog-api/import-breeds", legacy.import_dog_api_breeds_to_db, methods=["POST"])
