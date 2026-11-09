from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import User, Scan

router = APIRouter(prefix="/users", tags=["Farmer Authentication & Profile"])

class FarmerLoginRequest(BaseModel):
    name: str = "Farmer"
    phone: Optional[str] = None
    preferred_lang: str = "en"

class FarmerResponse(BaseModel):
    id: int
    name: str
    phone: Optional[str] = None
    preferred_lang: str
    isLoggedIn: bool = True
    scan_count: int = 0
    created_at: Optional[datetime] = None

@router.post("/login", response_model=FarmerResponse)
def login_or_register_farmer(req: FarmerLoginRequest, db: Session = Depends(get_db)):
    """
    Farmer quick-login / profile registration.
    If a farmer with the given phone or name exists, retrieves and updates preferred language.
    Otherwise, creates a new farmer profile in the database.
    """
    clean_name = req.name.strip() or "Farmer"
    clean_phone = req.phone.strip() if req.phone else None

    user = None
    if clean_phone:
        user = db.query(User).filter(User.phone == clean_phone).first()

    if not user and clean_name:
        # Match by name if no phone or phone not found
        user = db.query(User).filter(User.name == clean_name).first()

    if user:
        # Update preferred language
        user.preferred_lang = req.preferred_lang
        db.commit()
        db.refresh(user)
    else:
        # Create new farmer profile
        user = User(
            name=clean_name,
            phone=clean_phone,
            preferred_lang=req.preferred_lang
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    scan_count = db.query(Scan).filter(Scan.user_id == user.id).count()

    return FarmerResponse(
        id=user.id,
        name=user.name,
        phone=user.phone,
        preferred_lang=user.preferred_lang,
        isLoggedIn=True,
        scan_count=scan_count,
        created_at=user.created_at
    )


@router.get("/profile/{user_id}", response_model=FarmerResponse)
def get_farmer_profile(user_id: int, db: Session = Depends(get_db)):
    """
    Retrieves farmer profile and scan history metrics.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farmer profile not found"
        )

    scan_count = db.query(Scan).filter(Scan.user_id == user.id).count()

    return FarmerResponse(
        id=user.id,
        name=user.name,
        phone=user.phone,
        preferred_lang=user.preferred_lang,
        isLoggedIn=True,
        scan_count=scan_count,
        created_at=user.created_at
    )
