from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["medical-records"])

router.add_api_route("/medical-records", legacy.create_medical_record, methods=["POST"])
router.add_api_route("/medical-records/pet/{pet_id}", legacy.get_pet_medical_records, methods=["GET"])
