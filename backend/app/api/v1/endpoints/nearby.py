from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["nearby"])

router.add_api_route("/nearby/shelters", legacy.get_nearby_shelters, methods=["GET"])
router.add_api_route("/nearby/vets", legacy.get_nearby_vets, methods=["GET"])
router.add_api_route("/nearby/locationiq", legacy.get_locationiq_nearby, methods=["GET"])
