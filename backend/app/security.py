import os
import hashlib
import hmac
import time
import base64
import json
import secrets
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings

security_bearer = HTTPBearer(auto_error=False)


def _get_signing_key() -> bytes:
    secret = (settings.SECRET_KEY or os.getenv("SECRET_KEY") or "agriscan_farmer_session_secret_vtu_2026").strip()
    return secret.encode("utf-8")

def hash_password(password: str) -> str:
    """
    Hashes a plain text password using PBKDF2-HMAC-SHA256 with a random 16-byte salt.
    """
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000
    )
    return f"{salt}:{key.hex()}"

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies a plain text password against a stored PBKDF2 hash.
    """
    if not hashed_password or ":" not in hashed_password:
        return False
    try:
        salt, key_hex = hashed_password.split(":", 1)
        key = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            100_000
        )
        return secrets.compare_digest(key.hex(), key_hex)
    except Exception:
        return False

def create_access_token(user_id: int, expires_in_seconds: int = 86400 * 30) -> str:
    """
    Creates a tamper-proof signed session token for farmer profile access.
    """
    payload = {
        "sub": user_id,
        "exp": int(time.time()) + expires_in_seconds
    }
    dumped = json.dumps(payload, separators=(',', ':')).encode('utf-8')
    b64_payload = base64.urlsafe_b64encode(dumped).decode('utf-8')
    sig = hmac.new(_get_signing_key(), b64_payload.encode('utf-8'), hashlib.sha256).hexdigest()
    return f"{b64_payload}.{sig}"

def verify_access_token(token: str) -> Optional[int]:
    """
    Verifies the HMAC signature and expiration timestamp of the session token.
    Returns authenticated user_id if valid, or None if expired/tampered.
    """
    if not token or "." not in token:
        return None
    try:
        b64_payload, sig = token.split(".", 1)
        expected_sig = hmac.new(_get_signing_key(), b64_payload.encode('utf-8'), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            return None
        payload_bytes = base64.urlsafe_b64decode(b64_payload.encode('utf-8'))
        payload = json.loads(payload_bytes.decode('utf-8'))
        if payload.get("exp", 0) < time.time():
            return None
        return payload.get("sub")
    except Exception:
        return None

def get_optional_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer)
) -> Optional[int]:
    """
    FastAPI dependency: Returns verified user_id if valid Bearer token provided, else None.
    """
    if not credentials or not credentials.credentials:
        return None
    return verify_access_token(credentials.credentials)

def require_current_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer)
) -> int:
    """
    FastAPI dependency: Enforces valid Bearer token, raising 401 Unauthorized if missing/invalid.
    """
    user_id = get_optional_user_id(credentials)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required or expired. Please log in.",
            headers={"WWW-Authenticate": "Bearer"}
        )
    return user_id
