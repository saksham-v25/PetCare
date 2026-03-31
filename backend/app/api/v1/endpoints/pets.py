from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["pets"])

router.add_api_route("/pets", legacy.create_pet, methods=["POST"])
router.add_api_route("/pets", legacy.get_pets, methods=["GET"])
router.add_api_route("/pets/{pet_id}", legacy.get_pet, methods=["GET"])
router.add_api_route("/pets/{pet_id}/passport", legacy.get_pet_passport, methods=["GET"])
router.add_api_route("/pets/{pet_id}/passport/scan-delivery", legacy.confirm_delivery_by_qr_scan, methods=["POST"])
router.add_api_route("/pets/{pet_id}", legacy.update_pet, methods=["PUT"])
router.add_api_route("/pets/{pet_id}/status", legacy.update_pet_status, methods=["PUT"])
router.add_api_route("/shelter/pets", legacy.get_shelter_pets, methods=["GET"])
router.add_api_route("/vets", legacy.get_vets, methods=["GET"])
