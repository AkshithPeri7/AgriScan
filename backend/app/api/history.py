import json
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException, status, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Scan
from app.schemas.schemas import ScanHistoryItem
from app.security import security_bearer, get_optional_user_id, require_current_user_id
from app.services.guest_quota_service import get_or_create_guest_session_id

router = APIRouter(tags=["Scan History"])

from app.services.treatment_localizer import (
    CROP_NAMES_TRANSLATION,
    HEALTHY_DISEASE_NAMES,
    HEALTHY_LATIN_NAMES,
    DISEASE_LOCALIZED_DATA,
    SEVERITY_LABEL_TRANSLATIONS,
    localize_diagnosis_result
)

# In-memory fast cache for localized scan items: (scan_id, lang) -> dict
_HISTORY_ITEM_CACHE: Dict[tuple, Dict[str, Any]] = {}

def extract_safe_diagnosis_data(notes_str: Optional[str]) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
    """
    Safely parses stored notes into a structured dictionary and extracts
    a clean, human-readable summary observation without raw JSON strings.
    Supports legacy plain-text notes, modern DiagnoseResponse JSON, and double-serialized payloads.
    """
    if not notes_str or not notes_str.strip():
        return None, None

    clean = notes_str.strip()
    if not (clean.startswith("{") and clean.endswith("}")):
        # Legacy plain-text notes (e.g. "Identified with 95% confidence...")
        return None, clean

    try:
        parsed = json.loads(clean)
        # Handle accidental double-serialization
        if isinstance(parsed, str) and parsed.strip().startswith("{"):
            parsed = json.loads(parsed)

        if not isinstance(parsed, dict):
            return None, clean

        # Extract a short, human-readable observation summary
        summary = None
        obs = parsed.get("image_observations")
        if isinstance(obs, list) and len(obs) > 0:
            first_obs = str(obs[0]).strip()
            # If there's a second observation sentence, combine up to ~160 chars
            if len(obs) > 1 and len(first_obs) < 80:
                summary = f"{first_obs}. {str(obs[1]).strip()}"
            else:
                summary = first_obs
        elif isinstance(obs, str) and obs.strip():
            summary = obs.strip()

        if not summary:
            pathology = parsed.get("pathology_assessment")
            if isinstance(pathology, dict):
                summary = pathology.get("severity_evidence") or pathology.get("suspected_condition")

        if not summary:
            summary = parsed.get("prevention_tip") or parsed.get("disease_name")

        return parsed, summary
    except Exception:
        # Fallback gracefully without throwing
        return None, "Diagnosis details recorded."

def normalize_scan_record(s: Scan, lang: str = "en") -> ScanHistoryItem:
    """
    Normalizes a database Scan entity into a clean ScanHistoryItem
    with zero raw JSON leaked into user-facing note fields.
    """
    diag_data, clean_summary = extract_safe_diagnosis_data(s.notes)

    # Determine visual severity score, grade, and label
    vis_score = None
    vis_grade = None
    vis_label = None
    scan_target = "leaf"

    if diag_data:
        scan_target = diag_data.get("scan_target") or ("soil" if "soil" in s.crop_name.lower() or "soil" in s.disease_name.lower() else "leaf")
        vis_score = diag_data.get("visual_severity_score")
        vis_grade = diag_data.get("visual_severity_grade")
        vis_label = diag_data.get("visual_severity_label")
        if not vis_grade and "pathology_assessment" in diag_data:
            pa = diag_data["pathology_assessment"]
            vis_score = vis_score or pa.get("severity_score")
            vis_grade = vis_grade or pa.get("severity_grade")
            vis_label = vis_label or pa.get("severity_label")
    else:
        # Legacy fallback severity grade
        if "soil" in s.crop_name.lower() or "soil" in s.disease_name.lower():
            scan_target = "soil"
        is_healthy = s.severity == "Healthy" or "healthy" in s.disease_name.lower()
        vis_score = 0 if is_healthy else (3 if s.severity == "High" else 2)
        vis_grade = "0/4" if is_healthy else (3 if s.severity == "High" else "2/4")
        vis_label = "No obvious visible damage" if is_healthy else ("Extensive visible damage" if s.severity == "High" else "Moderate visible damage")

    created_iso = s.created_at.isoformat() if hasattr(s.created_at, "isoformat") else str(s.created_at)

    item = ScanHistoryItem(
        id=s.id,
        user_id=s.user_id,
        crop_name=s.crop_name,
        disease_name=s.disease_name,
        latin_name=s.latin_name,
        confidence=s.confidence if (s.confidence and s.confidence > 0) else None,
        severity=s.severity,
        visual_severity_score=vis_score,
        visual_severity_grade=vis_grade,
        visual_severity_label=vis_label,
        image_url=s.image_url,
        notes=clean_summary,
        summary_observation=clean_summary,
        created_at=created_iso,
        scan_target=scan_target,
        status="success",
        diagnosis_data=diag_data
    )

    return localize_scan_item(item, lang or "en")

def localize_scan_item(item: ScanHistoryItem, lang: str) -> ScanHistoryItem:
    if not lang or lang.lower() == "en":
        return item
    code = lang.lower()
    crop = item.crop_name
    localized_crop = CROP_NAMES_TRANSLATION.get(crop, {}).get(code, crop)
    item.crop_name = localized_crop

    # Localize visual severity label
    vis_grade = str(item.visual_severity_grade or "")
    for g_key in ["0/4", "1/4", "2/4", "3/4", "4/4"]:
        if g_key in vis_grade or g_key in str(item.visual_severity_label or ""):
            item.visual_severity_label = SEVERITY_LABEL_TRANSLATIONS.get(g_key, {}).get(code, item.visual_severity_label)
            break
    if item.scan_target == "soil":
        item.visual_severity_label = SEVERITY_LABEL_TRANSLATIONS.get("soil_check", {}).get(code, item.visual_severity_label)

    # Localize full diagnosis_data if present
    if item.diagnosis_data and isinstance(item.diagnosis_data, dict):
        try:
            localized_diag = localize_diagnosis_result(dict(item.diagnosis_data), lang=code)
            item.diagnosis_data = localized_diag
            if localized_diag.get("disease_name"):
                item.disease_name = localized_diag["disease_name"]
            if localized_diag.get("latin_name"):
                item.latin_name = localized_diag["latin_name"]
            if localized_diag.get("visual_severity_label"):
                item.visual_severity_label = localized_diag["visual_severity_label"]

            # Extract localized summary observation
            obs = localized_diag.get("image_observations")
            if isinstance(obs, list) and len(obs) > 0:
                item.summary_observation = str(obs[0])
                item.notes = str(obs[0])
            elif localized_diag.get("provisional_notes"):
                item.summary_observation = str(localized_diag["provisional_notes"])
                item.notes = str(localized_diag["provisional_notes"])
        except Exception:
            pass
    else:
        # Fallback if no diagnosis_data
        if item.severity == "Healthy":
            tmpl = HEALTHY_DISEASE_NAMES.get(code, HEALTHY_DISEASE_NAMES["en"])
            item.disease_name = tmpl.replace("{crop}", localized_crop)
            item.latin_name = HEALTHY_LATIN_NAMES.get(code, HEALTHY_LATIN_NAMES["en"])
        else:
            data_crop = DISEASE_LOCALIZED_DATA.get(crop, {})
            if "disease_name" in data_crop and code in data_crop["disease_name"]:
                item.disease_name = data_crop["disease_name"][code]
    return item

@router.get("/history", response_model=List[ScanHistoryItem])
def get_user_scan_history(
    user_id: Optional[int] = Query(None, description="Optional user ID (ignored if token provided)"),
    lang: Optional[str] = Query("en", description="User language code"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: Session = Depends(get_db)
):
    """
    Returns private past crop scans for the authenticated farmer.
    Strict account isolation:
    - If authenticated, returns ONLY scans belonging to that farmer.
    - If unauthenticated / guest, returns empty list (guests maintain session-scoped scans in browser).
    - Never leaks other farmers' scans, unowned legacy scans, or mock data to newly created accounts.
    """
    auth_user_id = get_optional_user_id(credentials)

    # If unauthenticated, do not return registered users' scans
    if auth_user_id is None:
        if user_id is not None:
            # Query parameter provided without valid token - reject cross-account probe
            return []
        return []

    # Authenticated farmer: strictly filter by verified token identity
    db_scans = (
        db.query(Scan)
        .filter(Scan.user_id == auth_user_id)
        .order_by(Scan.created_at.desc())
        .all()
    )

    return [normalize_scan_record(s, lang or "en") for s in db_scans]

@router.get("/history/{scan_id}", response_model=ScanHistoryItem)
def get_single_scan_report(
    scan_id: str,
    request: Request,
    lang: Optional[str] = Query("en", description="Language code"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
    db: Session = Depends(get_db)
):
    """
    Retrieves full details for a specific diagnosis report with strict authorization check.
    Returns 404 if not found, or 403 Forbidden if owned by another farmer or another guest.
    """
    auth_user_id = get_optional_user_id(credentials)
    verified_guest_session_id, _ = get_or_create_guest_session_id(request)

    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diagnosis report '{scan_id}' not found."
        )

    # Protect private report access
    if scan.user_id is not None:
        if auth_user_id is None or auth_user_id != scan.user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden: You do not have permission to access this private diagnosis report."
            )
    else:
        # Scan is an unassigned guest scan: strictly verify caller's authenticated guest session
        if not verified_guest_session_id or scan.guest_session_id != verified_guest_session_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden: You do not have permission to access this diagnosis report."
            )

    return normalize_scan_record(scan, lang or "en")

@router.delete("/history/{scan_id}")
def delete_scan_report(
    scan_id: str,
    auth_user_id: int = Depends(require_current_user_id),
    db: Session = Depends(get_db)
):
    """
    Deletes a scan report owned by the authenticated farmer.
    Enforces that only the genuine owner can delete their report.
    """
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Diagnosis report '{scan_id}' not found."
        )

    if scan.user_id != auth_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You cannot delete another farmer's diagnosis report."
        )

    db.delete(scan)
    db.commit()

    return {"status": "deleted", "scan_id": scan_id}

