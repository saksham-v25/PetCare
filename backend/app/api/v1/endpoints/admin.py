from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["admin"])

router.add_api_route("/admin/pending-users", legacy.get_pending_users, methods=["GET"])
router.add_api_route("/admin/approve-user/{user_id}", legacy.approve_user, methods=["POST"])
router.add_api_route("/admin/delete-user/{user_id}", legacy.delete_user, methods=["DELETE"])
router.add_api_route("/admin/analytics", legacy.get_analytics, methods=["GET"])
router.add_api_route("/admin/migrate-pet-images-to-cloudinary", legacy.migrate_pet_images_to_cloudinary, methods=["POST"])
router.add_api_route("/admin/payments/summary", legacy.admin_payments_summary, methods=["GET"])
router.add_api_route("/admin/adoption-requests", legacy.get_all_adoption_requests_admin, methods=["GET"])
router.add_api_route("/admin/adoption-requests/{request_id}/cancel", legacy.cancel_adoption_request_by_admin, methods=["PUT"])
router.add_api_route("/admin/appointments", legacy.get_all_appointments_admin, methods=["GET"])
router.add_api_route("/admin/appointments/{appointment_id}/cancel", legacy.cancel_appointment_by_admin, methods=["PUT"])
