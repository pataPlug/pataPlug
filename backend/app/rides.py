"""PataPlug ride-hailing API.

Drivers are separate from marketplace providers. New drivers start pending and
must be approved by an administrator before they can go online or accept rides.
Fare estimates are configurable estimates, not guaranteed quotes.
"""
import math
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, Numeric, String, Text, and_, or_, func, update
from sqlalchemy.orm import Mapped, mapped_column, Session

from app.main import Base, DB, User, me, roles, hashing, token, user_out

router = APIRouter(prefix="/api/rides", tags=["Ride-hailing"])


class DriverProfile(Base):
    __tablename__ = "ride_driver_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(30), default="")
    vehicle_type: Mapped[str] = mapped_column(String(20), default="boda")
    vehicle_make: Mapped[str] = mapped_column(String(100), default="")
    vehicle_model: Mapped[str] = mapped_column(String(100), default="")
    vehicle_color: Mapped[str] = mapped_column(String(50), default="")
    plate_number: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    licence_number: Mapped[str] = mapped_column(String(80), default="")
    county: Mapped[str] = mapped_column(String(100), default="")
    verification_status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    is_online: Mapped[bool] = mapped_column(Boolean, default=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    rating: Mapped[float] = mapped_column(Float, default=5.0)
    completed_rides: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Ride(Base):
    __tablename__ = "rides"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    driver_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    vehicle_type: Mapped[str] = mapped_column(String(20), default="boda")
    pickup_address: Mapped[str] = mapped_column(String(255))
    pickup_latitude: Mapped[float] = mapped_column(Float)
    pickup_longitude: Mapped[float] = mapped_column(Float)
    destination_address: Mapped[str] = mapped_column(String(255))
    destination_latitude: Mapped[float] = mapped_column(Float)
    destination_longitude: Mapped[float] = mapped_column(Float)
    distance_km: Mapped[float] = mapped_column(Float)
    estimated_fare: Mapped[float] = mapped_column(Numeric(12, 2))
    final_fare: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    payment_method: Mapped[str] = mapped_column(String(20), default="cash")
    payment_status: Mapped[str] = mapped_column(String(20), default="unpaid")
    status: Mapped[str] = mapped_column(String(24), default="requested", index=True)
    customer_note: Mapped[str] = mapped_column(Text, default="")
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class DriverRegister(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    phone: str = Field(min_length=7, max_length=30)
    vehicle_type: str
    vehicle_make: str = Field(min_length=1, max_length=100)
    vehicle_model: str = Field(min_length=1, max_length=100)
    vehicle_color: str = Field(min_length=1, max_length=50)
    plate_number: str = Field(min_length=3, max_length=30)
    licence_number: str = Field(min_length=3, max_length=80)
    county: str = Field(min_length=2, max_length=100)


class DriverApply(BaseModel):
    phone: str = Field(min_length=7, max_length=30)
    vehicle_type: str
    vehicle_make: str = Field(min_length=1, max_length=100)
    vehicle_model: str = Field(min_length=1, max_length=100)
    vehicle_color: str = Field(min_length=1, max_length=50)
    plate_number: str = Field(min_length=3, max_length=30)
    licence_number: str = Field(min_length=3, max_length=80)
    county: str = Field(min_length=2, max_length=100)


class RideRequest(BaseModel):
    vehicle_type: str = "boda"
    pickup_address: str = Field(min_length=3, max_length=255)
    pickup_latitude: float = Field(ge=-90, le=90)
    pickup_longitude: float = Field(ge=-180, le=180)
    destination_address: str = Field(min_length=3, max_length=255)
    destination_latitude: float = Field(ge=-90, le=90)
    destination_longitude: float = Field(ge=-180, le=180)
    payment_method: str = "cash"
    customer_note: str = Field(default="", max_length=1000)


class DriverAvailability(BaseModel):
    is_online: bool


class DriverLocation(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class RideStatus(BaseModel):
    status: str
    final_fare: Optional[float] = Field(default=None, ge=0)


VALID_VEHICLES = {"boda", "tuk_tuk", "car", "van"}
# Operator-maintained defaults: review and tune these rates before public launch.
DEFAULT_FARES = {
    "boda": {"base": 50, "per_km": 25, "minimum": 80},
    "tuk_tuk": {"base": 80, "per_km": 35, "minimum": 120},
    "car": {"base": 150, "per_km": 55, "minimum": 250},
    "van": {"base": 250, "per_km": 75, "minimum": 400},
}


def db_session():
    db = DB()
    try:
        yield db
    finally:
        db.close()


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371.0088 * 2 * math.asin(math.sqrt(a))


def fare_for(distance, vehicle):
    rates = DEFAULT_FARES.get(vehicle, DEFAULT_FARES["boda"])
    return round(max(rates["minimum"], rates["base"] + distance * rates["per_km"]), 0)


def driver_public(profile, user):
    return {
        "user_id": user.id, "name": user.name, "phone": profile.phone or user.phone,
        "vehicle_type": profile.vehicle_type, "vehicle_make": profile.vehicle_make,
        "vehicle_model": profile.vehicle_model, "vehicle_color": profile.vehicle_color,
        "plate_number": profile.plate_number, "verification_status": profile.verification_status,
        "is_online": profile.is_online, "latitude": profile.latitude, "longitude": profile.longitude,
        "location_updated_at": profile.location_updated_at.isoformat() if profile.location_updated_at else None,
        "rating": profile.rating if profile.completed_rides > 0 else None, "completed_rides": profile.completed_rides,
        "county": profile.county,
    }


def ride_out(ride, db):
    customer = db.get(User, ride.customer_id)
    driver = db.get(User, ride.driver_id) if ride.driver_id else None
    profile = db.query(DriverProfile).filter_by(user_id=ride.driver_id).first() if driver else None
    return {
        "id": ride.id, "customer_id": ride.customer_id, "customer_name": customer.name if customer else "Customer",
        "driver_id": ride.driver_id, "driver": driver_public(profile, driver) if profile and driver else None,
        "vehicle_type": ride.vehicle_type, "pickup_address": ride.pickup_address,
        "pickup_latitude": ride.pickup_latitude, "pickup_longitude": ride.pickup_longitude,
        "destination_address": ride.destination_address, "destination_latitude": ride.destination_latitude,
        "destination_longitude": ride.destination_longitude, "distance_km": round(ride.distance_km, 2),
        "estimated_fare": float(ride.estimated_fare), "final_fare": float(ride.final_fare) if ride.final_fare is not None else None,
        "payment_method": ride.payment_method, "payment_status": ride.payment_status, "status": ride.status,
        "customer_note": ride.customer_note, "requested_at": ride.requested_at.isoformat(),
        "accepted_at": ride.accepted_at.isoformat() if ride.accepted_at else None,
        "started_at": ride.started_at.isoformat() if ride.started_at else None,
        "completed_at": ride.completed_at.isoformat() if ride.completed_at else None,
    }


@router.post("/drivers/register")
def register_driver(data: DriverRegister, db: Session = Depends(db_session)):
    if data.vehicle_type not in VALID_VEHICLES:
        raise HTTPException(400, "Choose a supported vehicle type")
    email = data.email.lower()
    plate = data.plate_number.strip().upper()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(409, "An account with this email already exists. Sign in and contact support to apply as a driver.")
    if db.query(DriverProfile).filter(func.upper(DriverProfile.plate_number) == plate).first():
        raise HTTPException(409, "This vehicle registration is already in use")
    user = User(name=data.name.strip(), email=email, password_hash=hashing.hash(data.password),
                role="driver", phone=data.phone.strip())
    db.add(user)
    db.flush()
    profile = DriverProfile(user_id=user.id, phone=data.phone.strip(), vehicle_type=data.vehicle_type,
        vehicle_make=data.vehicle_make.strip(), vehicle_model=data.vehicle_model.strip(),
        vehicle_color=data.vehicle_color.strip(), plate_number=plate,
        licence_number=data.licence_number.strip(), county=data.county.strip(),
        verification_status="pending", is_online=False)
    db.add(profile)
    db.commit()
    db.refresh(user)
    return {"access_token": token(user), "user": user_out(user),
            "driver": driver_public(profile, user),
            "message": "Driver application received. Your account must be verified before you can go online."}


@router.post("/drivers/apply")
def apply_as_driver(data: DriverApply, user: User = Depends(me), db: Session = Depends(db_session)):
    if user.role != "customer":
        raise HTTPException(400, "Only a customer account can apply for driver access. Use a separate driver account for other account types.")
    if db.query(DriverProfile).filter_by(user_id=user.id).first():
        raise HTTPException(409, "A driver application already exists for this account")
    if data.vehicle_type not in VALID_VEHICLES:
        raise HTTPException(400, "Choose a supported vehicle type")
    plate = data.plate_number.strip().upper()
    if db.query(DriverProfile).filter(func.upper(DriverProfile.plate_number) == plate).first():
        raise HTTPException(409, "This vehicle registration is already in use")
    user.role = "driver"
    profile = DriverProfile(user_id=user.id, phone=data.phone.strip(), vehicle_type=data.vehicle_type,
        vehicle_make=data.vehicle_make.strip(), vehicle_model=data.vehicle_model.strip(),
        vehicle_color=data.vehicle_color.strip(), plate_number=plate,
        licence_number=data.licence_number.strip(), county=data.county.strip(),
        verification_status="pending", is_online=False)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return {"user": user_out(user), "driver": driver_public(profile, user),
            "message": "Driver application received. Your account must be verified before you can go online."}


@router.get("/drivers/me")
def my_driver_profile(user: User = Depends(roles("driver", "admin")), db: Session = Depends(db_session)):
    profile = db.query(DriverProfile).filter_by(user_id=user.id).first()
    if not profile:
        raise HTTPException(404, "Driver application not found")
    return driver_public(profile, user)


@router.patch("/drivers/availability")
def driver_availability(data: DriverAvailability, user: User = Depends(roles("driver")), db: Session = Depends(db_session)):
    profile = db.query(DriverProfile).filter_by(user_id=user.id).first()
    if not profile:
        raise HTTPException(404, "Driver profile not found")
    if profile.verification_status != "approved":
        raise HTTPException(403, "Your driver account is awaiting verification")
    if data.is_online and (profile.latitude is None or profile.longitude is None):
        raise HTTPException(400, "Share your current location before going online")
    profile.is_online = data.is_online
    db.commit()
    return {"is_online": profile.is_online}


@router.patch("/drivers/location")
def update_driver_location(data: DriverLocation, user: User = Depends(roles("driver")), db: Session = Depends(db_session)):
    profile = db.query(DriverProfile).filter_by(user_id=user.id).first()
    if not profile or profile.verification_status != "approved":
        raise HTTPException(403, "An approved driver account is required")
    profile.latitude, profile.longitude = data.latitude, data.longitude
    profile.location_updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"updated": True, "location_updated_at": profile.location_updated_at.isoformat()}


@router.get("/drivers/nearby")
def nearby_drivers(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180),
                   vehicle_type: str = "boda", radius_km: float = 10,
                   user: User = Depends(me), db: Session = Depends(db_session)):
    if vehicle_type not in VALID_VEHICLES:
        raise HTTPException(400, "Invalid vehicle type")
    profiles = db.query(DriverProfile).join(User, User.id == DriverProfile.user_id).filter(
        DriverProfile.verification_status == "approved", DriverProfile.is_online.is_(True),
        User.active.is_(True), DriverProfile.location_updated_at >= datetime.now(timezone.utc) - timedelta(minutes=2)
    ).all()
    results = []
    for p in profiles:
        if p.vehicle_type != vehicle_type or p.latitude is None or p.longitude is None:
            continue
        distance = haversine_km(lat, lon, p.latitude, p.longitude)
        if distance <= max(1, min(radius_km, 50)):
            u = db.get(User, p.user_id)
            results.append({"user_id": u.id, "vehicle_type": p.vehicle_type, "vehicle_make": p.vehicle_make, "vehicle_model": p.vehicle_model, "vehicle_color": p.vehicle_color, "distance_km": round(distance, 1)})
    return sorted(results, key=lambda x: x["distance_km"])


@router.get("/estimate")
def estimate(pickup_latitude: float = Query(..., ge=-90, le=90),
             pickup_longitude: float = Query(..., ge=-180, le=180),
             destination_latitude: float = Query(..., ge=-90, le=90),
             destination_longitude: float = Query(..., ge=-180, le=180),
             vehicle_type: str = "boda"):
    if vehicle_type not in VALID_VEHICLES:
        raise HTTPException(400, "Invalid vehicle type")
    distance = haversine_km(pickup_latitude, pickup_longitude, destination_latitude, destination_longitude)
    if distance < 0.05:
        raise HTTPException(400, "Pickup and destination are too close")
    return {"distance_km": round(distance, 2), "estimated_fare": fare_for(distance, vehicle_type),
            "currency": "KES", "vehicle_type": vehicle_type, "estimate_only": True}


@router.post("")
def request_ride(data: RideRequest, user: User = Depends(me), db: Session = Depends(db_session)):
    if user.role == "driver":
        raise HTTPException(403, "Driver accounts cannot request customer rides")
    if data.vehicle_type not in VALID_VEHICLES:
        raise HTTPException(400, "Invalid vehicle type")
    if data.payment_method != "cash":
        raise HTTPException(400, "Cash is currently the enabled ride payment method")
    distance = haversine_km(data.pickup_latitude, data.pickup_longitude,
                            data.destination_latitude, data.destination_longitude)
    if distance < 0.05 or distance > 300:
        raise HTTPException(400, "Choose a valid destination within 300 km")
    ride = Ride(customer_id=user.id, vehicle_type=data.vehicle_type,
        pickup_address=data.pickup_address.strip(), pickup_latitude=data.pickup_latitude,
        pickup_longitude=data.pickup_longitude, destination_address=data.destination_address.strip(),
        destination_latitude=data.destination_latitude, destination_longitude=data.destination_longitude,
        distance_km=distance, estimated_fare=fare_for(distance, data.vehicle_type),
        payment_method=data.payment_method, customer_note=data.customer_note.strip())
    db.add(ride)
    db.commit()
    db.refresh(ride)
    return ride_out(ride, db)


@router.get("/mine")
def my_rides(user: User = Depends(me), db: Session = Depends(db_session)):
    rows = db.query(Ride).filter(or_(Ride.customer_id == user.id, Ride.driver_id == user.id))        .order_by(Ride.requested_at.desc()).limit(100).all()
    return [ride_out(r, db) for r in rows]


@router.get("/available")
def available_rides(user: User = Depends(roles("driver")), db: Session = Depends(db_session)):
    profile = db.query(DriverProfile).filter_by(user_id=user.id).first()
    if not profile or profile.verification_status != "approved" or not profile.is_online:
        raise HTTPException(403, "An approved driver who is online is required")
    if profile.latitude is None or profile.longitude is None:
        raise HTTPException(400, "Update your location first")
    if not profile.location_updated_at or profile.location_updated_at < datetime.now(timezone.utc) - timedelta(minutes=2):
        raise HTTPException(409, "Your location is stale. Keep location sharing enabled to receive rides.")
    active_trip = db.query(Ride).filter(Ride.driver_id == user.id, Ride.status.in_(("accepted", "arriving", "in_progress"))).first()
    if active_trip:
        return []
    rows = db.query(Ride).filter(Ride.status == "requested", Ride.driver_id.is_(None),
                                 Ride.vehicle_type == profile.vehicle_type).order_by(Ride.requested_at.asc()).limit(100).all()
    output = []
    for ride in rows:
        km = haversine_km(profile.latitude, profile.longitude, ride.pickup_latitude, ride.pickup_longitude)
        if km <= 15:
            item = ride_out(ride, db)
            item["driver_distance_km"] = round(km, 1)
            output.append(item)
    return sorted(output, key=lambda x: x["driver_distance_km"])


@router.post("/{ride_id}/accept")
def accept_ride(ride_id: int, user: User = Depends(roles("driver")), db: Session = Depends(db_session)):
    profile = db.query(DriverProfile).filter_by(user_id=user.id).first()
    if not profile or profile.verification_status != "approved" or not profile.is_online:
        raise HTTPException(403, "Your approved driver account must be online")
    if not profile.location_updated_at or profile.location_updated_at < datetime.now(timezone.utc) - timedelta(minutes=2):
        raise HTTPException(409, "Your location is stale. Refresh your GPS before accepting a ride.")
    ride = db.query(Ride).filter_by(id=ride_id).with_for_update().first()
    if not ride or ride.status != "requested" or ride.driver_id is not None:
        raise HTTPException(409, "This ride is no longer available")
    active_trip = db.query(Ride).filter(Ride.driver_id == user.id, Ride.status.in_(("accepted", "arriving", "in_progress"))).first()
    if active_trip:
        raise HTTPException(409, "Complete your current trip before accepting another ride")
    if ride.vehicle_type != profile.vehicle_type:
        raise HTTPException(400, "This ride requires a different vehicle type")
    distance = haversine_km(profile.latitude or 0, profile.longitude or 0,
                             ride.pickup_latitude, ride.pickup_longitude)
    if distance > 15:
        raise HTTPException(400, "This ride is outside your 15 km pickup radius")
    ride.driver_id = user.id
    ride.status = "accepted"
    ride.accepted_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ride)
    return ride_out(ride, db)


@router.patch("/{ride_id}/status")
def update_ride_status(ride_id: int, data: RideStatus, user: User = Depends(me), db: Session = Depends(db_session)):
    ride = db.get(Ride, ride_id)
    if not ride:
        raise HTTPException(404, "Ride not found")
    if user.id not in (ride.customer_id, ride.driver_id) and user.role != "admin":
        raise HTTPException(404, "Ride not found")
    allowed = {"arriving", "in_progress", "completed", "cancelled"}
    if data.status not in allowed:
        raise HTTPException(400, "Invalid ride status")
    now = datetime.now(timezone.utc)
    if data.status == "cancelled":
        if user.id != ride.customer_id or ride.status not in ("requested", "accepted", "arriving"):
            raise HTTPException(403, "Only the customer can cancel before the trip starts")
        ride.status = "cancelled"
        ride.cancelled_at = now
    elif data.status == "arriving":
        if user.id != ride.driver_id or ride.status != "accepted":
            raise HTTPException(403, "Only the assigned driver can mark arrival")
        ride.status = "arriving"
    elif data.status == "in_progress":
        if user.id != ride.driver_id or ride.status not in ("accepted", "arriving"):
            raise HTTPException(403, "Only the assigned driver can start this trip")
        ride.status = "in_progress"
        ride.started_at = now
    elif data.status == "completed":
        if user.id != ride.driver_id or ride.status != "in_progress":
            raise HTTPException(403, "Only the assigned driver can complete an active trip")
        ride.status = "completed"
        ride.completed_at = now
        ride.final_fare = data.final_fare if data.final_fare is not None else ride.estimated_fare
        ride.payment_status = "awaiting_cash" if ride.payment_method == "cash" else "unpaid"
        profile = db.query(DriverProfile).filter_by(user_id=user.id).first()
        if profile:
            profile.completed_rides += 1
    db.commit()
    db.refresh(ride)
    return ride_out(ride, db)


@router.post("/{ride_id}/cash-collected")
def confirm_cash_collected(ride_id: int, user: User = Depends(roles("driver")), db: Session = Depends(db_session)):
    ride = db.get(Ride, ride_id)
    if not ride or ride.driver_id != user.id:
        raise HTTPException(404, "Ride not found")
    if ride.status != "completed" or ride.payment_method != "cash":
        raise HTTPException(400, "Cash can only be confirmed for a completed cash ride")
    if ride.payment_status == "paid":
        return {"id": ride.id, "payment_status": "paid"}
    ride.payment_status = "paid"
    db.commit()
    return {"id": ride.id, "payment_status": ride.payment_status}


@router.get("/drivers/earnings")
def driver_earnings(user: User = Depends(roles("driver")), db: Session = Depends(db_session)):
    rows = db.query(Ride).filter(Ride.driver_id == user.id, Ride.status == "completed",
                                 Ride.payment_method == "cash", Ride.payment_status == "paid").order_by(
                                     Ride.completed_at.desc()).limit(100).all()
    total = sum(float(r.final_fare or r.estimated_fare) for r in rows)
    return {"total_earnings_kes": round(total, 2), "paid_rides": len(rows),
            "recent": [{"ride_id": r.id, "amount": float(r.final_fare or r.estimated_fare),
                        "completed_at": r.completed_at.isoformat() if r.completed_at else None}
                       for r in rows[:20]]}


@router.get("/admin/drivers")
def admin_drivers(user: User = Depends(roles("admin")), db: Session = Depends(db_session)):
    rows = db.query(DriverProfile).order_by(DriverProfile.created_at.desc()).all()
    return [{**driver_public(p, db.get(User, p.user_id)), "licence_number": p.licence_number} for p in rows]


@router.patch("/admin/drivers/{driver_id}/verification")
def verify_driver(driver_id: int, status: str = Query(..., pattern="^(approved|rejected|pending)$"),
                  user: User = Depends(roles("admin")), db: Session = Depends(db_session)):
    profile = db.query(DriverProfile).filter_by(user_id=driver_id).first()
    if not profile:
        raise HTTPException(404, "Driver application not found")
    profile.verification_status = status
    if status != "approved":
        profile.is_online = False
    db.commit()
    return driver_public(profile, db.get(User, driver_id))
