from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["adoptions"])

router.add_api_route("/adoption/confirm-handover", legacy.confirm_handover, methods=["POST"])
router.add_api_route("/adoption-requests", legacy.create_adoption_request, methods=["POST"])
router.add_api_route("/adoption/mock-secure-adoption/{pet_id}", legacy.mock_secure_adoption_checkout, methods=["POST"])
router.add_api_route("/adoption-requests/my-requests", legacy.get_my_requests, methods=["GET"])
router.add_api_route("/shelter/adoption-requests", legacy.get_shelter_requests, methods=["GET"])
router.add_api_route("/adoption-requests/{request_id}/status", legacy.update_adoption_status, methods=["PUT"])
router.add_api_route("/adoption-requests/{request_id}/cancel", legacy.cancel_adoption_request_by_adopter, methods=["PUT"])
router.add_api_route("/shelter/adoption-requests/{request_id}/cancel", legacy.cancel_adoption_request_by_shelter, methods=["PUT"])
router.add_api_route("/adoption-checkins/my", legacy.get_my_checkins, methods=["GET"])
router.add_api_route("/adoption-checkins/{checkin_id}/complete", legacy.complete_checkin, methods=["PUT"])
