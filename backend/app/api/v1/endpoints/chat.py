from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["chat"])

router.add_api_route("/chat/history/{room}", legacy.get_chat_history, methods=["GET"])
router.add_api_route("/chat/history/{room}", legacy.clear_chat_history, methods=["DELETE"])
router.add_api_route("/chat/messages", legacy.create_chat_message, methods=["POST"])
router.add_api_route("/chat/rooms/my", legacy.get_my_chat_rooms, methods=["GET"])
