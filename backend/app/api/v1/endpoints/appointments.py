from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["appointments"])

router.add_api_route("/appointments", legacy.create_appointment, methods=["POST"])
router.add_api_route("/appointments/my-appointments", legacy.get_my_appointments, methods=["GET"])
router.add_api_route("/vet/appointments", legacy.get_vet_appointments, methods=["GET"])
router.add_api_route("/appointments/{appointment_id}/status", legacy.update_appointment_status, methods=["PUT"])
router.add_api_route("/appointments/{appointment_id}/cancel", legacy.cancel_appointment_by_adopter, methods=["PUT"])
router.add_api_route("/vet/appointments/{appointment_id}/cancel", legacy.cancel_appointment_by_vet, methods=["PUT"])
