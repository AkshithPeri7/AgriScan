from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base, is_postgres

# Attempt PostGIS Geometry import, with fallback if geoalchemy2/postgis is disabled
try:
    from geoalchemy2 import Geometry
    HAS_POSTGIS = True
except ImportError:
    HAS_POSTGIS = False
    Geometry = None

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), default="Farmer")
    phone = Column(String(20), nullable=True)
    email = Column(String(120), nullable=True, unique=True, index=True)
    password_hash = Column(String(255), nullable=True)
    preferred_lang = Column(String(10), default="en")
    birthdate = Column(String(50), nullable=True)
    farm_description = Column(Text, nullable=True)
    primary_crop = Column(String(50), nullable=True)
    state = Column(String(100), nullable=True)
    district = Column(String(100), nullable=True)
    irrigation_type = Column(String(50), nullable=True)
    total_scans_completed = Column(Integer, default=0, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    scans = relationship("Scan", back_populates="user")


class Crop(Base):
    __tablename__ = "crops"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, index=True, nullable=False)
    scientific_name = Column(String(100), nullable=False)
    icon = Column(String(20), default="🌱")
    description = Column(Text, nullable=True)

    diseases = relationship("Disease", back_populates="crop", cascade="all, delete-orphan")


class Disease(Base):
    __tablename__ = "diseases"

    id = Column(Integer, primary_key=True, index=True)
    crop_id = Column(Integer, ForeignKey("crops.id"), nullable=False)
    name = Column(String(150), index=True, nullable=False)
    latin_name = Column(String(150), nullable=False)
    severity_level = Column(String(50), default="Medium")
    symptoms = Column(Text, nullable=True)
    prevention_tip = Column(Text, nullable=True)

    crop = relationship("Crop", back_populates="diseases")
    treatments = relationship("Treatment", back_populates="disease", cascade="all, delete-orphan")


class Treatment(Base):
    __tablename__ = "treatments"

    id = Column(Integer, primary_key=True, index=True)
    disease_id = Column(Integer, ForeignKey("diseases.id"), nullable=False)
    treatment_type = Column(String(20), nullable=False)  # 'organic' or 'chemical'
    step_order = Column(Integer, default=1)
    title = Column(String(150), nullable=False)
    dosage = Column(String(250), nullable=False)
    description = Column(Text, nullable=True)
    precaution = Column(Text, nullable=True)

    disease = relationship("Disease", back_populates="treatments")


class Dealer(Base):
    __tablename__ = "dealers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    dealer_type = Column(String(100), nullable=False)  # 'Raitha Samparka Kendra', 'Krishi Vigyan Kendra', 'Certified Agro-Dealer'
    address = Column(Text, nullable=False)
    district = Column(String(100), index=True, nullable=False)
    state = Column(String(100), default="Karnataka")
    phone = Column(String(50), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)

    # PostGIS geometry column for spatial queries (ST_DWithin, ST_Distance) on PostgreSQL
    # When running on SQLite fallback (no SpatiaLite), lat and lng are used with Haversine distance
    if HAS_POSTGIS and is_postgres():
        geom = Column(Geometry(geometry_type="POINT", srid=4326), nullable=True)


class Scan(Base):
    __tablename__ = "scans"

    id = Column(String(50), primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    guest_session_id = Column(String(64), nullable=True, index=True)
    crop_name = Column(String(50), nullable=False)
    disease_name = Column(String(150), nullable=False)
    latin_name = Column(String(150), nullable=False)
    confidence = Column(Float, nullable=False)
    severity = Column(String(50), nullable=False)
    image_url = Column(String(500), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="scans")


class GuestUsage(Base):
    __tablename__ = "guest_usages"

    session_id = Column(String(64), primary_key=True, index=True)
    scans_used = Column(Integer, default=0, nullable=False)
    status = Column(String(32), default="idle", nullable=False)  # idle | processing | completed
    reservation_id = Column(String(64), nullable=True)
    last_completed_reservation_id = Column(String(64), nullable=True)
    reserved_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
