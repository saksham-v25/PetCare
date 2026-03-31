from .admin import router as admin_router
from .adoptions import router as adoptions_router
from .ai import router as ai_router
from .appointments import router as appointments_router
from .auth import router as auth_router
from .chat import router as chat_router
from .dog_api import router as dog_api_router
from .medical_records import router as medical_records_router
from .nearby import router as nearby_router
from .notifications import router as notifications_router
from .payments import router as payments_router
from .pets import router as pets_router
from .pricing import router as pricing_router

__all__ = [
    "admin_router",
    "adoptions_router",
    "ai_router",
    "appointments_router",
    "auth_router",
    "chat_router",
    "dog_api_router",
    "medical_records_router",
    "nearby_router",
    "notifications_router",
    "payments_router",
    "pets_router",
    "pricing_router",
]
