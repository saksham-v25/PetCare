from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import jwt
from passlib.context import CryptContext
import asyncio
import json
import hmac
import hashlib
from urllib.parse import quote_plus
import base64
from io import BytesIO
import httpx
from PIL import Image
from fastapi import UploadFile, File, Form
from app.db import db, mongo_client
from app.services.ai import get_groq_client

try:
    from fastapi_socketio import SocketManager
except ImportError:
    SocketManager = None

try:
    import socketio
except ImportError:
    socketio = None

try:
    import cloudinary
    import cloudinary.uploader
except ImportError:
    cloudinary = None

try:
    import qrcode
except ImportError:
    qrcode = None

try:
    import razorpay
except ImportError:
    razorpay = None

try:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.interval import IntervalTrigger
except ImportError:
    AsyncIOScheduler = None
    IntervalTrigger = None

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

client = mongo_client

# Security
# Use pbkdf2_sha256 to avoid bcrypt/passlib runtime incompatibilities on some setups.
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
security = HTTPBearer()
JWT_SECRET = os.environ['JWT_SECRET']
JWT_ALGORITHM = os.environ['JWT_ALGORITHM']
AUTO_APPROVE_ROLES_ON_LOGIN = {
    role.strip()
    for role in os.environ.get("AUTO_APPROVE_ROLES_ON_LOGIN", "admin,shelter,vet").split(",")
    if role.strip()
}
LOCATIONIQ_API_KEY = os.environ.get("LOCATIONIQ_API_KEY", "").strip()
LOCATIONIQ_BASE_URL = os.environ.get("LOCATIONIQ_BASE_URL", "https://us1.locationiq.com")
RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "").strip()
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "").strip()
PAYMENT_SPLIT_TO_SHELTER = float(os.environ.get("PAYMENT_SPLIT_TO_SHELTER", "0.8"))
DOG_API_KEY = os.environ.get("DOG_API_KEY", "").strip()
DOG_API_BASE_URL = os.environ.get("DOG_API_BASE_URL", "https://api.thedogapi.com").rstrip("/")

# Groq client
groq_client = get_groq_client()

# Cloudinary config
if cloudinary:
    cloudinary.config(
      cloud_name = os.environ.get("CLOUDINARY_CLOUD_NAME", "your_cloud_name"),
      api_key = os.environ.get("CLOUDINARY_API_KEY", "your_api_key"),
      api_secret = os.environ.get("CLOUDINARY_API_SECRET", "your_api_secret"),
      secure = True
    )

# Create the main app
app = FastAPI()
if socketio:
    # Use python-socketio directly so mount path is explicit and stable.
    sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*")
    sio_app = socketio.ASGIApp(sio, socketio_path="socket.io")
    app.mount("/ws", sio_app)
elif SocketManager:
    sio = SocketManager(app=app, cors_allowed_origins="*")
else:
    sio = None
api_router = APIRouter(prefix="/api")
scheduler = AsyncIOScheduler(timezone="UTC") if AsyncIOScheduler else None
razorpay_client = None
if razorpay and RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET:
    razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

PAYMENT_CATALOG: Dict[str, Dict[str, Any]] = {
    "adoption_standard_499": {
        "role": "adopter",
        "amount_inr": 499,
        "title": "Standard Adoption Fee",
        "description": "AI matching, digital passport, first free vet consultation",
        "is_subscription": False,
    },
    "adoption_plus_799": {
        "role": "adopter",
        "amount_inr": 799,
        "title": "Adoption Plus",
        "description": "Priority support and onboarding guidance",
        "is_subscription": False,
    },
    "adoption_premium_999": {
        "role": "adopter",
        "amount_inr": 999,
        "title": "Adoption Premium",
        "description": "Extended care handholding and premium support",
        "is_subscription": False,
    },
    "shelter_pro_monthly_1499": {
        "role": "shelter",
        "amount_inr": 1499,
        "title": "Shelter Pro Monthly",
        "description": "Unlimited listings, AI Home-Safe Analyzer, QR handover",
        "is_subscription": True,
        "duration_days": 30,
    },
    "vet_lead_fee_99": {
        "role": "vet",
        "amount_inr": 99,
        "title": "Vet Lead Generation",
        "description": "Map visibility to nearby pet owners",
        "is_subscription": True,
        "duration_days": 30,
    },
}

# Models
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: str  # admin, shelter, vet, adopter
    location: Optional[str] = None
    specialization: Optional[str] = None  # for vets
    shelter_name: Optional[str] = None  # for shelters

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    name: str
    email: EmailStr
    role: str
    approved: bool = False
    location: Optional[str] = None
    specialization: Optional[str] = None
    shelter_name: Optional[str] = None
    created_at: str

class Pet(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    shelter_id: str
    name: str
    breed: str
    age: int
    gender: str
    health_status: str
    adoption_status: str  # available, pending, adopted
    description: Optional[str] = None
    image: Optional[str] = None  # base64 encoded
    created_at: str

class PetCreate(BaseModel):
    name: str
    breed: str
    age: int
    gender: str
    health_status: str
    description: Optional[str] = None
    image: Optional[str] = None

class AdoptionRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    pet_id: str
    status: str  # pending, approved, rejected
    message: Optional[str] = None
    created_at: str

class AdoptionRequestCreate(BaseModel):
    pet_id: str
    message: Optional[str] = None

class Appointment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    vet_id: str
    user_id: str
    pet_name: str
    date: str
    time: str
    status: str  # pending, confirmed, completed, cancelled
    reason: Optional[str] = None
    created_at: str

class AppointmentCreate(BaseModel):
    vet_id: str
    pet_name: str
    date: str
    time: str
    reason: Optional[str] = None

class MedicalRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    pet_id: str
    vet_id: str
    diagnosis: str
    prescription: Optional[str] = None
    vaccination_date: Optional[str] = None
    notes: Optional[str] = None
    created_at: str

class MedicalRecordCreate(BaseModel):
    pet_id: str
    diagnosis: str
    prescription: Optional[str] = None
    vaccination_date: Optional[str] = None
    notes: Optional[str] = None

class AIRecommendationRequest(BaseModel):
    preferred_breed: Optional[str] = None
    preferred_age: Optional[str] = None
    living_type: Optional[str] = None
    location: Optional[str] = None

class SmartMatchRequest(BaseModel):
    preferred_breed: Optional[str] = None
    preferred_age: Optional[str] = None
    home_type: Optional[str] = None  # apartment/house/farm
    has_kids: Optional[bool] = None
    has_other_pets: Optional[bool] = None
    away_hours_per_day: Optional[int] = None
    activity_level: Optional[str] = None  # low/medium/high
    experience_level: Optional[str] = None  # first-time/intermediate/experienced
    location: Optional[str] = None
    notes: Optional[str] = None

class DiseasePredictionRequest(BaseModel):
    symptoms: str
    pet_age: int
    breed: str

class AITriageRequest(BaseModel):
    symptoms: str
    pet_age: int
    breed: str
    duration_hours: Optional[int] = None
    appetite_change: Optional[str] = None
    energy_level: Optional[str] = None
    additional_notes: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None

class SafeHomeAnalysisRequest(BaseModel):
    pet_type: str
    pet_age: Optional[int] = None
    home_description: str
    hazards_observed: Optional[str] = None
    rooms: Optional[List[str]] = None
    video_notes: Optional[str] = None

class CheckInCompleteRequest(BaseModel):
    notes: Optional[str] = None
    photo_base64: Optional[str] = None
    photo_filename: Optional[str] = None

class DeliveryScanRequest(BaseModel):
    qr_payload: str

class HandoverConfirmRequest(BaseModel):
    adoption_id: str
    qr_payload: Optional[str] = None

class ChatMessageCreate(BaseModel):
    room: str
    text: str
    sender_name: Optional[str] = None

class PaymentCreateOrderRequest(BaseModel):
    plan_code: str
    entity_id: Optional[str] = None

class PaymentVerifyRequest(BaseModel):
    order_id: str
    razorpay_payment_id: str
    razorpay_signature: Optional[str] = None

class DogApiImportRequest(BaseModel):
    shelter_email: Optional[EmailStr] = None
    limit: int = 30
    start_page: int = 0

# Helper functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_token(user_id: str, email: str, role: str) -> str:
    payload = {
        "user_id": user_id,
        "email": email,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(days=7)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def _is_subscription_active(iso_value: Optional[str]) -> bool:
    if not iso_value:
        return False
    expires_at = _iso_to_datetime(iso_value)
    if not expires_at:
        return False
    return expires_at >= datetime.now(timezone.utc)

def _plan_for_code(plan_code: str, role: str) -> Dict[str, Any]:
    plan = PAYMENT_CATALOG.get(plan_code)
    if not plan:
        raise HTTPException(status_code=400, detail="Unknown plan_code")
    if plan.get("role") != role:
        raise HTTPException(status_code=403, detail="Plan not allowed for this role")
    return plan

def _verify_razorpay_signature(order_id: str, payment_id: str, signature: Optional[str]) -> bool:
    if not signature:
        return False
    if razorpay_client:
        try:
            razorpay_client.utility.verify_payment_signature(
                {
                    "razorpay_order_id": order_id,
                    "razorpay_payment_id": payment_id,
                    "razorpay_signature": signature,
                }
            )
            return True
        except Exception:
            return False
    if not RAZORPAY_KEY_SECRET:
        # Local/demo mode fallback for hackathon runs without Razorpay credentials.
        return True
    payload = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(RAZORPAY_KEY_SECRET.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def _month_window_utc(now: Optional[datetime] = None) -> Dict[str, datetime]:
    current = now or datetime.now(timezone.utc)
    month_start = datetime(current.year, current.month, 1, tzinfo=timezone.utc)
    if current.month == 12:
        next_month_start = datetime(current.year + 1, 1, 1, tzinfo=timezone.utc)
    else:
        next_month_start = datetime(current.year, current.month + 1, 1, tzinfo=timezone.utc)
    return {"start": month_start, "end": next_month_start}

async def backfill_legacy_user_approval():
    """
    Backfill approval flags for legacy user records that predate the `approved` field.
    This prevents login crashes and restores expected access for seeded accounts.
    """
    # Default policy for records missing `approved`.
    # Adopters/admins are auto-approved; shelters/vets remain pending by default.
    await db.users.update_many(
        {"approved": {"$exists": False}, "role": {"$in": ["adopter", "admin"]}},
        {"$set": {"approved": True}},
    )
    await db.users.update_many(
        {"approved": {"$exists": False}, "role": {"$in": ["shelter", "vet"]}},
        {"$set": {"approved": False}},
    )

    # Ensure known seeded support accounts stay usable.
    await db.users.update_many(
        {"email": {"$in": ["admin2@petcare.com", "shelter2@petcare.com", "vet2@petcare.com"]}},
        {"$set": {"approved": True}},
    )

async def ensure_demo_login_aliases():
    """
    Ensure common legacy demo credentials continue to work.
    """
    demo_users = [
        {
            "email": "admin@petcare.com",
            "name": "Demo Admin",
            "password": "admin123",
            "role": "admin",
            "approved": True,
            "location": None,
            "specialization": None,
            "shelter_name": None,
        },
        {
            "email": "shelter@example.com",
            "name": "Demo Shelter",
            "password": "shelter123",
            "role": "shelter",
            "approved": True,
            "location": "New York",
            "specialization": None,
            "shelter_name": "Happy Paws Shelter",
        },
    ]

    for demo_user in demo_users:
        await db.users.update_one(
            {"email": demo_user["email"]},
            {
                "$set": {
                    "name": demo_user["name"],
                    "password": hash_password(demo_user["password"]),
                    "role": demo_user["role"],
                    "approved": demo_user["approved"],
                    "location": demo_user["location"],
                    "specialization": demo_user["specialization"],
                    "shelter_name": demo_user["shelter_name"],
                },
                "$setOnInsert": {
                    "id": str(uuid.uuid4()),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
            },
            upsert=True,
        )

async def ensure_core_test_accounts_passwords():
    """
    Normalize passwords for common seeded/demo users so login works consistently
    even if old bcrypt hashes exist from previous runs.
    """
    account_passwords = {
        "admin2@petcare.com": "admin123",
        "shelter2@petcare.com": "shelter123",
        "vet2@petcare.com": "vet123",
        "user@test.com": "test123",
        "admin@petcare.com": "admin123",
        "shelter@example.com": "shelter123",
    }
    for email, plain_password in account_passwords.items():
        await db.users.update_one(
            {"email": email},
            {
                "$set": {
                    "password": hash_password(plain_password),
                    "approved": True,
                }
            },
        )

async def ensure_billing_defaults():
    await db.users.update_many(
        {"role": "shelter", "billing_plan": {"$exists": False}},
        {"$set": {"billing_plan": "basic"}},
    )

def _iso_to_datetime(iso_value: Optional[str]) -> Optional[datetime]:
    if not iso_value:
        return None
    try:
        return datetime.fromisoformat(iso_value.replace("Z", "+00:00"))
    except Exception:
        return None

def _build_qr_base64(payload: str) -> str:
    if not qrcode:
        return ""
    qr_img = qrcode.make(payload)
    buffer = BytesIO()
    qr_img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")

def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default

def _extract_handover_fields(payload: str) -> Dict[str, str]:
    parts = payload.split("|")
    values: Dict[str, str] = {}
    for part in parts[1:]:
        if "=" not in part:
            continue
        key, val = part.split("=", 1)
        values[key.strip()] = val.strip()
    return values

def _extract_handover_payload_fields(payload: Optional[str]) -> Dict[str, str]:
    if not payload:
        return {}
    normalized = payload.strip()
    if not normalized:
        return {}

    # New QR format (JSON)
    try:
        raw = json.loads(normalized)
        if isinstance(raw, dict):
            return {
                "type": str(raw.get("type", "")).strip(),
                "request_id": str(raw.get("id", "")).strip(),
                "token": str(raw.get("token", "")).strip(),
                "pet_id": str(raw.get("pet_id", "")).strip(),
            }
    except Exception:
        pass

    # Legacy QR format (pipe-delimited)
    extracted = _extract_handover_fields(normalized)
    if extracted:
        return {
            "type": "PETCARE-HANDOVER",
            "request_id": extracted.get("request_id", "").strip(),
            "token": extracted.get("token", "").strip(),
            "pet_id": extracted.get("pet_id", "").strip(),
        }
    return {}

async def _complete_handover(adoption: Dict[str, Any], confirmer_user_id: str) -> Dict[str, Any]:
    delivered_at = datetime.now(timezone.utc).isoformat()
    adoption_id = adoption.get("id")
    pet_id = adoption.get("pet_id")
    adopter_user_id = adoption.get("user_id")

    await db.adoption_requests.update_one(
        {"id": adoption_id},
        {
            "$set": {
                "status": "delivered",
                "delivered_at": delivered_at,
                "delivery_confirmed_by": confirmer_user_id,
            }
        },
    )
    await db.pets.update_one(
        {"id": pet_id},
        {
            "$set": {
                "owner_id": adopter_user_id,
                "adoption_status": "adopted",
                "status": "adopted",
                "delivered_at": delivered_at,
            }
        },
    )
    return {"message": "Handover successful! Digital Passport transferred.", "delivered_at": delivered_at}

def _pet_temperament_profile(pet: Dict[str, Any]) -> Dict[str, str]:
    breed = (pet.get("breed") or "").lower()
    description = (pet.get("description") or "").lower()
    temperament = (pet.get("temperament") or "").lower()
    mix_text = " ".join([breed, description, temperament])

    energy = "medium"
    if any(token in mix_text for token in ["husky", "collie", "shepherd", "malinois", "high energy", "athletic"]):
        energy = "high"
    elif any(token in mix_text for token in ["senior", "calm", "gentle", "lap dog", "low energy"]):
        energy = "low"

    kid_friendly = "unknown"
    if any(token in mix_text for token in ["family", "kid", "gentle", "friendly"]):
        kid_friendly = "yes"
    elif any(token in mix_text for token in ["reactive", "nervous", "guard"]):
        kid_friendly = "no"

    apartment_fit = "medium"
    if any(token in mix_text for token in ["apartment", "small space", "quiet"]):
        apartment_fit = "high"
    elif any(token in mix_text for token in ["large yard", "working dog", "very active"]):
        apartment_fit = "low"

    independence = "medium"
    if any(token in mix_text for token in ["independent", "alone", "low separation anxiety"]):
        independence = "high"
    elif any(token in mix_text for token in ["velcro", "separation anxiety", "needs company"]):
        independence = "low"

    return {
        "energy": energy,
        "kid_friendly": kid_friendly,
        "apartment_fit": apartment_fit,
        "independence": independence,
    }

def _smart_match_score(pet: Dict[str, Any], request: SmartMatchRequest) -> Dict[str, Any]:
    profile = _pet_temperament_profile(pet)
    reasons: List[str] = []
    score = 50

    if request.preferred_breed:
        if request.preferred_breed.lower() in (pet.get("breed") or "").lower():
            score += 18
            reasons.append("Matches preferred breed")
        else:
            score -= 5

    if request.preferred_age:
        target_age = _safe_int(request.preferred_age, default=-1)
        if target_age >= 0:
            pet_age = _safe_int(pet.get("age"), default=0)
            age_gap = abs(pet_age - target_age)
            score += max(0, 10 - age_gap * 2)

    if request.home_type and request.home_type.lower() == "apartment":
        if profile["apartment_fit"] == "high":
            score += 12
            reasons.append("Good apartment fit")
        elif profile["apartment_fit"] == "low":
            score -= 10

    if request.has_kids is True:
        if profile["kid_friendly"] == "yes":
            score += 10
            reasons.append("Likely family-friendly temperament")
        elif profile["kid_friendly"] == "no":
            score -= 12

    if request.away_hours_per_day is not None:
        if request.away_hours_per_day >= 8 and profile["independence"] == "high":
            score += 8
            reasons.append("Can tolerate alone time better")
        elif request.away_hours_per_day >= 8 and profile["independence"] == "low":
            score -= 10

    if request.activity_level:
        pref = request.activity_level.lower()
        if pref == profile["energy"]:
            score += 12
            reasons.append("Energy level matches your lifestyle")
        elif (pref, profile["energy"]) in [("low", "high"), ("high", "low")]:
            score -= 8

    if request.experience_level:
        exp = request.experience_level.lower()
        if exp == "first-time" and profile["energy"] == "high":
            score -= 8
        if exp == "experienced" and profile["energy"] == "high":
            score += 6

    return {
        "pet": pet,
        "score": max(0, min(100, score)),
        "reasons": reasons or ["Balanced fit based on your profile"],
        "temperament_profile": profile,
    }

def _triage_level_from_symptoms(symptoms_text: str, duration_hours: Optional[int]) -> str:
    text = symptoms_text.lower()
    emergency_flags = [
        "seizure", "unconscious", "not breathing", "breathing trouble", "blood", "poison", "collapsed",
        "hit by car", "trauma", "cannot stand", "bloat", "vomiting blood"
    ]
    urgent_flags = [
        "vomit", "diarrhea", "fever", "pain", "limping", "no appetite", "not eating", "lethargic", "cough"
    ]
    if any(flag in text for flag in emergency_flags):
        return "Level 3 (Emergency)"
    if any(flag in text for flag in urgent_flags):
        if duration_hours is not None and duration_hours >= 12:
            return "Level 2 (Vet Visit Recommended)"
        return "Level 2 (Vet Visit Recommended)"
    return "Level 1 (Home Care)"

def _decode_base64_image(image_base64: str) -> Optional[Image.Image]:
    try:
        payload = image_base64.split(",", 1)[-1]
        image_bytes = base64.b64decode(payload)
        return Image.open(BytesIO(image_bytes)).convert("RGB")
    except Exception:
        return None

async def _summarize_image_basic(image: Image.Image) -> Dict[str, Any]:
    resized = image.resize((64, 64))
    pixels = list(resized.getdata())
    count = max(len(pixels), 1)
    avg_brightness = sum((r + g + b) / 3 for r, g, b in pixels) / count
    return {
        "width": image.width,
        "height": image.height,
        "avg_brightness": round(avg_brightness, 2),
    }

CITY_COORDS = {
    "new york": (40.7128, -74.0060),
    "san francisco": (37.7749, -122.4194),
    "los angeles": (34.0522, -118.2437),
    "chicago": (41.8781, -87.6298),
    "houston": (29.7604, -95.3698),
    "seattle": (47.6062, -122.3321),
    "boston": (42.3601, -71.0589),
    "miami": (25.7617, -80.1918),
    "austin": (30.2672, -97.7431),
}

def _coords_from_location_text(location: Optional[str]):
    if not location:
        return None
    normalized = location.strip().lower()
    for key, coords in CITY_COORDS.items():
        if key in normalized:
            return {"lat": coords[0], "lng": coords[1]}
    return None

def _is_vet_lead_active(vet_doc: Dict[str, Any]) -> bool:
    return _is_subscription_active(vet_doc.get("lead_plan_active_until"))

async def _dog_api_get(path: str, params: Optional[Dict[str, Any]] = None) -> Any:
    if not DOG_API_KEY:
        raise HTTPException(status_code=503, detail="DOG_API_KEY is not configured on backend")
    headers = {"x-api-key": DOG_API_KEY}
    url = f"{DOG_API_BASE_URL}{path}"
    try:
        async with httpx.AsyncClient(timeout=20.0) as client_http:
            response = await client_http.get(url, headers=headers, params=params or {})
        if response.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"Dog API request failed ({response.status_code})")
        return response.json()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Dog API integration error: {exc}")

def _estimate_age_from_lifespan(lifespan_text: Optional[str]) -> int:
    if not lifespan_text:
        return 3
    numbers = [int(token) for token in "".join(ch if ch.isdigit() else " " for ch in lifespan_text).split() if token.isdigit()]
    if not numbers:
        return 3
    low = min(numbers)
    high = max(numbers)
    avg = max(1, int(round((low + high) / 2)))
    return min(avg, 12)

def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    from math import radians, sin, cos, atan2, sqrt

    r = 6371.0
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return r * c

async def _nearest_vet_for_coords(lat: float, lng: float) -> Optional[Dict[str, Any]]:
    vets = await db.users.find({"role": "vet", "approved": True}, {"_id": 0, "password": 0}).to_list(300)
    nearest = None
    for vet in vets:
        coords = _coords_from_location_text(vet.get("location"))
        if not coords:
            continue
        distance = _haversine_km(lat, lng, coords["lat"], coords["lng"])
        candidate = {
            **vet,
            "coordinates": coords,
            "distance_km": round(distance, 2),
        }
        if nearest is None or candidate["distance_km"] < nearest["distance_km"]:
            nearest = candidate
    return nearest

async def schedule_post_adoption_checkins():
    """
    Creates pending check-in entries for approved adoptions.
    Safe to run repeatedly; deduplicates by request_id + day_offset.
    """
    approved_requests = await db.adoption_requests.find(
        {"status": "approved"},
        {"_id": 0}
    ).to_list(1000)
    if not approved_requests:
        return

    now = datetime.now(timezone.utc)
    day_offsets = [7, 30, 180]

    for req in approved_requests:
        adopted_at = _iso_to_datetime(req.get("approved_at")) or _iso_to_datetime(req.get("created_at")) or now
        pet = await db.pets.find_one({"id": req.get("pet_id")}, {"_id": 0})
        if not pet:
            continue

        for day_offset in day_offsets:
            due_at = adopted_at + timedelta(days=day_offset)
            if due_at > now:
                continue

            dedupe_key = f"{req.get('id')}:{day_offset}"
            exists = await db.post_adoption_checkins.find_one({"checkin_key": dedupe_key}, {"_id": 0})
            if exists:
                continue

            checkin_doc = {
                "id": str(uuid.uuid4()),
                "checkin_key": dedupe_key,
                "request_id": req.get("id"),
                "pet_id": req.get("pet_id"),
                "user_id": req.get("user_id"),
                "shelter_id": pet.get("shelter_id"),
                "day_offset": day_offset,
                "due_at": due_at.isoformat(),
                "status": "pending",
                "notes": None,
                "created_at": now.isoformat(),
            }
            await db.post_adoption_checkins.insert_one(checkin_doc)

async def run_checkin_scheduler_tick():
    try:
        await schedule_post_adoption_checkins()
        logger.info("Post-adoption check-in scheduler tick complete")
    except Exception as exc:
        logger.error("Post-adoption check-in scheduler failed: %s", exc)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Auth Routes
@api_router.post("/auth/register")
async def register(user: UserRegister):
    normalized_email = user.email.strip().lower()
    existing = await db.users.find_one({"email": normalized_email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_dict = {
        "id": str(uuid.uuid4()),
        "name": user.name,
        "email": normalized_email,
        "password": hash_password(user.password),
        "role": user.role,
        "approved": user.role in ["adopter", "admin"],  # Auto-approve adopters and admins
        "location": user.location,
        "specialization": user.specialization,
        "shelter_name": user.shelter_name,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_dict.copy())
    
    token = create_token(user_dict["id"], user_dict["email"], user_dict["role"])
    return {"token": token, "user": {k: v for k, v in user_dict.items() if k != "password"}}

@api_router.post("/auth/login")
async def login(credentials: UserLogin):
    normalized_email = credentials.email.strip().lower()
    user = await db.users.find_one({"email": normalized_email}, {"_id": 0})
    if not user:
        logger.warning("Login failed: user not found for email=%s", normalized_email)
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.get("password"):
        logger.warning("Login failed: missing password hash for email=%s", normalized_email)
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(credentials.password, user["password"]):
        logger.warning("Login failed: invalid password for email=%s", normalized_email)
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    user_approved = user.get("approved", user.get("role") in ["adopter", "admin"])
    if (not user_approved) and user.get("role") in AUTO_APPROVE_ROLES_ON_LOGIN:
        await db.users.update_one({"id": user["id"]}, {"$set": {"approved": True}})
        user["approved"] = True
        user_approved = True

    if not user_approved:
        raise HTTPException(status_code=403, detail="Account pending approval")
    
    token = create_token(user["id"], user["email"], user["role"])
    return {"token": token, "user": {k: v for k, v in user.items() if k != "password"}}

@api_router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# Admin Routes
@api_router.get("/admin/pending-users")
async def get_pending_users(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    users = await db.users.find({"approved": False, "role": {"$in": ["shelter", "vet"]}}, {"_id": 0, "password": 0}).to_list(100)
    return users

@api_router.post("/admin/approve-user/{user_id}")
async def approve_user(user_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.users.update_one({"id": user_id}, {"$set": {"approved": True}})
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User approved"}

@api_router.delete("/admin/delete-user/{user_id}")
async def delete_user(user_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.users.delete_one({"id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted"}

@api_router.get("/admin/analytics")
async def get_analytics(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    total_users = await db.users.count_documents({})
    total_pets = await db.pets.count_documents({})
    total_adoptions = await db.adoption_requests.count_documents({"status": {"$in": ["approved", "payment_received", "delivered"]}})
    total_appointments = await db.appointments.count_documents({})
    pending_approvals = await db.users.count_documents({"approved": False})
    month_window = _month_window_utc()
    payments_this_month = await db.payments.count_documents(
        {
            "status": "captured",
            "captured_at": {
                "$gte": month_window["start"].isoformat(),
                "$lt": month_window["end"].isoformat(),
            },
        }
    )
    revenue_pipeline = await db.payments.aggregate(
        [
            {
                "$match": {
                    "status": "captured",
                    "captured_at": {
                        "$gte": month_window["start"].isoformat(),
                        "$lt": month_window["end"].isoformat(),
                    },
                }
            },
            {"$group": {"_id": None, "total_paise": {"$sum": "$amount_paise"}}},
        ]
    ).to_list(1)
    monthly_revenue_inr = round(((revenue_pipeline[0]["total_paise"] if revenue_pipeline else 0) / 100), 2)
    
    return {
        "total_users": total_users,
        "total_pets": total_pets,
        "total_adoptions": total_adoptions,
        "total_appointments": total_appointments,
        "pending_approvals": pending_approvals,
        "payments_this_month": payments_this_month,
        "monthly_revenue_inr": monthly_revenue_inr,
    }

@api_router.post("/admin/migrate-pet-images-to-cloudinary")
async def migrate_pet_images_to_cloudinary(limit: int = 50, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    if not cloudinary:
        raise HTTPException(status_code=503, detail="Cloudinary service unavailable")

    pets = await db.pets.find(
        {"image": {"$type": "string", "$regex": r"^https?://"}},
        {"_id": 0}
    ).to_list(limit)

    migrated = 0
    failed = 0
    skipped = 0

    for pet in pets:
        image_url = pet.get("image", "")
        if "res.cloudinary.com" in image_url:
            skipped += 1
            continue
        try:
            upload_result = cloudinary.uploader.upload(image_url)
            secure_url = upload_result.get("secure_url")
            if not secure_url:
                failed += 1
                continue
            await db.pets.update_one({"id": pet["id"]}, {"$set": {"image": secure_url}})
            migrated += 1
        except Exception:
            failed += 1

    return {
        "message": "Cloudinary migration finished",
        "processed": len(pets),
        "migrated": migrated,
        "failed": failed,
        "skipped": skipped,
    }

@api_router.get("/pricing/catalog")
async def get_pricing_catalog():
    plans = []
    for code, plan in PAYMENT_CATALOG.items():
        plans.append(
            {
                "plan_code": code,
                "role": plan["role"],
                "amount_inr": plan["amount_inr"],
                "title": plan["title"],
                "description": plan["description"],
                "is_subscription": bool(plan.get("is_subscription")),
            }
        )
    return {"plans": plans}

@api_router.post("/payments/create-order")
async def create_payment_order(payload: PaymentCreateOrderRequest, current_user: dict = Depends(get_current_user)):
    plan = _plan_for_code(payload.plan_code, current_user["role"])
    amount_paise = int(plan["amount_inr"] * 100)
    now_iso = datetime.now(timezone.utc).isoformat()

    if current_user["role"] == "adopter":
        if not payload.entity_id:
            raise HTTPException(status_code=400, detail="entity_id (adoption request id) is required")
        adoption_req = await db.adoption_requests.find_one(
            {"id": payload.entity_id, "user_id": current_user["user_id"]},
            {"_id": 0},
        )
        if not adoption_req:
            raise HTTPException(status_code=404, detail="Adoption request not found")
        if adoption_req.get("status") not in ["approved", "payment_received", "delivered"]:
            raise HTTPException(status_code=400, detail="Adoption must be approved before payment")

    if current_user["role"] == "vet" and payload.entity_id:
        appt = await db.appointments.find_one(
            {"id": payload.entity_id, "vet_id": current_user["user_id"]},
            {"_id": 0, "id": 1},
        )
        if not appt:
            raise HTTPException(status_code=404, detail="Appointment not found for this vet")

    internal_id = str(uuid.uuid4())
    receipt = f"petcare_{current_user['role']}_{internal_id[:8]}"
    provider_order_id = f"order_mock_{internal_id[:10]}"
    mock_mode = True
    if razorpay_client:
        try:
            order = razorpay_client.order.create(
                {
                    "amount": amount_paise,
                    "currency": "INR",
                    "receipt": receipt,
                    "notes": {
                        "user_id": current_user["user_id"],
                        "role": current_user["role"],
                        "plan_code": payload.plan_code,
                        "entity_id": payload.entity_id or "",
                    },
                }
            )
            provider_order_id = order.get("id", provider_order_id)
            mock_mode = False
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Razorpay order creation failed: {exc}")

    record = {
        "id": internal_id,
        "order_id": provider_order_id,
        "user_id": current_user["user_id"],
        "role": current_user["role"],
        "plan_code": payload.plan_code,
        "entity_id": payload.entity_id,
        "amount_paise": amount_paise,
        "currency": "INR",
        "status": "created",
        "created_at": now_iso,
        "receipt": receipt,
        "provider": "razorpay",
        "mock_mode": mock_mode,
    }
    await db.payments.insert_one(record.copy())
    return {
        "order_id": provider_order_id,
        "amount": amount_paise,
        "currency": "INR",
        "key_id": RAZORPAY_KEY_ID or "rzp_test_mock",
        "plan_code": payload.plan_code,
        "mock_mode": mock_mode,
    }

@api_router.post("/payments/verify")
async def verify_payment(payload: PaymentVerifyRequest, current_user: dict = Depends(get_current_user)):
    payment = await db.payments.find_one(
        {"order_id": payload.order_id, "user_id": current_user["user_id"]},
        {"_id": 0},
    )
    if not payment:
        raise HTTPException(status_code=404, detail="Order not found")
    if payment.get("status") == "captured":
        return {"message": "Payment already verified", "status": "captured"}

    valid_signature = _verify_razorpay_signature(
        payload.order_id,
        payload.razorpay_payment_id,
        payload.razorpay_signature,
    )
    if not valid_signature:
        raise HTTPException(status_code=400, detail="Invalid payment signature")

    captured_at = datetime.now(timezone.utc).isoformat()
    await db.payments.update_one(
        {"id": payment["id"]},
        {
            "$set": {
                "status": "captured",
                "captured_at": captured_at,
                "payment_id": payload.razorpay_payment_id,
                "signature": payload.razorpay_signature,
            }
        },
    )

    plan = _plan_for_code(payment["plan_code"], current_user["role"])
    if current_user["role"] == "adopter":
        req_id = payment.get("entity_id")
        if req_id:
            await db.adoption_requests.update_one(
                {"id": req_id, "user_id": current_user["user_id"]},
                {
                    "$set": {
                        "status": "payment_received",
                        "payment_status": "captured",
                        "payment_id": payload.razorpay_payment_id,
                        "payment_amount_paise": payment["amount_paise"],
                        "paid_at": captured_at,
                    }
                },
            )
    elif current_user["role"] == "shelter":
        expiry = datetime.now(timezone.utc) + timedelta(days=int(plan.get("duration_days", 30)))
        await db.users.update_one(
            {"id": current_user["user_id"]},
            {
                "$set": {
                    "billing_plan": "pro",
                    "billing_plan_active_until": expiry.isoformat(),
                    "billing_last_payment_id": payload.razorpay_payment_id,
                }
            },
        )
    elif current_user["role"] == "vet":
        expiry = datetime.now(timezone.utc) + timedelta(days=int(plan.get("duration_days", 30)))
        await db.users.update_one(
            {"id": current_user["user_id"]},
            {
                "$set": {
                    "lead_plan_active_until": expiry.isoformat(),
                    "lead_plan_last_payment_id": payload.razorpay_payment_id,
                }
            },
        )

    return {"message": "Payment verified", "status": "captured"}

@api_router.get("/payments/my")
async def get_my_payments(current_user: dict = Depends(get_current_user)):
    payments = await db.payments.find({"user_id": current_user["user_id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)
    me = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "password": 0})
    return {
        "payments": payments,
        "billing": {
            "billing_plan": (me or {}).get("billing_plan", "basic"),
            "billing_plan_active_until": (me or {}).get("billing_plan_active_until"),
            "lead_plan_active_until": (me or {}).get("lead_plan_active_until"),
        },
    }

@api_router.get("/admin/payments/summary")
async def admin_payments_summary(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    month_window = _month_window_utc()
    captured = await db.payments.find(
        {
            "status": "captured",
            "captured_at": {
                "$gte": month_window["start"].isoformat(),
                "$lt": month_window["end"].isoformat(),
            },
        },
        {"_id": 0},
    ).to_list(1000)

    total_paise = sum(int(item.get("amount_paise", 0)) for item in captured)
    by_role: Dict[str, int] = {"adopter": 0, "shelter": 0, "vet": 0}
    by_shelter: Dict[str, int] = {}
    adoption_entries: List[Dict[str, Any]] = []

    for item in captured:
        role = item.get("role", "unknown")
        by_role[role] = by_role.get(role, 0) + int(item.get("amount_paise", 0))
        if role != "adopter":
            continue
        req_id = item.get("entity_id")
        if not req_id:
            continue
        adoption_req = await db.adoption_requests.find_one({"id": req_id}, {"_id": 0, "pet_id": 1})
        if not adoption_req:
            continue
        pet = await db.pets.find_one({"id": adoption_req.get("pet_id")}, {"_id": 0, "shelter_id": 1})
        shelter = await db.users.find_one(
            {"id": (pet or {}).get("shelter_id")},
            {"_id": 0, "name": 1, "shelter_name": 1},
        )
        shelter_name = (shelter or {}).get("shelter_name") or (shelter or {}).get("name") or "Unknown Shelter"
        alloc_paise = int(round(int(item.get("amount_paise", 0)) * PAYMENT_SPLIT_TO_SHELTER))
        by_shelter[shelter_name] = by_shelter.get(shelter_name, 0) + alloc_paise
        adoption_entries.append(
            {
                "request_id": req_id,
                "shelter_name": shelter_name,
                "amount_inr": round(int(item.get("amount_paise", 0)) / 100, 2),
                "allocation_to_shelter_inr": round(alloc_paise / 100, 2),
            }
        )

    top_shelters = [
        {"shelter_name": name, "amount_inr": round(paise / 100, 2)}
        for name, paise in sorted(by_shelter.items(), key=lambda x: x[1], reverse=True)[:10]
    ]
    return {
        "month_start": month_window["start"].date().isoformat(),
        "month_end_exclusive": month_window["end"].date().isoformat(),
        "total_revenue_inr": round(total_paise / 100, 2),
        "by_role_inr": {k: round(v / 100, 2) for k, v in by_role.items()},
        "donation_tracker": top_shelters,
        "adoption_transparency": adoption_entries[:25],
    }

@api_router.get("/dog-api/breeds")
async def get_dog_api_breeds(limit: int = 10, page: int = 0, q: Optional[str] = None):
    safe_limit = max(1, min(limit, 50))
    safe_page = max(0, page)
    breeds = await _dog_api_get("/v1/breeds", params={"limit": safe_limit, "page": safe_page})
    if q:
        keyword = q.strip().lower()
        breeds = [item for item in breeds if keyword in str(item.get("name", "")).lower()]
    return {"count": len(breeds), "results": breeds}

@api_router.get("/dog-api/breeds/{breed_id}")
async def get_dog_api_breed_by_id(breed_id: int):
    # TheDogAPI commonly exposes breed ids via /v1/breeds list; fetch and filter here.
    breeds = await _dog_api_get("/v1/breeds", params={"limit": 200, "page": 0})
    for breed in breeds:
        if int(breed.get("id", -1)) == int(breed_id):
            return breed
    raise HTTPException(status_code=404, detail="Breed not found")

@api_router.get("/dog-api/images/{image_id}")
async def get_dog_api_image(image_id: str):
    return await _dog_api_get(f"/v1/images/{image_id}")

@api_router.post("/dog-api/import-breeds")
async def import_dog_api_breeds_to_db(payload: DogApiImportRequest, current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in ["admin", "shelter"]:
        raise HTTPException(status_code=403, detail="Admin or shelter access required")

    limit = max(1, min(payload.limit, 100))
    page = max(0, payload.start_page)

    if current_user["role"] == "shelter":
        shelter = await db.users.find_one({"id": current_user["user_id"], "role": "shelter"}, {"_id": 0})
    else:
        if not payload.shelter_email:
            raise HTTPException(status_code=400, detail="shelter_email is required for admin imports")
        shelter = await db.users.find_one({"email": payload.shelter_email, "role": "shelter"}, {"_id": 0})
    if not shelter:
        raise HTTPException(status_code=404, detail="Shelter account not found")

    inserted = 0
    skipped = 0
    sampled: List[Dict[str, Any]] = []
    now_iso = datetime.now(timezone.utc).isoformat()

    while inserted < limit:
        breed_batch = await _dog_api_get("/v1/breeds", params={"limit": 50, "page": page})
        if not isinstance(breed_batch, list) or not breed_batch:
            break

        for breed in breed_batch:
            if inserted >= limit:
                break

            breed_name = (breed.get("name") or "").strip()
            if not breed_name:
                skipped += 1
                continue
            breed_id = breed.get("id")
            existing = await db.pets.find_one(
                {
                    "shelter_id": shelter["id"],
                    "source_dataset": "dog_api",
                    "source_breed_id": breed_id,
                },
                {"_id": 0, "id": 1},
            )
            if existing:
                skipped += 1
                continue

            image_url = None
            image_id = breed.get("reference_image_id")
            if image_id:
                try:
                    image_payload = await _dog_api_get(f"/v1/images/{image_id}")
                    image_url = image_payload.get("url")
                except Exception:
                    image_url = None

            life_span = breed.get("life_span") or "10 - 12 years"
            temperament = breed.get("temperament") or "Friendly, adaptable"
            bred_for = breed.get("bred_for") or "Companionship"
            weight_metric = ((breed.get("weight") or {}).get("metric") or "").strip()
            age_guess = _estimate_age_from_lifespan(life_span)
            gender = "Male" if (inserted % 2 == 0) else "Female"
            adoption_fee = [499, 799, 999][inserted % 3]

            pet_doc = {
                "id": str(uuid.uuid4()),
                "shelter_id": shelter["id"],
                "name": f"{breed_name.split()[0]}-{inserted + 1}",
                "breed": breed_name,
                "age": age_guess,
                "gender": gender,
                "health_status": "Healthy",
                "adoption_status": "available",
                "description": (
                    f"Temperament: {temperament}. "
                    f"Bred for: {bred_for}. "
                    f"Life span: {life_span}. "
                    f"Weight: {weight_metric} kg."
                ),
                "image": image_url,
                "created_at": now_iso,
                "source_dataset": "dog_api",
                "source_breed_id": breed_id,
                "source_image_id": image_id,
                "adoption_fee_inr": adoption_fee,
                "temperament": temperament,
                "life_span": life_span,
                "breed_group": breed.get("breed_group"),
            }
            await db.pets.insert_one(pet_doc)
            inserted += 1
            sampled.append(
                {
                    "name": pet_doc["name"],
                    "breed": pet_doc["breed"],
                    "adoption_fee_inr": pet_doc["adoption_fee_inr"],
                }
            )

        page += 1

    return {
        "message": "Dog API import completed",
        "inserted": inserted,
        "skipped": skipped,
        "requested_limit": limit,
        "shelter_email": shelter.get("email"),
        "sampled": sampled[:10],
    }

# Pet Routes
@api_router.post("/pets")
async def create_pet(
    name: str = Form(...),
    breed: str = Form(...),
    age: int = Form(...),
    gender: str = Form(...),
    health_status: str = Form(...),
    description: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")

    shelter = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "billing_plan": 1, "billing_plan_active_until": 1})
    plan_name = (shelter or {}).get("billing_plan", "basic")
    plan_active = _is_subscription_active((shelter or {}).get("billing_plan_active_until"))
    is_pro = plan_name == "pro" and plan_active
    if not is_pro:
        existing_count = await db.pets.count_documents({"shelter_id": current_user["user_id"]})
        if existing_count >= 5:
            raise HTTPException(
                status_code=402,
                detail="Basic plan allows up to 5 pets. Upgrade to Shelter Pro for unlimited listings.",
            )
    
    image_url = None
    if image:
        if not cloudinary:
            raise HTTPException(status_code=503, detail="Image upload service unavailable")
        try:
            upload_result = cloudinary.uploader.upload(image.file)
            image_url = upload_result["secure_url"]
        except Exception as e:
            logger.error(f"Cloudinary upload failed: {str(e)}")
            # Fallback to local storage or error
            raise HTTPException(status_code=500, detail="Image upload failed")

    pet_dict = {
        "id": str(uuid.uuid4()),
        "shelter_id": current_user["user_id"],
        "name": name,
        "breed": breed,
        "age": age,
        "gender": gender,
        "health_status": health_status,
        "adoption_status": "available",
        "description": description,
        "image": image_url,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.pets.insert_one(pet_dict.copy())
    return pet_dict

@api_router.get("/pets", response_model=List[Pet])
async def get_pets(breed: Optional[str] = None, age: Optional[int] = None, status: Optional[str] = None):
    query = {}
    if breed:
        query["breed"] = {"$regex": breed, "$options": "i"}
    if age:
        query["age"] = {"$lte": age}
    if status:
        query["adoption_status"] = status
    
    pets = await db.pets.find(query, {"_id": 0}).to_list(100)
    return pets

@api_router.get("/pets/{pet_id}", response_model=Pet)
async def get_pet(pet_id: str):
    pet = await db.pets.find_one({"id": pet_id}, {"_id": 0})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    return pet

@api_router.get("/pets/{pet_id}/passport")
async def get_pet_passport(pet_id: str, current_user: dict = Depends(get_current_user)):
    pet = await db.pets.find_one({"id": pet_id}, {"_id": 0})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")

    shelter = await db.users.find_one({"id": pet.get("shelter_id")}, {"_id": 0, "password": 0})
    records = await db.medical_records.find({"pet_id": pet_id}, {"_id": 0}).sort("created_at", -1).to_list(100)
    latest_adoption = await db.adoption_requests.find_one(
        {"pet_id": pet_id, "status": {"$in": ["approved", "delivered"]}},
        {"_id": 0},
        sort=[("created_at", -1)],
    )
    adopter = None
    if latest_adoption:
        adopter = await db.users.find_one({"id": latest_adoption.get("user_id")}, {"_id": 0, "password": 0})

    profile_url = f"http://localhost:3000/pets/{quote_plus(pet_id)}"
    qr_payload = f"PETCARE-PASSPORT|pet_id={pet_id}|profile={profile_url}"
    qr_code_base64 = _build_qr_base64(qr_payload)
    handover_payload = ""
    handover_qr_code_base64 = ""
    if latest_adoption:
        request_id = latest_adoption.get("id", "")
        token = (request_id or "")[-12:] or pet_id[-12:]
        handover_payload = f"PETCARE-HANDOVER|pet_id={pet_id}|request_id={request_id}|token={token}"
        handover_qr_code_base64 = _build_qr_base64(handover_payload)

    return {
        "passport_id": f"PASS-{pet_id[:8].upper()}",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "pet": pet,
        "shelter": shelter,
        "adopter": adopter,
        "medical_records": records,
        "qr_payload": qr_payload,
        "qr_code_base64": qr_code_base64,
        "handover_qr_payload": handover_payload,
        "handover_qr_code_base64": handover_qr_code_base64,
        "delivery_confirmed": bool(latest_adoption and latest_adoption.get("delivered_at")),
        "delivery_confirmed_at": latest_adoption.get("delivered_at") if latest_adoption else None,
    }

@api_router.post("/pets/{pet_id}/passport/scan-delivery")
async def confirm_delivery_by_qr_scan(
    pet_id: str,
    payload: DeliveryScanRequest,
    current_user: dict = Depends(get_current_user),
):
    if current_user["role"] not in ["shelter", "admin"]:
        raise HTTPException(status_code=403, detail="Shelter or admin access required")

    fields = _extract_handover_payload_fields(payload.qr_payload)
    scanned_pet_id = fields.get("pet_id")
    request_id = fields.get("request_id")
    token = fields.get("token")
    if scanned_pet_id != pet_id or not request_id or not token:
        raise HTTPException(status_code=400, detail="Invalid handover QR payload")

    adoption = await db.adoption_requests.find_one({"id": request_id, "pet_id": pet_id}, {"_id": 0})
    if not adoption:
        raise HTTPException(status_code=404, detail="Adoption request not found")
    if adoption.get("status") not in ["payment_received", "delivered"]:
        raise HTTPException(status_code=400, detail="Adoption must be approved and paid before delivery")

    if current_user["role"] == "shelter":
        pet = await db.pets.find_one({"id": pet_id}, {"_id": 0})
        if not pet or pet.get("shelter_id") != current_user["user_id"]:
            raise HTTPException(status_code=403, detail="Not authorized for this pet")

    expected = (request_id or "")[-12:] or pet_id[-12:]
    if token != expected:
        raise HTTPException(status_code=400, detail="QR token mismatch")

    return await _complete_handover(adoption, current_user["user_id"])

@api_router.post("/adoption/confirm-handover")
async def confirm_handover(
    payload: HandoverConfirmRequest,
    current_user: dict = Depends(get_current_user),
):
    # 1) only shelters can confirm handover (as requested)
    if current_user["role"] != "shelter":
        raise HTTPException(status_code=403, detail="Only shelters can confirm delivery")

    adoption = await db.adoption_requests.find_one({"id": payload.adoption_id}, {"_id": 0})
    if not adoption:
        raise HTTPException(status_code=404, detail="Adoption request not found")

    if adoption.get("status") not in ["payment_received", "delivered"]:
        raise HTTPException(status_code=400, detail="Adoption must be approved and paid before handover")

    pet = await db.pets.find_one({"id": adoption.get("pet_id")}, {"_id": 0})
    if not pet or pet.get("shelter_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized for this adoption")

    shelter = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0, "billing_plan": 1, "billing_plan_active_until": 1})
    is_pro = (shelter or {}).get("billing_plan") == "pro" and _is_subscription_active((shelter or {}).get("billing_plan_active_until"))
    if not is_pro:
        raise HTTPException(status_code=402, detail="QR handover requires Shelter Pro plan")

    if payload.qr_payload:
        fields = _extract_handover_payload_fields(payload.qr_payload)
        qr_type = (fields.get("type") or "").upper()
        qr_request_id = fields.get("request_id")
        qr_token = fields.get("token")
        if qr_type and qr_type not in ["PET_ADOPTION_HANDOVER", "PETCARE-HANDOVER"]:
            raise HTTPException(status_code=400, detail="Unsupported QR type")
        if qr_request_id and qr_request_id != payload.adoption_id:
            raise HTTPException(status_code=400, detail="QR adoption id mismatch")
        expected_token = payload.adoption_id[-12:] if payload.adoption_id else ""
        if qr_token and qr_token != expected_token:
            raise HTTPException(status_code=400, detail="Invalid QR token")

    # 2 + 3) mark delivered and transfer ownership to adopter
    return await _complete_handover(adoption, current_user["user_id"])

@api_router.put("/pets/{pet_id}")
async def update_pet(pet_id: str, pet_update: PetCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")
    
    pet = await db.pets.find_one({"id": pet_id}, {"_id": 0})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    
    if pet["shelter_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_dict = pet_update.model_dump(exclude_unset=True)
    await db.pets.update_one({"id": pet_id}, {"$set": update_dict})
    return {"message": "Pet updated"}

@api_router.put("/pets/{pet_id}/status")
async def update_pet_status(pet_id: str, status: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")
    
    await db.pets.update_one({"id": pet_id, "shelter_id": current_user["user_id"]}, {"$set": {"adoption_status": status}})
    return {"message": "Status updated"}

@api_router.get("/shelter/pets")
async def get_shelter_pets(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")
    
    pets = await db.pets.find({"shelter_id": current_user["user_id"]}, {"_id": 0}).to_list(100)
    return pets

# Adoption Routes
@api_router.post("/adoption-requests", response_model=AdoptionRequest)
async def create_adoption_request(request: AdoptionRequestCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")
    
    # Check if pet exists and is available
    pet = await db.pets.find_one({"id": request.pet_id}, {"_id": 0})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    if pet["adoption_status"] != "available":
        raise HTTPException(status_code=400, detail="Pet not available")
    
    # Check for existing request
    existing = await db.adoption_requests.find_one({"user_id": current_user["user_id"], "pet_id": request.pet_id}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Request already exists")
    
    request_dict = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["user_id"],
        "pet_id": request.pet_id,
        "status": "pending",
        "message": request.message,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.adoption_requests.insert_one(request_dict.copy())
    return AdoptionRequest(**request_dict)

@api_router.post("/adoption/mock-secure-adoption/{pet_id}")
async def mock_secure_adoption_checkout(pet_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")

    pet = await db.pets.find_one({"id": pet_id}, {"_id": 0})
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    if pet.get("adoption_status") != "available":
        raise HTTPException(status_code=400, detail="Pet is not available for adoption")

    existing = await db.adoption_requests.find_one(
        {"user_id": current_user["user_id"], "pet_id": pet_id},
        {"_id": 0},
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    request_id = existing.get("id") if existing else str(uuid.uuid4())
    # Simulate gateway processing delay for hackathon demo.
    await asyncio.sleep(2)

    if existing:
        await db.adoption_requests.update_one(
            {"id": request_id},
            {
                "$set": {
                    "status": "payment_received",
                    "message": existing.get("message") or "Secure adoption checkout completed",
                    "payment_status": "captured",
                    "payment_provider": "mock_gateway",
                    "payment_id": f"mock_pay_{request_id[:8]}",
                    "paid_at": now_iso,
                    "approved_at": existing.get("approved_at") or now_iso,
                }
            },
        )
    else:
        request_doc = {
            "id": request_id,
            "user_id": current_user["user_id"],
            "pet_id": pet_id,
            "status": "payment_received",
            "message": "Secure adoption checkout completed",
            "created_at": now_iso,
            "approved_at": now_iso,
            "payment_status": "captured",
            "payment_provider": "mock_gateway",
            "payment_id": f"mock_pay_{request_id[:8]}",
            "paid_at": now_iso,
        }
        await db.adoption_requests.insert_one(request_doc)

    await db.pets.update_one(
        {"id": pet_id},
        {
            "$set": {
                "adoption_status": "adopted",
                "status": "reserved",
                "reserved_for_user_id": current_user["user_id"],
                "reserved_at": now_iso,
            }
        },
    )

    return {
        "message": "Mock payment successful. Adoption secured.",
        "request_id": request_id,
        "status": "payment_received",
        "payment_id": f"mock_pay_{request_id[:8]}",
    }

@api_router.get("/adoption-requests/my-requests")
async def get_my_requests(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")
    
    requests = await db.adoption_requests.find({"user_id": current_user["user_id"]}, {"_id": 0}).to_list(100)
    
    # Enrich with pet details
    for req in requests:
        pet = await db.pets.find_one({"id": req["pet_id"]}, {"_id": 0})
        if pet:
            req["pet"] = pet
    
    return requests

@api_router.get("/shelter/adoption-requests")
async def get_shelter_requests(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")
    
    # Get pets owned by this shelter
    pets = await db.pets.find({"shelter_id": current_user["user_id"]}, {"_id": 0}).to_list(100)
    pet_ids = [pet["id"] for pet in pets]
    
    # Get requests for these pets
    requests = await db.adoption_requests.find({"pet_id": {"$in": pet_ids}}, {"_id": 0}).to_list(100)
    
    # Enrich with pet and user details
    for req in requests:
        pet = await db.pets.find_one({"id": req["pet_id"]}, {"_id": 0})
        user = await db.users.find_one({"id": req["user_id"]}, {"_id": 0, "password": 0})
        if pet:
            req["pet"] = pet
        if user:
            req["user"] = user
    
    return requests

@api_router.put("/adoption-requests/{request_id}/status")
async def update_adoption_status(request_id: str, new_status: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")
    
    # Get the request
    request = await db.adoption_requests.find_one({"id": request_id}, {"_id": 0})
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    
    # Verify the shelter owns the pet
    pet = await db.pets.find_one({"id": request["pet_id"]}, {"_id": 0})
    if not pet or pet["shelter_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_payload = {"status": new_status}
    if new_status == "approved":
        update_payload["approved_at"] = datetime.now(timezone.utc).isoformat()
    await db.adoption_requests.update_one({"id": request_id}, {"$set": update_payload})
    
    # If approved, update pet status
    if new_status == "approved":
        await db.pets.update_one({"id": request["pet_id"]}, {"$set": {"adoption_status": "adopted"}})
        await schedule_post_adoption_checkins()
    
    return {"message": "Status updated"}

@api_router.put("/adoption-requests/{request_id}/cancel")
async def cancel_adoption_request_by_adopter(request_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")

    request = await db.adoption_requests.find_one({"id": request_id}, {"_id": 0})
    if not request or request.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Request not found")
    if request.get("status") in ["rejected", "cancelled_by_adopter", "cancelled_by_shelter", "cancelled_by_admin"]:
        raise HTTPException(status_code=400, detail="Request already closed")

    await db.adoption_requests.update_one(
        {"id": request_id},
        {"$set": {"status": "cancelled_by_adopter", "cancelled_at": datetime.now(timezone.utc).isoformat()}},
    )
    if request.get("status") in ["approved", "payment_received"]:
        await db.pets.update_one({"id": request["pet_id"]}, {"$set": {"adoption_status": "available"}})
    return {"message": "Adoption request cancelled"}

@api_router.put("/shelter/adoption-requests/{request_id}/cancel")
async def cancel_adoption_request_by_shelter(request_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "shelter":
        raise HTTPException(status_code=403, detail="Shelter access required")

    request = await db.adoption_requests.find_one({"id": request_id}, {"_id": 0})
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    pet = await db.pets.find_one({"id": request["pet_id"]}, {"_id": 0})
    if not pet or pet.get("shelter_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    if request.get("status") in ["rejected", "cancelled_by_adopter", "cancelled_by_shelter", "cancelled_by_admin"]:
        raise HTTPException(status_code=400, detail="Request already closed")

    await db.adoption_requests.update_one(
        {"id": request_id},
        {"$set": {"status": "cancelled_by_shelter", "cancelled_at": datetime.now(timezone.utc).isoformat()}},
    )
    if request.get("status") in ["approved", "payment_received"]:
        await db.pets.update_one({"id": request["pet_id"]}, {"$set": {"adoption_status": "available"}})
    return {"message": "Adoption request cancelled by shelter"}

@api_router.get("/admin/adoption-requests")
async def get_all_adoption_requests_admin(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    requests = await db.adoption_requests.find({}, {"_id": 0}).sort("created_at", -1).to_list(300)
    return requests

@api_router.put("/admin/adoption-requests/{request_id}/cancel")
async def cancel_adoption_request_by_admin(request_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    request = await db.adoption_requests.find_one({"id": request_id}, {"_id": 0})
    if not request:
        raise HTTPException(status_code=404, detail="Request not found")
    if request.get("status") in ["rejected", "cancelled_by_adopter", "cancelled_by_shelter", "cancelled_by_admin"]:
        raise HTTPException(status_code=400, detail="Request already closed")

    await db.adoption_requests.update_one(
        {"id": request_id},
        {"$set": {"status": "cancelled_by_admin", "cancelled_at": datetime.now(timezone.utc).isoformat()}},
    )
    if request.get("status") in ["approved", "payment_received"]:
        await db.pets.update_one({"id": request["pet_id"]}, {"$set": {"adoption_status": "available"}})
    return {"message": "Adoption request cancelled by admin"}

@api_router.get("/adoption-checkins/my")
async def get_my_checkins(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")

    await schedule_post_adoption_checkins()
    checkins = await db.post_adoption_checkins.find(
        {"user_id": current_user["user_id"]},
        {"_id": 0}
    ).sort("due_at", -1).to_list(200)

    for checkin in checkins:
        pet = await db.pets.find_one({"id": checkin.get("pet_id")}, {"_id": 0})
        if pet:
            checkin["pet"] = pet
    return checkins

@api_router.put("/adoption-checkins/{checkin_id}/complete")
async def complete_checkin(checkin_id: str, payload: CheckInCompleteRequest, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")

    ai_assessment = None
    if payload.photo_base64:
        image = _decode_base64_image(payload.photo_base64)
        if image:
            summary = await _summarize_image_basic(image)
            prompt = f"""You are a veterinary post-adoption wellness assistant.
Analyze this check-in summary and provide a compact wellness observation.
- Image metadata: {summary}
- Pet owner notes: {payload.notes or "No notes provided"}

Return:
1) likely condition cues (coat/energy/body condition assumptions with uncertainty)
2) follow-up care tips
3) whether a routine vet visit is recommended"""
            try:
                response = groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": "You provide cautious wellness observations, not diagnosis."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.3,
                    max_tokens=260,
                )
                ai_assessment = response.choices[0].message.content
            except Exception:
                ai_assessment = "AI assessment unavailable for this check-in."

    result = await db.post_adoption_checkins.update_one(
        {"id": checkin_id, "user_id": current_user["user_id"]},
        {
            "$set": {
                "status": "completed",
                "notes": payload.notes,
                "photo_filename": payload.photo_filename,
                "photo_uploaded": bool(payload.photo_base64),
                "ai_assessment": ai_assessment,
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }
        },
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Check-in not found")
    return {"message": "Check-in marked complete", "ai_assessment": ai_assessment}

# Appointment Routes
@api_router.post("/appointments", response_model=Appointment)
async def create_appointment(appointment: AppointmentCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")
    
    appointment_dict = {
        "id": str(uuid.uuid4()),
        "vet_id": appointment.vet_id,
        "user_id": current_user["user_id"],
        "pet_name": appointment.pet_name,
        "date": appointment.date,
        "time": appointment.time,
        "status": "pending",
        "reason": appointment.reason,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.appointments.insert_one(appointment_dict.copy())
    return Appointment(**appointment_dict)

@api_router.get("/appointments/my-appointments")
async def get_my_appointments(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")
    
    appointments = await db.appointments.find({"user_id": current_user["user_id"]}, {"_id": 0}).to_list(100)
    
    # Enrich with vet details
    for appt in appointments:
        vet = await db.users.find_one({"id": appt["vet_id"]}, {"_id": 0, "password": 0})
        if vet:
            appt["vet"] = vet
    
    return appointments

@api_router.get("/vet/appointments")
async def get_vet_appointments(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")
    
    appointments = await db.appointments.find({"vet_id": current_user["user_id"]}, {"_id": 0}).to_list(100)
    
    # Enrich with user details
    for appt in appointments:
        user = await db.users.find_one({"id": appt["user_id"]}, {"_id": 0, "password": 0})
        if user:
            appt["user"] = user
    
    return appointments

@api_router.put("/appointments/{appointment_id}/status")
async def update_appointment_status(appointment_id: str, new_status: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")
    
    result = await db.appointments.update_one({"id": appointment_id, "vet_id": current_user["user_id"]}, {"$set": {"status": new_status}})
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Appointment not found")
    
    return {"message": "Status updated"}

@api_router.put("/appointments/{appointment_id}/cancel")
async def cancel_appointment_by_adopter(appointment_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "adopter":
        raise HTTPException(status_code=403, detail="Adopter access required")
    appointment = await db.appointments.find_one({"id": appointment_id}, {"_id": 0})
    if not appointment or appointment.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.get("status") in ["cancelled", "cancelled_by_admin", "completed"]:
        raise HTTPException(status_code=400, detail="Appointment already closed")

    await db.appointments.update_one(
        {"id": appointment_id},
        {"$set": {"status": "cancelled", "cancelled_at": datetime.now(timezone.utc).isoformat()}},
    )
    return {"message": "Appointment cancelled"}

@api_router.put("/vet/appointments/{appointment_id}/cancel")
async def cancel_appointment_by_vet(appointment_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")
    appointment = await db.appointments.find_one({"id": appointment_id}, {"_id": 0})
    if not appointment or appointment.get("vet_id") != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.get("status") in ["cancelled", "cancelled_by_admin", "completed"]:
        raise HTTPException(status_code=400, detail="Appointment already closed")

    await db.appointments.update_one(
        {"id": appointment_id},
        {"$set": {"status": "cancelled", "cancelled_at": datetime.now(timezone.utc).isoformat()}},
    )
    return {"message": "Appointment cancelled by vet"}

@api_router.get("/admin/appointments")
async def get_all_appointments_admin(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    appointments = await db.appointments.find({}, {"_id": 0}).sort("created_at", -1).to_list(300)
    return appointments

@api_router.put("/admin/appointments/{appointment_id}/cancel")
async def cancel_appointment_by_admin(appointment_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    appointment = await db.appointments.find_one({"id": appointment_id}, {"_id": 0})
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.get("status") in ["cancelled", "cancelled_by_admin", "completed"]:
        raise HTTPException(status_code=400, detail="Appointment already closed")
    await db.appointments.update_one(
        {"id": appointment_id},
        {"$set": {"status": "cancelled_by_admin", "cancelled_at": datetime.now(timezone.utc).isoformat()}},
    )
    return {"message": "Appointment cancelled by admin"}

@api_router.get("/vets")
async def get_vets():
    vets = await db.users.find({"role": "vet", "approved": True}, {"_id": 0, "password": 0}).to_list(100)
    visible = [{**vet, "lead_visibility": _is_vet_lead_active(vet)} for vet in vets]
    paid_visible = [vet for vet in visible if vet["lead_visibility"]]
    return paid_visible if paid_visible else visible

@api_router.get("/nearby/shelters")
async def get_nearby_shelters(lat: Optional[float] = None, lng: Optional[float] = None, radius_km: float = 25):
    shelters = await db.users.find(
        {"role": "shelter", "approved": True},
        {"_id": 0, "password": 0}
    ).to_list(300)

    results = []
    for shelter in shelters:
        coords = _coords_from_location_text(shelter.get("location"))
        if not coords:
            continue
        nearest_distance = None
        if lat is not None and lng is not None:
            nearest_distance = _haversine_km(lat, lng, coords["lat"], coords["lng"])
            if nearest_distance > radius_km:
                continue

        featured_pet = await db.pets.find_one(
            {"shelter_id": shelter["id"], "adoption_status": "available"},
            {"_id": 0},
            sort=[("created_at", -1)]
        )
        results.append({
            **shelter,
            "coordinates": coords,
            "distance_km": round(nearest_distance, 2) if nearest_distance is not None else None,
            "featured_pet": featured_pet,
        })
    return results

@api_router.get("/nearby/vets")
async def get_nearby_vets(lat: Optional[float] = None, lng: Optional[float] = None, radius_km: float = 25):
    vets = await db.users.find(
        {"role": "vet", "approved": True},
        {"_id": 0, "password": 0}
    ).to_list(300)

    results = []
    for vet in vets:
        coords = _coords_from_location_text(vet.get("location"))
        if not coords:
            continue
        nearest_distance = None
        if lat is not None and lng is not None:
            nearest_distance = _haversine_km(lat, lng, coords["lat"], coords["lng"])
            if nearest_distance > radius_km:
                continue

        results.append({
            **vet,
            "lead_visibility": _is_vet_lead_active(vet),
            "coordinates": coords,
            "distance_km": round(nearest_distance, 2) if nearest_distance is not None else None,
        })
    paid_visible = [item for item in results if item.get("lead_visibility")]
    return paid_visible if paid_visible else results

@api_router.get("/nearby/locationiq")
async def get_locationiq_nearby(
    lat: float = 19.0760,
    lng: Optional[float] = 72.8777,
    lon: Optional[float] = None,
    poi_type: str = "veterinary",
    radius_m: int = 5000,
    current_user: dict = Depends(get_current_user),
):
    if not LOCATIONIQ_API_KEY:
        raise HTTPException(status_code=503, detail="LocationIQ API key is not configured")

    poi_tag_map = {
        "vet": "veterinary",
        "veterinary": "veterinary",
        "shelter": "animal_shelter",
        "animal_shelter": "animal_shelter",
        "pet_store": "pet",
        "all": "all",
    }
    tag = poi_tag_map.get((poi_type or "").strip().lower(), (poi_type or "veterinary"))
    safe_radius = min(max(radius_m, 1), 30000)

    query_lng = lon if lon is not None else lng
    if query_lng is None:
        query_lng = 72.8777

    async def fetch_results_for_tag(client_http: httpx.AsyncClient, tag_value: str) -> List[Dict[str, Any]]:
        params = {
            "key": LOCATIONIQ_API_KEY,
            "lat": lat,
            "lon": query_lng,
            "tag": tag_value,
            "radius": safe_radius,
            "format": "json",
        }
        resp = await client_http.get(f"{LOCATIONIQ_BASE_URL}/v1/nearby", params=params)
        if resp.status_code == 404:
            # Compatibility fallback for older LocationIQ path format.
            resp = await client_http.get(f"{LOCATIONIQ_BASE_URL}/v1/nearby.php", params=params)
        if resp.status_code >= 400:
            raise HTTPException(status_code=502, detail=f"LocationIQ request failed ({resp.status_code})")

        payload = resp.json()
        if not isinstance(payload, list):
            return []
        return payload

    try:
        async with httpx.AsyncClient(timeout=15.0) as client_http:
            raw_results = await fetch_results_for_tag(client_http, tag)
            # Fallback for alternate tag formats when first query returns empty.
            if not raw_results and ":" not in tag and tag not in ["all", "pet"]:
                raw_results = await fetch_results_for_tag(client_http, f"amenity:{tag}")

            normalized = []
            for item in raw_results:
                item_lat = item.get("lat")
                item_lon = item.get("lon")
                if item_lat is None or item_lon is None:
                    continue

                address = item.get("address") or {}
                name = item.get("name") or address.get("name") or item.get("display_name", "Nearby place")
                normalized.append(
                    {
                        "id": str(item.get("place_id") or item.get("osm_id") or uuid.uuid4()),
                        "name": name,
                        "display_name": item.get("display_name"),
                        "class": item.get("class"),
                        "type": item.get("type"),
                        "distance_m": item.get("distance"),
                        "address": address,
                        "coordinates": {
                            "lat": float(item_lat),
                            "lng": float(item_lon),
                        },
                        "source": "locationiq",
                    }
                )

            return {
                "count": len(normalized),
                "results": normalized,
                "tag": tag,
                "radius_m": safe_radius,
            }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"LocationIQ integration error: {exc}")

# Medical Records Routes
@api_router.post("/medical-records", response_model=MedicalRecord)
async def create_medical_record(record: MedicalRecordCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "vet":
        raise HTTPException(status_code=403, detail="Vet access required")
    
    record_dict = {
        "id": str(uuid.uuid4()),
        "pet_id": record.pet_id,
        "vet_id": current_user["user_id"],
        "diagnosis": record.diagnosis,
        "prescription": record.prescription,
        "vaccination_date": record.vaccination_date,
        "notes": record.notes,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.medical_records.insert_one(record_dict.copy())
    return MedicalRecord(**record_dict)

@api_router.get("/medical-records/pet/{pet_id}")
async def get_pet_medical_records(pet_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in ["vet", "adopter", "shelter", "admin"]:
        raise HTTPException(status_code=403, detail="Access denied")
    records = await db.medical_records.find({"pet_id": pet_id}, {"_id": 0}).to_list(100)
    
    # Enrich with vet details
    for record in records:
        vet = await db.users.find_one({"id": record["vet_id"]}, {"_id": 0, "password": 0})
        if vet:
            record["vet"] = vet
    
    return records

# AI Routes
@api_router.post("/ai/smart-match")
async def smart_match_recommendations(request: SmartMatchRequest, current_user: dict = Depends(get_current_user)):
    pets = await db.pets.find({"adoption_status": "available"}, {"_id": 0}).to_list(300)
    if not pets:
        return {"matches": [], "explanation": "No pets available for matching right now."}

    ranked = sorted(
        [_smart_match_score(pet, request) for pet in pets],
        key=lambda item: item["score"],
        reverse=True,
    )
    top_matches = ranked[:5]

    summary_prompt = f"""You are helping with pet adoption compatibility.
Adopter profile:
- Home type: {request.home_type or "unknown"}
- Has kids: {request.has_kids if request.has_kids is not None else "unknown"}
- Has other pets: {request.has_other_pets if request.has_other_pets is not None else "unknown"}
- Away hours/day: {request.away_hours_per_day if request.away_hours_per_day is not None else "unknown"}
- Activity level: {request.activity_level or "unknown"}
- Experience level: {request.experience_level or "unknown"}
- Notes: {request.notes or "none"}

Top candidate pets:
{chr(10).join([f"- {m['pet']['name']} ({m['pet']['breed']}), score={m['score']}, reasons={', '.join(m['reasons'])}" for m in top_matches])}

Write a concise compatibility explanation in under 120 words and include one caution item."""
    explanation = "Generated personalized matches based on lifestyle fit."
    try:
        ai_response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are an adoption counselor focused on reducing pet return rates."},
                {"role": "user", "content": summary_prompt},
            ],
            temperature=0.4,
            max_tokens=220,
        )
        explanation = ai_response.choices[0].message.content
    except Exception:
        pass

    return {
        "matches": top_matches,
        "explanation": explanation,
    }

@api_router.post("/ai/recommend-pets")
async def recommend_pets(request: AIRecommendationRequest, current_user: dict = Depends(get_current_user)):
    smart_request = SmartMatchRequest(
        preferred_breed=request.preferred_breed,
        preferred_age=request.preferred_age,
        home_type=request.living_type,
        location=request.location,
    )
    result = await smart_match_recommendations(smart_request, current_user)
    return {
        "recommendations": [item["pet"] for item in result["matches"][:3]],
        "matches": result["matches"],
        "explanation": result["explanation"],
    }

@api_router.post("/ai/predict-disease")
async def predict_disease(request: DiseasePredictionRequest, current_user: dict = Depends(get_current_user)):
    prompt = f"""As a veterinary AI assistant, analyze the following:

Symptoms: {request.symptoms}
Pet Age: {request.pet_age} years
Breed: {request.breed}

Provide:
1. Possible diseases (list top 3)
2. Severity level (low/medium/high)
3. Recommendations
4. When to seek immediate vet care

Be concise and practical."""
    
    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "system", "content": "You are a veterinary AI assistant. Provide helpful but not definitive medical advice."}, 
                     {"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=512
        )
        
        return {"prediction": response.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")

@api_router.post("/ai/triage")
async def triage_pet_case(request: AITriageRequest, current_user: dict = Depends(get_current_user)):
    level = _triage_level_from_symptoms(request.symptoms, request.duration_hours)
    category = "MONITOR"
    if "Level 2" in level:
        category = "URGENT"
    if "Level 3" in level:
        category = "EMERGENCY"

    prompt = f"""You are an emergency veterinary triage assistant.
Pet details:
- Breed: {request.breed}
- Age: {request.pet_age} years
- Symptoms: {request.symptoms}
- Symptom duration (hours): {request.duration_hours if request.duration_hours is not None else "Unknown"}
- Appetite change: {request.appetite_change or "Unknown"}
- Energy level: {request.energy_level or "Unknown"}
- Additional notes: {request.additional_notes or "None"}
- Triage level selected by rule engine: {level}

Return:
1) Urgency category: EMERGENCY, URGENT, or MONITOR
2) Likely concerns (top 3)
3) Immediate at-home actions
4) Clear threshold for going to a vet ER
Keep it practical and concise."""

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a veterinary triage assistant. Be safety-first and concise."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=500,
        )
        location_text = current_user.get("location")
        inferred = _coords_from_location_text(location_text)
        lat = request.lat if request.lat is not None else (inferred or {}).get("lat")
        lng = request.lng if request.lng is not None else (inferred or {}).get("lng")
        nearest_clinic = None
        route_url = None
        if lat is not None and lng is not None:
            nearest_clinic = await _nearest_vet_for_coords(lat, lng)
            if nearest_clinic and nearest_clinic.get("coordinates"):
                route_url = (
                    "https://www.google.com/maps/dir/?api=1"
                    f"&origin={lat},{lng}"
                    f"&destination={nearest_clinic['coordinates']['lat']},{nearest_clinic['coordinates']['lng']}"
                )

        vet_on_call = os.environ.get("VET_ON_CALL_NUMBER", "+91-99999-00000")
        actions: List[str] = []
        if category == "MONITOR":
            actions = [
                "Start home care and hydration",
                "Monitor temperature, appetite, and activity every 4-6 hours",
                "Book a routine vet visit if symptoms persist for 24 hours",
            ]
        elif category == "URGENT":
            actions = [
                "Book a same-day vet appointment in the app",
                "Limit activity and keep the pet warm and hydrated",
                "Escalate to emergency if breathing worsens, collapse occurs, or blood appears",
            ]
        else:
            actions = [
                "Treat as emergency now",
                f"Call Vet-on-Call immediately: {vet_on_call}",
                "Travel to nearest 24/7 clinic without delay",
            ]

        return {
            "level": level,
            "category": category,
            "triage": response.choices[0].message.content,
            "actions": actions,
            "vet_on_call": vet_on_call if category == "EMERGENCY" else None,
            "nearest_24x7_clinic": nearest_clinic if category == "EMERGENCY" else None,
            "route_url": route_url if category == "EMERGENCY" else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI triage error: {str(e)}")

@api_router.post("/ai/safe-home")
async def safe_home_video_analyzer(request: Request, current_user: dict = Depends(get_current_user)):
    content_type = request.headers.get("content-type", "").lower()

    pet_type = ""
    pet_age = None
    home_description = ""
    hazards_observed = ""
    rooms: List[str] = []
    video_notes = ""
    video_filename = None
    media_insight = None

    if "application/json" in content_type:
        body = await request.json()
        pet_type = (body or {}).get("pet_type", "")
        pet_age = (body or {}).get("pet_age")
        home_description = (body or {}).get("home_description", "")
        hazards_observed = (body or {}).get("hazards_observed", "")
        rooms = (body or {}).get("rooms") or []
        video_notes = (body or {}).get("video_notes", "")
    else:
        form = await request.form()
        pet_type = str(form.get("pet_type") or "")
        pet_age = _safe_int(form.get("pet_age"), default=0) or None
        home_description = str(form.get("home_description") or "")
        hazards_observed = str(form.get("hazards_observed") or "")
        rooms_text = str(form.get("rooms") or "")
        rooms = [item.strip() for item in rooms_text.split(",") if item.strip()]
        video_notes = str(form.get("video_notes") or "")

        media = form.get("video_file")
        if isinstance(media, UploadFile):
            video_filename = media.filename
            media_bytes = await media.read()
            media_size_kb = round(len(media_bytes) / 1024, 2)
            media_insight = f"Uploaded file '{video_filename}' ({media_size_kb} KB)."

    if not pet_type or not home_description:
        raise HTTPException(status_code=400, detail="pet_type and home_description are required")

    rooms_text = ", ".join(rooms) if rooms else "Not specified"
    prompt = f"""You are a pet safety auditor.
Analyze this home environment for {pet_type} (age: {pet_age if pet_age is not None else "Unknown"}):
- Home description: {home_description}
- Hazards observed: {hazards_observed or "None reported"}
- Rooms reviewed: {rooms_text}
- Video notes / observations: {video_notes or "None provided"}
- Upload metadata: {media_insight or "No file metadata provided"}

Return:
1) Safety score out of 100
2) Top risks found
3) Room-by-room fixes
4) Priority checklist for next 24 hours
5) Suggested products/tools (generic)
Keep recommendations specific and actionable."""

    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a pet-proofing expert and veterinary safety advisor."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,
            max_tokens=650,
        )
        return {
            "analysis": response.choices[0].message.content,
            "video_received": bool(video_filename),
            "video_filename": video_filename,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Safe-home analysis error: {str(e)}")

# Socket.io Events
if sio is not None:
    @sio.event
    async def connect(sid, environ, auth):
        logger.info(f"Socket connected sid={sid}")

    @sio.event
    async def disconnect(sid):
        logger.info(f"Socket disconnected sid={sid}")

    @sio.on("join")
    async def handle_join(sid, data):
        room = (data or {}).get("room")
        if not room:
            return
        await sio.enter_room(sid, room)
        logger.info(f"SID {sid} joined room {room}")

    @sio.on("message")
    async def handle_message(sid, data):
        room = (data or {}).get("room")
        if not room:
            return
        message = {
            "id": str(uuid.uuid4()),
            "sender_id": (data or {}).get("sender_id"),
            "sender_name": (data or {}).get("sender_name"),
            "text": (data or {}).get("text"),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        # Save to DB
        await db.messages.insert_one({**message, "room": room})
        # Broadcast to room
        await sio.emit("message", message, room=room)

    @sio.on("typing:start")
    async def handle_typing_start(sid, data):
        room = (data or {}).get("room")
        if not room:
            return
        payload = {
            "sender_id": (data or {}).get("sender_id"),
            "sender_name": (data or {}).get("sender_name"),
        }
        await sio.emit("typing:start", payload, room=room, skip_sid=sid)

    @sio.on("typing:stop")
    async def handle_typing_stop(sid, data):
        room = (data or {}).get("room")
        if not room:
            return
        payload = {"sender_id": (data or {}).get("sender_id")}
        await sio.emit("typing:stop", payload, room=room, skip_sid=sid)

@api_router.get("/chat/history/{room}")
async def get_chat_history(room: str, current_user: dict = Depends(get_current_user)):
    messages = await db.messages.find({"room": room}, {"_id": 0}).sort("timestamp", 1).to_list(100)
    return messages

@api_router.delete("/chat/history/{room}")
async def clear_chat_history(room: str, current_user: dict = Depends(get_current_user)):
    user_id = current_user.get("user_id")
    if not room or not user_id or user_id not in room:
        raise HTTPException(status_code=403, detail="Not authorized to clear this chat")

    result = await db.messages.delete_many({"room": room})
    return {"message": "Chat cleared", "deleted_count": result.deleted_count}

@api_router.post("/chat/messages")
async def create_chat_message(payload: ChatMessageCreate, current_user: dict = Depends(get_current_user)):
    if not payload.room or not payload.text.strip():
        raise HTTPException(status_code=400, detail="room and text are required")

    message = {
        "id": str(uuid.uuid4()),
        "room": payload.room,
        "sender_id": current_user["user_id"],
        "sender_name": payload.sender_name or current_user.get("email", "User"),
        "text": payload.text.strip(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    await db.messages.insert_one(message.copy())
    return message

@api_router.get("/chat/rooms/my")
async def get_my_chat_rooms(current_user: dict = Depends(get_current_user)):
    user_id = current_user["user_id"]
    room_ids = await db.messages.distinct("room", {"room": {"$regex": user_id}})
    rooms: List[Dict[str, Any]] = []

    for room_id in room_ids:
        if not room_id or not str(room_id).startswith("chat_"):
            continue
        suffix = str(room_id)[5:]
        if "_" not in suffix:
            continue
        part_a, part_b = suffix.split("_", 1)
        other_user_id = part_b if part_a == user_id else part_a

        other_user = await db.users.find_one(
            {"id": other_user_id},
            {"_id": 0, "id": 1, "name": 1, "email": 1, "role": 1, "shelter_name": 1},
        )
        last_message = await db.messages.find_one(
            {"room": room_id},
            {"_id": 0},
            sort=[("timestamp", -1)],
        )
        rooms.append(
            {
                "room": room_id,
                "other_user": other_user,
                "last_message": last_message,
            }
        )

    rooms.sort(
        key=lambda r: (r.get("last_message") or {}).get("timestamp", ""),
        reverse=True,
    )
    return rooms

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_tasks():
    await backfill_legacy_user_approval()
    await ensure_demo_login_aliases()
    await ensure_core_test_accounts_passwords()
    await ensure_billing_defaults()
    if scheduler and not scheduler.running:
        scheduler.add_job(
            lambda: asyncio.create_task(run_checkin_scheduler_tick()),
            trigger=IntervalTrigger(minutes=30),
            id="post_adoption_checkins",
            replace_existing=True,
        )
        scheduler.start()
        await run_checkin_scheduler_tick()
        logger.info("APScheduler started for post-adoption check-ins")

@app.on_event("shutdown")
async def shutdown_db_client():
    if scheduler and scheduler.running:
        scheduler.shutdown(wait=False)
    client.close()
