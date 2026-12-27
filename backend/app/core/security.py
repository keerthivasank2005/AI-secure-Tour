from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterable, Optional

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.db.session import db

VALID_ROLES = {"TOURIST", "OPERATOR", "ADMIN"}

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security_bearer = HTTPBearer(auto_error=False)


def normalize_role(role: Optional[str]) -> str:
    value = (role or "TOURIST").strip().upper()
    return value if value in VALID_ROLES else "TOURIST"


def _require_jwt_secret() -> str:
    if not settings.JWT_SECRET or len(settings.JWT_SECRET) < 16:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Server authentication secret is not configured.",
        )
    return settings.JWT_SECRET


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password or hashed_password.startswith("$plain$"):
        # Fail closed: plaintext password fallback is strictly forbidden.
        return False
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    secret = _require_jwt_secret()
    to_encode = data.copy()
    if "role" in to_encode:
        to_encode["role"] = normalize_role(to_encode["role"])
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, secret, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    if not settings.JWT_SECRET:
        return None
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None
    if "role" in payload:
        payload["role"] = normalize_role(payload.get("role"))
    return payload


def _lookup_profile_role(user_id: str) -> str:
    profile = db.map_get("profiles", user_id)
    if isinstance(profile, dict):
        return normalize_role(profile.get("role"))
    return "TOURIST"


async def verify_supabase_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify a Supabase Auth access token against the Supabase Auth API.

    Identity (`sub`) and email come strictly from Supabase Auth.
    Authoritative role is resolved from profiles (never from client metadata).
    """
    if not settings.SUPABASE_URL or not settings.SUPABASE_PUBLISHABLE_KEY:
        return None

    url = f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/user"
    headers = {
        "apikey": settings.SUPABASE_PUBLISHABLE_KEY,
        "Authorization": f"Bearer {token}",
    }
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url, headers=headers)
        if response.status_code != 200:
            return None
        user = response.json()
    except Exception:
        return None

    user_id = user.get("id")
    if not user_id:
        return None

    return {
        "sub": user_id,
        "email": user.get("email"),
        "role": _lookup_profile_role(user_id),
        "auth_provider": "supabase",
    }


async def _resolve_token_payload(token: str) -> Optional[Dict[str, Any]]:
    if settings.AUTH_MODE == "supabase":
        return await verify_supabase_access_token(token)
    return decode_access_token(token)


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
) -> Optional[Dict[str, Any]]:
    if not credentials:
        return None
    return await _resolve_token_payload(credentials.credentials)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
) -> Dict[str, Any]:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = await _resolve_token_payload(credentials.credentials)
    if payload is None or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload["role"] = normalize_role(payload.get("role"))
    return payload


def require_role(allowed_roles: Iterable[str]):
    allowed = {normalize_role(r) for r in allowed_roles}

    async def role_checker(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        user_role = normalize_role(user.get("role"))
        if user_role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation not permitted for this role.",
            )
        return user

    return role_checker


def ensure_owner_or_role(
    user: Dict[str, Any],
    owner_id: str,
    allowed_roles: Iterable[str] = ("OPERATOR", "ADMIN"),
) -> None:
    user_role = normalize_role(user.get("role"))
    allowed = {normalize_role(r) for r in allowed_roles}
    if user.get("sub") != owner_id and user_role not in allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this resource.",
        )
