from typing import Optional
from fastapi import APIRouter, Depends, Request, Response, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app.security import security_bearer, get_optional_user_id, require_current_user_id
from app.schemas.schemas import GuestQuotaResponse, GuestClaimRequest, GuestClaimResponse
from app.services.guest_quota_service import (
    get_or_create_guest_session_id,
    get_guest_quota_dict,
    claim_guest_scans_for_user,
    GUEST_COOKIE_NAME
)

router = APIRouter(prefix="/guest", tags=["Guest Scan Quota"])


@router.get("/quota", response_model=GuestQuotaResponse)
def get_guest_quota(
    request: Request,
    response: Response,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: Session = Depends(get_db)
):
    """
    Returns current authoritative guest scan quota status.
    If client is an authenticated farmer, is_guest=False and can_scan=True.
    If anonymous guest, extracts or creates server-side session_id, sets HttpOnly cookie,
    and returns remaining scan quota.
    """
    auth_user_id = get_optional_user_id(credentials)
    session_id, _ = get_or_create_guest_session_id(request, response)

    if auth_user_id is not None:
        return GuestQuotaResponse(
            is_guest=False,
            scan_limit=None,
            scans_used=0,
            scans_remaining=None,
            can_scan=True,
            session_id=session_id
        )

    quota_data = get_guest_quota_dict(db, session_id, is_authenticated=False)
    return GuestQuotaResponse(**quota_data)


@router.post("/claim", response_model=GuestClaimResponse)
def claim_guest_scans(
    request: Request,
    req: Optional[GuestClaimRequest] = None,
    user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db)
):
    """
    Securely transfers guest diagnosis reports from current verified guest session to authenticated farmer:
    - Derives target farmer identity strictly from authenticated backend session (require_current_user_id).
    - Requires explicit farmer consent (confirm_consent=True).
    - Verifies session ownership: ensures claimed scans match caller's verified active session.
    - Prevents guessing/spoofing of other guests' session identifiers.
    """
    if req is not None and not req.confirm_consent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Farmer consent is required to transfer guest diagnosis reports."
        )

    # Derive active guest session strictly from verified session adapter
    verified_session_id, _ = get_or_create_guest_session_id(request)

    # If client passed an explicit session ID, verify it matches caller's active session
    if req and req.guest_session_id:
        claimed_id = req.guest_session_id.strip()
        if claimed_id != verified_session_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Session mismatch: You can only claim diagnosis reports from your own active guest session."
            )

    count = claim_guest_scans_for_user(
        db,
        session_id=verified_session_id,
        user_id=user_id,
        confirmed_consent=True
    )
    return GuestClaimResponse(
        claimed_scans=count,
        message=f"Successfully transferred {count} guest diagnostic scans to your account."
    )
