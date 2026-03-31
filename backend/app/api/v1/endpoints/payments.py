from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["payments"])

router.add_api_route("/payments/create-order", legacy.create_payment_order, methods=["POST"])
router.add_api_route("/payments/verify", legacy.verify_payment, methods=["POST"])
router.add_api_route("/payments/my", legacy.get_my_payments, methods=["GET"])
