import json
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_user

router = APIRouter(tags=["platform workflows"])

class DeliveryCreate(BaseModel):
    sender_name: str = Field(min_length=2, max_length=120)
    sender_phone: str = Field(min_length=7, max_length=24)
    recipient_name: str = Field(min_length=2, max_length=120)
    recipient_phone: str = Field(min_length=7, max_length=24)
    pickup_address: str = Field(min_length=4, max_length=500)
    delivery_address: str = Field(min_length=4, max_length=500)
    parcel_type: str = Field(min_length=2, max_length=80)
    instructions: str | None = Field(default=None, max_length=2000)

class RideCreate(BaseModel):
    pickup: str = Field(min_length=4, max_length=500)
    destination: str = Field(min_length=4, max_length=500)
    vehicle_type: str = Field(pattern="^(taxi|boda|tuk_tuk|car_hire)$")

class RequestCreate(BaseModel):
    service_key: str = Field(pattern="^(pfix|pstay|pbook|pevents|phome|pwork|plearn|ptravel|phealth|pchat)$")
    title: str = Field(min_length=3, max_length=180)
    description: str | None = Field(default=None, max_length=4000)
    metadata: dict = Field(default_factory=dict)

class NenvaTaskCreate(BaseModel):
    prompt: str = Field(min_length=3, max_length=4000)

def user_id(user):
    return str(user["id"])

@router.post("/psend/shipments", status_code=201)
def create_shipment(payload: DeliveryCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    row = db.execute(text("""
      insert into public.deliveries(customer_id,sender_name,sender_phone,recipient_name,recipient_phone,pickup_address,delivery_address,parcel_type,instructions)
      values(:uid,:sender,:sender_phone,:recipient,:recipient_phone,:pickup,:delivery,:kind,:instructions)
      returning id,tracking_code,status,created_at
    """), {"uid":user_id(user),"sender":payload.sender_name,"sender_phone":payload.sender_phone,"recipient":payload.recipient_name,"recipient_phone":payload.recipient_phone,"pickup":payload.pickup_address,"delivery":payload.delivery_address,"kind":payload.parcel_type,"instructions":payload.instructions}).mappings().one()
    db.commit()
    return dict(row)

@router.get("/psend/shipments")
def list_shipments(limit: int = Query(50, ge=1, le=100), db: Session = Depends(get_db), user=Depends(get_current_user)):
    rows=db.execute(text("select id,tracking_code,sender_name,recipient_name,pickup_address,delivery_address,parcel_type,status,created_at from public.deliveries where customer_id=:uid order by created_at desc limit :limit"),{"uid":user_id(user),"limit":limit}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.get("/psend/track/{tracking_code}")
def track_shipment(tracking_code: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    row=db.execute(text("select tracking_code,status,pickup_address,delivery_address,created_at from public.deliveries where tracking_code=:code and customer_id=:uid"),{"code":tracking_code,"uid":user_id(user)}).mappings().first()
    if not row: raise HTTPException(404,"Shipment not found")
    return dict(row)

@router.post("/pdrive/rides", status_code=201)
def request_ride(payload: RideCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    row=db.execute(text("insert into public.rides(customer_id,pickup,destination,vehicle_type) values(:uid,:pickup,:destination,:vehicle) returning id,pickup,destination,vehicle_type,status,created_at"),{"uid":user_id(user),"pickup":payload.pickup,"destination":payload.destination,"vehicle":payload.vehicle_type}).mappings().one()
    db.commit()
    return dict(row)

@router.get("/pdrive/rides")
def my_rides(db: Session=Depends(get_db), user=Depends(get_current_user)):
    rows=db.execute(text("select id,pickup,destination,vehicle_type,status,fare_estimate_kes,created_at from public.rides where customer_id=:uid order by created_at desc limit 50"),{"uid":user_id(user)}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.post("/requests", status_code=201)
def create_service_request(payload: RequestCreate, db: Session=Depends(get_db), user=Depends(get_current_user)):
    row=db.execute(text("insert into public.service_requests(customer_id,service_key,title,description,metadata) values(:uid,:key,:title,:description,cast(:metadata as jsonb)) returning id,service_key,title,description,status,metadata,created_at"),{"uid":user_id(user),"key":payload.service_key,"title":payload.title,"description":payload.description,"metadata":json.dumps(payload.metadata)}).mappings().one()
    db.commit()
    return dict(row)

@router.get("/requests")
def my_service_requests(limit: int=Query(50,ge=1,le=100), db: Session=Depends(get_db), user=Depends(get_current_user)):
    rows=db.execute(text("select id,service_key,title,description,status,metadata,created_at from public.service_requests where customer_id=:uid order by created_at desc limit :limit"),{"uid":user_id(user),"limit":limit}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.post("/nenva/tasks", status_code=202)
def queue_nenva_task(payload: NenvaTaskCreate, db: Session=Depends(get_db), user=Depends(get_current_user)):
    row=db.execute(text("insert into public.nenva_tasks(user_id,prompt) values(:uid,:prompt) returning id,prompt,status,created_at"),{"uid":user_id(user),"prompt":payload.prompt}).mappings().one()
    db.commit()
    return {"task":dict(row),"message":"Task saved. Connect an AI provider and worker to execute it."}

@router.get("/nenva/tasks")
def list_nenva_tasks(db: Session=Depends(get_db), user=Depends(get_current_user)):
    rows=db.execute(text("select id,prompt,status,result,created_at from public.nenva_tasks where user_id=:uid order by created_at desc limit 50"),{"uid":user_id(user)}).mappings().all()
    return {"items":[dict(x) for x in rows]}
