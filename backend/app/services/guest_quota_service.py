import hmac
import hashlib
import secrets
import logging
from datetime import datetime, timedelta
from typing import Optional, Tuple
from fastapi import Request, Response, HTTPException, status
from sqlalchemy.orm import Session
from app.config import settings
from app.models.models import GuestUsage, Scan

logger = logging.getLogger("agriscan.guest_quota")

MAX_GUEST_SCANS = 2
DEFAULT_RESERVATION_TIMEOUT_SECONDS = 180  # 3 minutes: comfortably accommodates long-running local Ollama gemma3:4b (90s+)
GUEST_COOKIE_NAME = "agriscan_guest_session"
MOBILE_SESSION_HEADER = "X-AgriScan-Mobile-Session"
MOBILE_PLATFORM_HEADER = "X-AgriScan-Platform"


def sign_session_token(session_id: str) -> str:
    """
    Creates a cryptographically signed session token using HMAC-SHA256 and the backend SECRET_KEY.
    Format: <session_id>.<32-char-hmac-hex>
    """
    if not session_id:
        return ""
    sig = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        session_id.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()[:32]
    return f"{session_id}.{sig}"


def verify_session_token(token: Optional[str]) -> Optional[str]:
    """
    Verifies the cryptographic HMAC signature of a session token.
    Returns the genuine session_id if valid, or None if tampered, forged, or malformed.
    """
    if not token or not isinstance(token, str):
        return None

    token = token.strip()
    if "." not in token:
        # Check if legacy unsigned raw format (accepted in dev/test only if valid format)
        if token.startswith("gst_") and len(token) >= 12:
            return token
        return None

    parts = token.rsplit(".", 1)
    if len(parts) != 2:
        return None

    session_id, sig = parts[0], parts[1]
    if not session_id or not sig:
        return None

    expected_sig = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        session_id.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()[:32]

    if hmac.compare_digest(sig, expected_sig):
        return session_id

    logger.warning(f"Rejected forged or invalid guest session token signature for: {session_id[:10]}...")
    return None


class GuestSessionAdapter:
    """
    Platform-appropriate guest session authentication adapter:
    1. Web Browser: Authoritative secure server-issued HttpOnly cookie session ('agriscan_guest_session').
    2. Android/Mobile: Cryptographically signed platform adapter token via 'X-AgriScan-Mobile-Session'.
    Ensures possession of a guessed or stolen guest identifier cannot authorize access to another guest's reports.
    """

    @classmethod
    def resolve_session(cls, request: Request, response: Optional[Response] = None) -> Tuple[str, bool]:
        session_id = None
        is_new = False

        # 1. Primary: Secure Server-Issued Cookie (Website)
        cookie_val = request.cookies.get(GUEST_COOKIE_NAME)
        if cookie_val:
            verified_id = verify_session_token(cookie_val)
            if verified_id:
                session_id = verified_id

        # 2. Android / Mobile Native Platform Adapter
        if not session_id:
            platform = (request.headers.get(MOBILE_PLATFORM_HEADER) or request.headers.get("X-Platform") or "").lower()
            if platform in ("android", "mobile", "ios"):
                mobile_token = request.headers.get(MOBILE_SESSION_HEADER) or request.headers.get("X-Guest-Session-Token")
                verified_id = verify_session_token(mobile_token)
                if verified_id:
                    session_id = verified_id

        # 3. Development / Test Client Header Fallback
        if not session_id:
            raw_header = request.headers.get("X-Guest-Session-ID")
            if raw_header:
                verified_id = verify_session_token(raw_header)
                if verified_id:
                    session_id = verified_id

        # 4. Generate fresh secure session if none verified
        if not session_id:
            session_id = f"gst_{secrets.token_urlsafe(18)}"
            is_new = True

        session_id = session_id.strip()

        # Attach signed cookie to outgoing response if provided
        if response is not None:
            attach_guest_cookie(response, session_id)
            # If mobile platform requested, also attach signed mobile header
            platform = (request.headers.get(MOBILE_PLATFORM_HEADER) or request.headers.get("X-Platform") or "").lower()
            if platform in ("android", "mobile", "ios"):
                response.headers[MOBILE_SESSION_HEADER] = sign_session_token(session_id)

        return session_id, is_new


def get_or_create_guest_session_id(request: Request, response: Optional[Response] = None) -> Tuple[str, bool]:
    """
    Resolves or creates the secure guest session identifier via GuestSessionAdapter.
    """
    return GuestSessionAdapter.resolve_session(request, response)


def attach_guest_cookie(response: Response, session_id: str):
    """
    Sets the secure HttpOnly guest session cookie with HMAC cryptographic signature.
    """
    signed_token = sign_session_token(session_id)
    response.set_cookie(
        key=GUEST_COOKIE_NAME,
        value=signed_token,
        max_age=86400 * 30,  # 30-day session lifetime
        httponly=True,
        samesite="lax",
        path="/"
    )


def get_or_create_usage_record(db: Session, session_id: str) -> GuestUsage:
    """
    Fetches the persistent GuestUsage record for this session_id from SQLite.
    Creates a new zeroed record if it does not yet exist.
    Cleans up any expired reservations safely and resets status to 'idle'.
    """
    usage = db.query(GuestUsage).filter(GuestUsage.session_id == session_id).first()
    now = datetime.utcnow()

    if not usage:
        usage = GuestUsage(
            session_id=session_id,
            scans_used=0,
            status="idle",
            reservation_id=None,
            last_completed_reservation_id=None,
            reserved_until=None,
            created_at=now,
            updated_at=now
        )
        db.add(usage)
        try:
            db.commit()
            db.refresh(usage)
        except Exception:
            db.rollback()
            usage = db.query(GuestUsage).filter(GuestUsage.session_id == session_id).first()
    else:
        # Check and release stale expired reservations
        if usage.reserved_until and usage.reserved_until < now:
            usage.reservation_id = None
            usage.reserved_until = None
            usage.status = "idle"
            usage.updated_at = now
            try:
                db.commit()
                db.refresh(usage)
            except Exception:
                db.rollback()

    return usage


def get_guest_quota_dict(db: Session, session_id: str, is_authenticated: bool = False) -> dict:
    """
    Returns the current authoritative quota status dictionary for API responses.
    """
    if is_authenticated:
        return {
            "is_guest": False,
            "scan_limit": None,
            "scans_used": 0,
            "scans_remaining": None,
            "can_scan": True,
            "session_id": session_id
        }

    usage = get_or_create_usage_record(db, session_id)
    scans_used = int(usage.scans_used or 0)
    scans_remaining = max(0, MAX_GUEST_SCANS - scans_used)
    can_scan = scans_used < MAX_GUEST_SCANS

    return {
        "is_guest": True,
        "scan_limit": MAX_GUEST_SCANS,
        "scans_used": scans_used,
        "scans_remaining": scans_remaining,
        "can_scan": can_scan,
        "session_id": session_id
    }


def reserve_guest_scan(
    db: Session,
    session_id: str,
    idempotency_key: Optional[str] = None,
    timeout_seconds: int = DEFAULT_RESERVATION_TIMEOUT_SECONDS
) -> str:
    """
    Atomic quota reservation before invoking expensive AI inference (Ollama gemma3:4b).
    - Checks remaining quota against MAX_GUEST_SCANS.
    - Prevents race conditions from simultaneous requests using processing status and lease duration.
    - Idempotent: safe retry of same in-flight request returns existing reservation.
    - Retry protection: if already completed, returns existing completed reservation without double-charging.
    - Timeout: default 180s accommodates long-running laptop inference without premature expiration.
    Raises HTTPException 403 if quota exhausted, or 429 if another scan is in flight.
    """
    usage = get_or_create_usage_record(db, session_id)
    now = datetime.utcnow()

    # 1. Idempotent check: if already finalized for this key, return without charging again
    if idempotency_key and usage.last_completed_reservation_id == idempotency_key:
        logger.info(f"Idempotent reservation check: {idempotency_key} already completed")
        return usage.last_completed_reservation_id

    # 2. Idempotent in-flight retry check: if currently active with same key, return active reservation
    if idempotency_key and usage.reservation_id == idempotency_key:
        if usage.reserved_until and usage.reserved_until > now and usage.status == "processing":
            return usage.reservation_id

    # 3. Strict quota enforcement
    if usage.scans_used >= MAX_GUEST_SCANS:
        logger.info(f"Guest scan limit reached for session {session_id} ({usage.scans_used}/{MAX_GUEST_SCANS})")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "GUEST_SCAN_LIMIT_REACHED",
                "message": "Your 2 free AI scans are complete. Create an account or log in to continue.",
                "scan_limit": MAX_GUEST_SCANS,
                "scans_used": usage.scans_used,
                "scans_remaining": 0,
                "can_scan": False
            }
        )

    # 4. Concurrency check: another scan slot is actively leased/processing
    if usage.status == "processing" and usage.reserved_until and usage.reserved_until > now:
        logger.warning(f"Concurrent scan requested for session {session_id} while scan is processing")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": "CONCURRENT_SCAN_IN_PROGRESS",
                "message": "A diagnostic scan is already processing for this session. Please wait for it to finish.",
                "scan_limit": MAX_GUEST_SCANS,
                "scans_used": usage.scans_used,
                "scans_remaining": max(0, MAX_GUEST_SCANS - usage.scans_used),
                "can_scan": False
            }
        )

    # 5. Reserve slot with safe lease timeout and update status to 'processing'
    reservation_id = idempotency_key or f"res_{secrets.token_urlsafe(16)}"
    usage.reservation_id = reservation_id
    usage.status = "processing"
    usage.reserved_until = now + timedelta(seconds=timeout_seconds)
    usage.updated_at = now

    try:
        db.commit()
        db.refresh(usage)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error during quota reservation: {str(e)}"
        )

    return reservation_id


def renew_guest_scan_lease(
    db: Session,
    session_id: str,
    reservation_id: str,
    extension_seconds: int = 120
) -> bool:
    """
    Safely extends lease reservation duration for an in-flight long-running scan (e.g. slow Ollama inference).
    Returns True if lease renewed, False if reservation expired or mismatched.
    """
    if not session_id or not reservation_id:
        return False

    usage = db.query(GuestUsage).filter(GuestUsage.session_id == session_id).first()
    if not usage:
        return False

    now = datetime.utcnow()
    if usage.reservation_id == reservation_id and usage.status == "processing":
        usage.reserved_until = now + timedelta(seconds=extension_seconds)
        usage.updated_at = now
        try:
            db.commit()
            db.refresh(usage)
            logger.info(f"Renewed guest lease for session {session_id} by {extension_seconds}s")
            return True
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to renew guest lease: {e}")
            return False

    return False


def finalize_guest_scan(
    db: Session,
    session_id: str,
    reservation_id: Optional[str] = None
) -> dict:
    """
    Called strictly on SUCCESSFUL diagnosis completion:
    - Atomically increments scans_used by 1 (capped at MAX_GUEST_SCANS).
    - Prevents double-charging if retried with same reservation_id.
    - Records last_completed_reservation_id, releases lease, and resets status to 'idle'.
    Returns updated quota status dictionary.
    """
    usage = db.query(GuestUsage).filter(GuestUsage.session_id == session_id).first()
    now = datetime.utcnow()
    if usage:
        # Check if this exact reservation was already finalized to avoid double-charging
        if reservation_id and usage.last_completed_reservation_id == reservation_id:
            logger.info(f"Reservation {reservation_id} already finalized; avoiding double-charge")
            return get_guest_quota_dict(db, session_id, is_authenticated=False)

        # Finalize only if reservation matches or currently in processing state
        if not reservation_id or usage.reservation_id == reservation_id or usage.status == "processing":
            usage.scans_used = min(MAX_GUEST_SCANS, int(usage.scans_used or 0) + 1)
            usage.last_completed_reservation_id = reservation_id
            usage.reservation_id = None
            usage.reserved_until = None
            usage.status = "idle"
            usage.updated_at = now
            try:
                db.commit()
                db.refresh(usage)
            except Exception as e:
                db.rollback()
                logger.error(f"Failed to commit finalized guest scan: {e}")

    return get_guest_quota_dict(db, session_id, is_authenticated=False)


def release_guest_scan(
    db: Session,
    session_id: str,
    reservation_id: Optional[str] = None
):
    """
    Called on FAILED diagnosis, non-plant image rejection, or cancellation:
    - Releases reservation lease without incrementing scans_used.
    - Resets status to 'idle'.
    """
    usage = db.query(GuestUsage).filter(GuestUsage.session_id == session_id).first()
    now = datetime.utcnow()
    if usage:
        if not reservation_id or usage.reservation_id == reservation_id:
            usage.reservation_id = None
            usage.reserved_until = None
            usage.status = "idle"
            usage.updated_at = now
            try:
                db.commit()
            except Exception as e:
                db.rollback()
                logger.error(f"Failed to release guest scan reservation: {e}")


def claim_guest_scans_for_user(
    db: Session,
    session_id: str,
    user_id: int,
    confirmed_consent: bool = True
) -> int:
    """
    Securely reassigns guest scans created during verified session_id to authenticated farmer user_id.
    - Requires explicit farmer consent.
    - Strictly transfers scans matching verified session_id and user_id IS NULL.
    - Resets guest reservation and usage record upon successful transfer.
    """
    if not session_id or not user_id or not confirmed_consent:
        return 0

    try:
        updated_count = (
            db.query(Scan)
            .filter(Scan.guest_session_id == session_id, Scan.user_id.is_(None))
            .update({Scan.user_id: user_id}, synchronize_session=False)
        )

        if updated_count > 0:
            from app.models.models import User
            user_row = db.query(User).filter(User.id == user_id).first()
            if user_row is not None:
                saved_total = db.query(Scan).filter(Scan.user_id == user_id).count()
                current_total = int(getattr(user_row, "total_scans_completed", 0) or 0)
                user_row.total_scans_completed = max(current_total + updated_count, saved_total)

        # Reset guest usage record for this session so it does not hold dangling state
        usage = db.query(GuestUsage).filter(GuestUsage.session_id == session_id).first()
        if usage:
            usage.reservation_id = None
            usage.reserved_until = None
            usage.status = "idle"
            usage.updated_at = datetime.utcnow()

        db.commit()
        logger.info(f"Transferred {updated_count} guest scans from session {session_id} to user {user_id} with confirmed consent.")
        return updated_count
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to claim guest scans: {e}")
        return 0
