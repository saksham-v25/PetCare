from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["auth"])

router.add_api_route("/auth/register", legacy.register, methods=["POST"])
router.add_api_route("/auth/login", legacy.login, methods=["POST"])
router.add_api_route("/auth/me", legacy.get_me, methods=["GET"])
