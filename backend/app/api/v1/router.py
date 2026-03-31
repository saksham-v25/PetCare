from fastapi import APIRouter
from app.api.v1.endpoints import admin_router
from app.api.v1.endpoints import adoptions_router
from app.api.v1.endpoints import ai_router
from app.api.v1.endpoints import appointments_router
from app.api.v1.endpoints import auth_router
from app.api.v1.endpoints import chat_router
from app.api.v1.endpoints import dog_api_router
from app.api.v1.endpoints import medical_records_router
from app.api.v1.endpoints import nearby_router
from app.api.v1.endpoints import notifications_router
from app.api.v1.endpoints import payments_router
from app.api.v1.endpoints import pets_router
from app.api.v1.endpoints import pricing_router

api_router = APIRouter(prefix="/api")

api_router.include_router(admin_router)
api_router.include_router(adoptions_router)
api_router.include_router(ai_router)
api_router.include_router(appointments_router)
api_router.include_router(auth_router)
api_router.include_router(chat_router)
api_router.include_router(dog_api_router)
api_router.include_router(medical_records_router)
api_router.include_router(nearby_router)
api_router.include_router(notifications_router)
api_router.include_router(payments_router)
api_router.include_router(pets_router)
api_router.include_router(pricing_router)
