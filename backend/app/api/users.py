import re
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from app.database import get_db
from app.models.models import User, Scan
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
    verify_access_token,
    security_bearer,
    get_optional_user_id as get_current_user_id
)

router = APIRouter(prefix="/users", tags=["Farmer Authentication & Profile"])

class FarmerSignupRequest(BaseModel):
    name: str = Field("", description="Farmer Full Name")
    phone: str = Field("", description="10-digit Mobile Number")
    password: str = Field("", description="Account Password")
    email: Optional[str] = Field(None, description="Optional Email Address")
    preferred_lang: str = "en"
    # Backward compatibility optional parameters (never mandatory)
    crop: Optional[str] = None
    region: Optional[str] = None

class FarmerLoginRequest(BaseModel):
    identifier: Optional[str] = Field(None, description="Farmer Name, Mobile Number, or Email")
    name: Optional[str] = None
    phone: Optional[str] = None
    password: str = Field(..., min_length=1, description="Account Password")
    preferred_lang: Optional[str] = "en"

class FarmerProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    birthdate: Optional[str] = None
    farm_description: Optional[str] = None
    primary_crop: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    irrigation_type: Optional[str] = None
    preferred_lang: Optional[str] = None

class FarmerChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, description="Current password")
    new_password: str = Field(..., min_length=4, description="New password")

class FarmerResponse(BaseModel):
    id: int
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    preferred_lang: str
    birthdate: Optional[str] = None
    farm_description: Optional[str] = None
    primary_crop: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    irrigation_type: Optional[str] = None
    isLoggedIn: bool = True
    scan_count: int = 0
    access_token: Optional[str] = None
    created_at: Optional[datetime] = None


@router.post("/signup", response_model=FarmerResponse, status_code=status.HTTP_201_CREATED)
def signup_farmer(req: FarmerSignupRequest, db: Session = Depends(get_db)):
    """
    Register a new farmer account with Name, Mobile Number, Password, and optional Email.
    """
    clean_name = req.name.strip()
    clean_phone = req.phone.strip()
    clean_digits = "".join(ch for ch in clean_phone if ch.isdigit())

    if len(clean_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Farmer name must be at least 2 characters long."
        )

    if len(clean_digits) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid 10-digit mobile number."
        )

    normalized_phone = clean_digits[-10:]

    if not req.password or len(req.password) < 4:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 4 characters long."
        )

    clean_email = None
    if req.email and req.email.strip():
        clean_email = req.email.strip().lower()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", clean_email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please enter a valid email address."
            )
        existing_email = db.query(User).filter(func.lower(User.email) == clean_email).first()
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An account with this email address already exists. Please log in instead."
            )

    # Check for existing account by mobile number
    existing_user = db.query(User).filter(
        (User.phone == clean_phone) |
        (User.phone == normalized_phone) |
        (User.phone.like(f"%{normalized_phone}%"))
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This mobile number is already registered. Please log in instead."
        )

    new_user = User(
        name=clean_name,
        phone=normalized_phone,
        email=clean_email,
        password_hash=hash_password(req.password),
        preferred_lang=req.preferred_lang or "en"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token(new_user.id)

    return FarmerResponse(
        id=new_user.id,
        name=new_user.name,
        phone=new_user.phone,
        email=new_user.email,
        preferred_lang=new_user.preferred_lang,
        birthdate=new_user.birthdate,
        farm_description=new_user.farm_description,
        primary_crop=new_user.primary_crop,
        state=new_user.state,
        district=new_user.district,
        irrigation_type=new_user.irrigation_type,
        isLoggedIn=True,
        scan_count=0,
        access_token=token,
        created_at=new_user.created_at
    )


@router.post("/login", response_model=FarmerResponse)
def login_farmer(req: FarmerLoginRequest, db: Session = Depends(get_db)):
    """
    Authenticate farmer with Name, Mobile Number, or Email and Password.
    Validates credentials and returns authenticated profile.
    """
    login_id = (req.identifier or req.phone or req.name or "").strip()
    if not login_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter your Farmer Name, Mobile Number, or Email."
        )

    clean_digits = "".join(ch for ch in login_id if ch.isdigit())
    last_10_digits = clean_digits[-10:] if len(clean_digits) >= 10 else None

    # Search by mobile number, email, or name
    conditions = [
        func.lower(User.name) == login_id.lower(),
        User.phone == login_id
    ]
    if hasattr(User, "email"):
        conditions.append(func.lower(User.email) == login_id.lower())
    if last_10_digits:
        conditions.append(User.phone.like(f"%{last_10_digits}%"))

    candidates = db.query(User).filter(or_(*conditions)).all()

    if not candidates:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No account found with this Name or Mobile Number. Please sign up first."
        )

    # Find candidate whose password matches
    user = None
    for candidate in candidates:
        if candidate.password_hash and verify_password(req.password, candidate.password_hash):
            user = candidate
            break
        elif not candidate.password_hash:
            # First login for pre-seeded account: initialize password hash
            candidate.password_hash = hash_password(req.password)
            db.commit()
            db.refresh(candidate)
            user = candidate
            break

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password. Please verify your credentials and try again."
        )

    # Update preferred language if provided
    if req.preferred_lang and req.preferred_lang != user.preferred_lang:
        user.preferred_lang = req.preferred_lang
        db.commit()
        db.refresh(user)

    scan_count = db.query(Scan).filter(Scan.user_id == user.id).count()
    token = create_access_token(user.id)

    return FarmerResponse(
        id=user.id,
        name=user.name,
        phone=user.phone,
        email=user.email,
        preferred_lang=user.preferred_lang,
        birthdate=user.birthdate,
        farm_description=user.farm_description,
        primary_crop=user.primary_crop,
        state=user.state,
        district=user.district,
        irrigation_type=user.irrigation_type,
        isLoggedIn=True,
        scan_count=scan_count,
        access_token=token,
        created_at=user.created_at
    )


@router.get("/profile/{user_id}", response_model=FarmerResponse)
def get_farmer_profile(
    user_id: int,
    auth_user_id: Optional[int] = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """
    Retrieves farmer profile and scan history metrics.
    Enforces authorization check if token is provided.
    """
    if auth_user_id is not None and auth_user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You cannot access another farmer's profile."
        )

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
        email=user.email,
        preferred_lang=user.preferred_lang,
        birthdate=user.birthdate,
        farm_description=user.farm_description,
        primary_crop=user.primary_crop,
        state=user.state,
        district=user.district,
        irrigation_type=user.irrigation_type,
        isLoggedIn=True,
        scan_count=scan_count,
        created_at=user.created_at
    )


@router.put("/profile/{user_id}", response_model=FarmerResponse)
def update_farmer_profile(
    user_id: int,
    req: FarmerProfileUpdateRequest,
    auth_user_id: Optional[int] = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """
    Updates farmer details including name, phone, email, birthdate, farm description,
    primary crop, location, irrigation, and language.
    Enforces authorization check if token is provided.
    """
    if auth_user_id is not None and auth_user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You cannot modify another farmer's profile."
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farmer profile not found"
        )

    if req.name is not None and req.name.strip():
        user.name = req.name.strip()
    if req.phone is not None:
        clean_digits = "".join(ch for ch in req.phone if ch.isdigit())
        user.phone = clean_digits[-10:] if len(clean_digits) >= 10 else req.phone.strip()
    if req.email is not None:
        clean_email = req.email.strip().lower() if req.email.strip() else None
        if clean_email:
            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", clean_email):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Please enter a valid email address."
                )
            existing_email = db.query(User).filter(
                (func.lower(User.email) == clean_email) & (User.id != user_id)
            ).first()
            if existing_email:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="An account with this email address already exists."
                )
        user.email = clean_email
    if req.birthdate is not None:
        user.birthdate = req.birthdate.strip()
    if req.farm_description is not None:
        user.farm_description = req.farm_description.strip()
    if req.primary_crop is not None:
        user.primary_crop = req.primary_crop.strip()
    if req.state is not None:
        user.state = req.state.strip()
    if req.district is not None:
        user.district = req.district.strip()
    if req.irrigation_type is not None:
        user.irrigation_type = req.irrigation_type.strip()
    if req.preferred_lang is not None and req.preferred_lang.strip():
        user.preferred_lang = req.preferred_lang.strip()

    db.commit()
    db.refresh(user)

    scan_count = db.query(Scan).filter(Scan.user_id == user.id).count()

    return FarmerResponse(
        id=user.id,
        name=user.name,
        phone=user.phone,
        email=user.email,
        preferred_lang=user.preferred_lang,
        birthdate=user.birthdate,
        farm_description=user.farm_description,
        primary_crop=user.primary_crop,
        state=user.state,
        district=user.district,
        irrigation_type=user.irrigation_type,
        isLoggedIn=True,
        scan_count=scan_count,
        created_at=user.created_at
    )


@router.post("/change-password/{user_id}")
def change_farmer_password(
    user_id: int,
    req: FarmerChangePasswordRequest,
    auth_user_id: Optional[int] = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    """
    Verifies current password and updates to a new password.
    Enforces authorization check: requires authenticated session and forbids cross-user tampering.
    """
    if auth_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to change password. Please log in."
        )

    if auth_user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You cannot change another farmer's password."
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farmer profile not found"
        )

    if not user.password_hash or not verify_password(req.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect. Please try again."
        )

    if not req.new_password or len(req.new_password) < 4:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 4 characters long."
        )

    user.password_hash = hash_password(req.new_password)
    db.commit()

    return {"success": True, "message": "Password updated successfully."}
