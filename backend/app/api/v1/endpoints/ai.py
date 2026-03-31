from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["ai"])

router.add_api_route("/ai/smart-match", legacy.smart_match_recommendations, methods=["POST"])
router.add_api_route("/ai/recommend-pets", legacy.recommend_pets, methods=["POST"])
router.add_api_route("/ai/predict-disease", legacy.predict_disease, methods=["POST"])
router.add_api_route("/ai/triage", legacy.triage_pet_case, methods=["POST"])
router.add_api_route("/ai/safe-home", legacy.safe_home_video_analyzer, methods=["POST"])
