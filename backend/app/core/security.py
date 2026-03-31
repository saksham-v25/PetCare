import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext

from app.db import db


ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
security = HTTPBearer(auto_error=True)

JWT_SECRET = os.environ.get("JWT_SECRET", "").strip()
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256").strip()
ACCESS_TOKEN_EXPIRE_DAYS = int(os.environ.get("ACCESS_TOKEN_EXPIRE_DAYS", "7"))

ROLE_ALIASES = {
    "user": "adopter",
    "adopter": "adopter",
    "shelter": "shelter",
    "veterinarian": "vet",
    "vet": "vet",
    "admin": "admin",
}


def normalize_role(role: str) -> str:
    value = (role or "").strip().lower()
    normalized = ROLE_ALIASES.get(value)
    if not normalized:
        raise HTTPException(status_code=422, detail="Invalid role")
    return normalized


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: str, email: str, role: str) -> str:
    if not JWT_SECRET:
        raise RuntimeError("JWT_SECRET is not configured")
    payload = {
        "user_id": user_id,
        "email": email,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    if not JWT_SECRET:
        raise HTTPException(status_code=500, detail="JWT is not configured")
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


async def get_current_user_payload(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Dict[str, Any]:
    return decode_token(credentials.credentials)


async def get_current_user(
    payload: Dict[str, Any] = Depends(get_current_user_payload),
) -> Dict[str, Any]:
    user = await db.users.find_one({"id": payload.get("user_id")}, {"_id": 0, "password": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def require_roles(*roles: str):
    allowed = {normalize_role(role) for role in roles}

    async def _dependency(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        role = normalize_role(current_user.get("role", ""))
        if role not in allowed:
            raise HTTPException(status_code=403, detail="Forbidden")
        return current_user

    return _dependency


def is_approved_user(user: Optional[Dict[str, Any]]) -> bool:
    if not user:
        return False
    role = normalize_role(user.get("role", "adopter"))
    if role in {"adopter", "admin"}:
        return True
    return bool(user.get("approved"))


def role_matches(current_user: Dict[str, Any], role_names: Iterable[str]) -> bool:
    current = normalize_role(current_user.get("role", ""))
    normalized = {normalize_role(role) for role in role_names}
    return current in normalized

