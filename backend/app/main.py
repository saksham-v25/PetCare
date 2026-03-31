import os

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from app import legacy
from app.api.v1.router import api_router
from app.db.indexes import ensure_indexes


app = FastAPI(title="PetCare API")

# Mount socket.io ASGI app when available.
if getattr(legacy, "sio_app", None) is not None:
    app.mount("/ws", legacy.sio_app)
elif getattr(legacy, "SocketManager", None) and getattr(legacy, "sio", None) is not None:
    # Fallback compatibility path when fastapi-socketio manager is in use.
    legacy.SocketManager(app=app, cors_allowed_origins="*")

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

async def startup_tasks():
    await ensure_indexes()
    await legacy.startup_tasks()


app.add_event_handler("startup", startup_tasks)
app.add_event_handler("shutdown", legacy.shutdown_db_client)
