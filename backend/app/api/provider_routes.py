from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_user

router = APIRouter(tags=["provider and fulfilment workflows"])

SERVICE_KEYS = {"pdrive","pfood","psend","pmart","pfix","pstay","pbook","pevents","phome","pwork","plearn","ptravel","phealth"}

class ProviderCreate(BaseModel):
    service_key: str = Field(pattern="^(pdrive|pfood|psend|pmart|pfix|pstay|pbook|pevents|phome|pwork|plearn|ptravel|phealth)$")
    display_name: str = Field(min_length=2,max_length=140)
    description: str | None = Field(default=None,max_length=2000)
    phone: str = Field(min_length=7,max_length=24)
    county: str = Field(min_length=2,max_length=80)

class ListingCreate(BaseModel):
    title: str = Field(min_length=2,max_length=180)
    description: str | None = Field(default=None,max_length=3000)
    category: str | None = Field(default=None,max_length=100)
    price_kes: float = Field(ge=0)
    price_unit: str = Field(default="fixed",max_length=40)
    image_url: str | None = Field(default=None,max_length=1000)
    metadata: dict = Field(default_factory=dict)
    stock_quantity: int | None = Field(default=None,ge=0)

class LocationUpdate(BaseModel):
    latitude: float = Field(ge=-90,le=90)
    longitude: float = Field(ge=-180,le=180)
    heading: float | None = Field(default=None,ge=0,le=360)

class StatusUpdate(BaseModel):
    status: str
    note: str | None = Field(default=None,max_length=1000)

def _provider(db,user,key=None):
    row=db.execute(text("select id,service_key,display_name,active from public.providers where owner_id=:uid and (:key is null or service_key=:key) order by created_at desc limit 1"),{"uid":user["id"],"key":key}).mappings().first()
    if not row: raise HTTPException(403,"Register as a provider for this service first")
    if not row["active"]: raise HTTPException(403,"This provider profile is inactive")
    return row

@router.post("/providers",status_code=201)
def onboard_provider(payload:ProviderCreate,db:Session=Depends(get_db),user=Depends(get_current_user)):
    exists=db.execute(text("select id from public.providers where owner_id=:uid and service_key=:key"),{"uid":user["id"],"key":payload.service_key}).first()
    if exists: raise HTTPException(409,"You already have a provider profile for this service")
    row=db.execute(text("""insert into public.providers(owner_id,service_key,display_name,description,phone,county)
      values(:uid,:key,:name,:description,:phone,:county)
      returning id,service_key,display_name,description,phone,county,active,created_at"""),
      {"uid":user["id"],"key":payload.service_key,"name":payload.display_name,"description":payload.description,"phone":payload.phone,"county":payload.county}).mappings().one()
    db.commit()
    return dict(row)

@router.get("/providers/me")
def my_providers(db:Session=Depends(get_db),user=Depends(get_current_user)):
    rows=db.execute(text("select id,service_key,display_name,description,phone,county,active,verified_at,created_at from public.providers where owner_id=:uid order by created_at desc"),{"uid":user["id"]}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.post("/providers/{provider_id}/listings",status_code=201)
def create_listing(provider_id:str,payload:ListingCreate,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=db.execute(text("select id,service_key from public.providers where id=:id and owner_id=:uid and active=true"),{"id":provider_id,"uid":user["id"]}).mappings().first()
    if not provider: raise HTTPException(404,"Provider profile not found")
    if not float(payload.price_kes).is_integer(): raise HTTPException(422,"Listing prices must be whole Kenyan shillings")
    row=db.execute(text("""insert into public.listings(provider_id,service_key,title,description,category,price_kes,price_unit,image_url,metadata,stock_quantity)
      values(:pid,:key,:title,:description,:category,:price,:unit,:image,cast(:metadata as jsonb),:stock)
      returning id,provider_id,service_key,title,description,category,price_kes,price_unit,image_url,available,stock_quantity,created_at"""),
      {"pid":provider_id,"key":provider["service_key"],"title":payload.title,"description":payload.description,"category":payload.category,"price":payload.price_kes,"unit":payload.price_unit,"image":payload.image_url,"metadata":__import__("json").dumps(payload.metadata),"stock":payload.stock_quantity}).mappings().one()
    db.commit()
    return dict(row)

@router.get("/providers/{provider_id}/listings")
def provider_listings(provider_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    rows=db.execute(text("""select l.id,l.title,l.description,l.category,l.price_kes,l.price_unit,l.image_url,l.available,l.stock_quantity,l.created_at
      from public.listings l join public.providers p on p.id=l.provider_id where p.id=:pid and p.owner_id=:uid order by l.created_at desc"""),{"pid":provider_id,"uid":user["id"]}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.patch("/providers/{provider_id}/location")
def update_provider_location(provider_id:str,payload:LocationUpdate,db:Session=Depends(get_db),user=Depends(get_current_user)):
    _provider(db,user)
    owned=db.execute(text("select id from public.providers where id=:id and owner_id=:uid"),{"id":provider_id,"uid":user["id"]}).first()
    if not owned: raise HTTPException(404,"Provider profile not found")
    row=db.execute(text("""insert into public.provider_locations(provider_id,latitude,longitude,heading,recorded_at)
      values(:id,:lat,:lon,:heading,now()) on conflict(provider_id) do update set latitude=excluded.latitude,longitude=excluded.longitude,heading=excluded.heading,recorded_at=now()
      returning provider_id,latitude,longitude,heading,recorded_at"""),{"id":provider_id,"lat":payload.latitude,"lon":payload.longitude,"heading":payload.heading}).mappings().one()
    db.commit()
    return dict(row)

@router.post("/pdrive/rides/{ride_id}/accept")
def accept_ride(ride_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=_provider(db,user,"pdrive")
    row=db.execute(text("""update public.rides set driver_id=:driver,status='accepted'
      where id=:id and status='requested' and driver_id is null returning id,status,pickup,destination,vehicle_type"""),{"driver":provider["id"],"id":ride_id}).mappings().first()
    if not row: raise HTTPException(409,"Ride is no longer available")
    db.execute(text("insert into public.ride_events(ride_id,actor_id,status,note) values(:id,:uid,'accepted','Driver accepted the trip')"),{"id":ride_id,"uid":user["id"]})
    db.commit()
    return dict(row)

@router.patch("/pdrive/rides/{ride_id}/status")
def update_ride_status(ride_id:str,payload:StatusUpdate,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=_provider(db,user,"pdrive")
    allowed={"driver_arriving","in_progress","completed","cancelled"}
    if payload.status not in allowed: raise HTTPException(422,"Invalid ride status")
    row=db.execute(text("""update public.rides set status=:status where id=:id and driver_id=:driver
      and status in ('accepted','driver_arriving','in_progress') returning id,status"""),{"status":payload.status,"id":ride_id,"driver":provider["id"]}).mappings().first()
    if not row: raise HTTPException(404,"Assigned ride not found or transition not allowed")
    db.execute(text("insert into public.ride_events(ride_id,actor_id,status,note) values(:id,:uid,:status,:note)"),{"id":ride_id,"uid":user["id"],"status":payload.status,"note":payload.note})
    db.commit()
    return dict(row)

@router.post("/psend/shipments/{delivery_id}/claim")
def claim_delivery(delivery_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=_provider(db,user,"psend")
    row=db.execute(text("""update public.deliveries set courier_id=:courier,status='assigned'
      where id=:id and status='created' and courier_id is null returning id,tracking_code,status"""),{"courier":provider["id"],"id":delivery_id}).mappings().first()
    if not row: raise HTTPException(409,"Shipment is no longer available")
    db.execute(text("insert into public.delivery_events(delivery_id,actor_id,status,note) values(:id,:uid,'assigned','Courier accepted shipment')"),{"id":delivery_id,"uid":user["id"]})
    db.commit()
    return dict(row)

@router.patch("/psend/shipments/{delivery_id}/status")
def update_delivery_status(delivery_id:str,payload:StatusUpdate,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=_provider(db,user,"psend")
    allowed={"picked_up","in_transit","out_for_delivery","delivered","failed"}
    if payload.status not in allowed: raise HTTPException(422,"Invalid delivery status")
    row=db.execute(text("""update public.deliveries set status=:status where id=:id and courier_id=:courier
      and status in ('assigned','picked_up','in_transit','out_for_delivery') returning id,tracking_code,status"""),{"status":payload.status,"id":delivery_id,"courier":provider["id"]}).mappings().first()
    if not row: raise HTTPException(404,"Assigned delivery not found or transition not allowed")
    db.execute(text("insert into public.delivery_events(delivery_id,actor_id,status,note) values(:id,:uid,:status,:note)"),{"id":delivery_id,"uid":user["id"],"status":payload.status,"note":payload.note})
    db.commit()
    return dict(row)

@router.patch("/orders/{order_id}/status")
def update_order_status(order_id:str,payload:StatusUpdate,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=_provider(db,user)
    if provider["service_key"] not in {"pfood","pmart"}: raise HTTPException(403,"Only food and marketplace vendors can update orders")
    allowed={"accepted","preparing","ready","dispatched","delivered","cancelled"}
    if payload.status not in allowed: raise HTTPException(422,"Invalid order status")
    row=db.execute(text("""update public.orders set status=:status where id=:id and vendor_id=:vendor and payment_status='paid'
      and status in ('pending','accepted','preparing','ready','dispatched') returning id,status"""),{"status":payload.status,"id":order_id,"vendor":provider["id"]}).mappings().first()
    if not row: raise HTTPException(404,"Vendor order not found or transition not allowed")
    db.execute(text("insert into public.order_events(order_id,actor_id,status,note) values(:id,:uid,:status,:note)"),{"id":order_id,"uid":user["id"],"status":payload.status,"note":payload.note})
    db.commit()
    return dict(row)


@router.get("/psend/available")
def available_deliveries(db:Session=Depends(get_db),user=Depends(get_current_user)):
    _provider(db,user,"psend")
    rows=db.execute(text("""select id,tracking_code,pickup_address,delivery_address,parcel_type,created_at
      from public.deliveries where status='created' and courier_id is null order by created_at asc limit 100""")).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.get("/pdrive/available")
def available_rides(db:Session=Depends(get_db),user=Depends(get_current_user)):
    _provider(db,user,"pdrive")
    rows=db.execute(text("""select id,pickup,destination,vehicle_type,created_at
      from public.rides where status='requested' and driver_id is null order by created_at asc limit 100""")).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.get("/vendor/orders")
def vendor_orders(db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=_provider(db,user)
    if provider["service_key"] not in {"pfood","pmart"}: raise HTTPException(403,"Vendor account required")
    rows=db.execute(text("""select id,service_key,status,subtotal_kes,delivery_fee_kes,total_kes,delivery_address,notes,created_at
      from public.orders where vendor_id=:vendor and payment_status='paid' order by created_at desc limit 100"""),{"vendor":provider["id"]}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.get("/vendor/orders/{order_id}/items")
def vendor_order_items(order_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=_provider(db,user)
    if provider["service_key"] not in {"pfood","pmart"}: raise HTTPException(403,"Vendor account required")
    rows=db.execute(text("""select oi.id,oi.title_snapshot,oi.quantity,oi.unit_price_kes
      from public.order_items oi join public.orders o on o.id=oi.order_id
      where o.id=:order and o.vendor_id=:vendor"""),{"order":order_id,"vendor":provider["id"]}).mappings().all()
    return {"items":[dict(x) for x in rows]}


def _require_admin(db,user):
    role=db.execute(text("select role from public.profiles where id=:uid"),{"uid":user["id"]}).scalar()
    if role!="admin": raise HTTPException(403,"Administrator access required")

@router.get("/pdrive/rides/{ride_id}/tracking")
def customer_ride_tracking(ride_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    ride=db.execute(text("""select r.id,r.pickup,r.destination,r.vehicle_type,r.status,r.created_at,
      p.display_name as driver_name,p.phone as driver_phone,loc.latitude,loc.longitude,loc.heading,loc.recorded_at
      from public.rides r left join public.providers p on p.id=r.driver_id
      left join public.provider_locations loc on loc.provider_id=r.driver_id
      where r.id=:id and r.customer_id=:uid"""),{"id":ride_id,"uid":user["id"]}).mappings().first()
    if not ride: raise HTTPException(404,"Ride not found")
    events=db.execute(text("select status,note,created_at from public.ride_events where ride_id=:id order by created_at"),{"id":ride_id}).mappings().all()
    return {"ride":dict(ride),"events":[dict(x) for x in events]}

@router.get("/psend/shipments/{delivery_id}/tracking")
def customer_delivery_tracking(delivery_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    delivery=db.execute(text("""select d.id,d.tracking_code,d.status,d.pickup_address,d.delivery_address,d.created_at,
      p.display_name as courier_name,p.phone as courier_phone,loc.latitude,loc.longitude,loc.heading,loc.recorded_at
      from public.deliveries d left join public.providers p on p.id=d.courier_id
      left join public.provider_locations loc on loc.provider_id=d.courier_id
      where d.id=:id and d.customer_id=:uid"""),{"id":delivery_id,"uid":user["id"]}).mappings().first()
    if not delivery: raise HTTPException(404,"Shipment not found")
    events=db.execute(text("select status,note,created_at from public.delivery_events where delivery_id=:id order by created_at"),{"id":delivery_id}).mappings().all()
    return {"delivery":dict(delivery),"events":[dict(x) for x in events]}

@router.get("/admin/overview")
def admin_overview(db:Session=Depends(get_db),user=Depends(get_current_user)):
    _require_admin(db,user)
    queries={
      "customers":"select count(*) from public.profiles where role='customer'",
      "providers":"select count(*) from public.providers",
      "active_providers":"select count(*) from public.providers where active=true",
      "orders":"select count(*) from public.orders",
      "open_orders":"select count(*) from public.orders where status not in ('delivered','cancelled')",
      "rides":"select count(*) from public.rides",
      "active_rides":"select count(*) from public.rides where status in ('requested','accepted','driver_arriving','in_progress')",
      "shipments":"select count(*) from public.deliveries",
      "active_shipments":"select count(*) from public.deliveries where status not in ('delivered','failed','cancelled')",
      "payments_confirmed_kes":"select coalesce(sum(amount_kes),0) from public.payment_intents where status='succeeded'"
    }
    return {key:db.execute(text(query)).scalar() for key,query in queries.items()}

@router.get("/admin/providers")
def admin_providers(limit:int=Query(100,ge=1,le=250),db:Session=Depends(get_db),user=Depends(get_current_user)):
    _require_admin(db,user)
    rows=db.execute(text("""select p.id,p.service_key,p.display_name,p.phone,p.county,p.active,p.verified_at,p.created_at,
      u.email as owner_email from public.providers p join public.users u on u.id=p.owner_id
      order by p.created_at desc limit :limit"""),{"limit":limit}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.patch("/admin/providers/{provider_id}/status")
def admin_provider_status(provider_id:str,active:bool,db:Session=Depends(get_db),user=Depends(get_current_user)):
    _require_admin(db,user)
    row=db.execute(text("update public.providers set active=:active where id=:id returning id,service_key,display_name,active"),{"id":provider_id,"active":active}).mappings().first()
    if not row: raise HTTPException(404,"Provider not found")
    db.commit()
    return dict(row)


class ListingUpdate(BaseModel):
    title: str | None = Field(default=None,min_length=2,max_length=180)
    description: str | None = Field(default=None,max_length=3000)
    price_kes: float | None = Field(default=None,ge=0)
    stock_quantity: int | None = Field(default=None,ge=0)
    available: bool | None = None

@router.patch("/providers/{provider_id}/listings/{listing_id}")
def update_listing(provider_id:str,listing_id:str,payload:ListingUpdate,db:Session=Depends(get_db),user=Depends(get_current_user)):
    owned=db.execute(text("select id from public.providers where id=:pid and owner_id=:uid"),{"pid":provider_id,"uid":user["id"]}).first()
    if not owned: raise HTTPException(404,"Provider profile not found")
    values=payload.model_dump(exclude_unset=True)
    if values.get("price_kes") is not None and not float(values["price_kes"]).is_integer(): raise HTTPException(422,"Listing prices must be whole Kenyan shillings")
    if not values: raise HTTPException(400,"No listing changes supplied")
    allowed={"title","description","price_kes","stock_quantity","available"}
    sets=", ".join(key+"=:"+key for key in values)
    values.update({"id":listing_id,"pid":provider_id})
    row=db.execute(text("update public.listings set "+sets+",updated_at=now() where id=:id and provider_id=:pid returning id,title,description,price_kes,stock_quantity,available"),values).mappings().first()
    if not row: raise HTTPException(404,"Listing not found")
    db.commit()
    return dict(row)

@router.get("/admin/orders")
def admin_orders(limit:int=Query(100,ge=1,le=250),db:Session=Depends(get_db),user=Depends(get_current_user)):
    _require_admin(db,user)
    rows=db.execute(text("""select o.id,o.service_key,o.status,o.payment_status,o.total_kes,o.delivery_address,o.created_at,
      p.display_name as vendor_name,u.email as customer_email
      from public.orders o left join public.providers p on p.id=o.vendor_id
      join public.users u on u.id=o.customer_id order by o.created_at desc limit :limit"""),{"limit":limit}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.get("/admin/payments")
def admin_payments(limit:int=Query(100,ge=1,le=250),db:Session=Depends(get_db),user=Depends(get_current_user)):
    _require_admin(db,user)
    rows=db.execute(text("""select pi.id,pi.amount_kes,pi.status,pi.provider_reference,pi.phone_number,pi.result_desc,pi.created_at,
      u.email as customer_email,mt.receipt_number
      from public.payment_intents pi join public.users u on u.id=pi.user_id
      left join public.mpesa_transactions mt on mt.payment_intent_id=pi.id
      order by pi.created_at desc limit :limit"""),{"limit":limit}).mappings().all()
    return {"items":[dict(x) for x in rows]}


@router.get("/providers/{provider_id}/requests/available")
def available_service_requests(provider_id:str,limit:int=Query(50,ge=1,le=100),db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=db.execute(text("select id,service_key from public.providers where id=:id and owner_id=:uid and active=true"),{"id":provider_id,"uid":user["id"]}).mappings().first()
    if not provider: raise HTTPException(404,"Active provider profile not found")
    rows=db.execute(text("""select id,service_key,title,description,metadata,status,created_at
      from public.service_requests where service_key=:key and provider_id is null and status='pending'
      order by created_at asc limit :limit"""),{"key":provider["service_key"],"limit":limit}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.post("/providers/{provider_id}/requests/{request_id}/claim")
def claim_service_request(provider_id:str,request_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=db.execute(text("select id,service_key from public.providers where id=:id and owner_id=:uid and active=true"),{"id":provider_id,"uid":user["id"]}).mappings().first()
    if not provider: raise HTTPException(404,"Active provider profile not found")
    row=db.execute(text("""update public.service_requests set provider_id=:pid,status='accepted',updated_at=now()
      where id=:rid and service_key=:key and provider_id is null and status='pending'
      returning id,title,description,status"""),{"pid":provider_id,"rid":request_id,"key":provider["service_key"]}).mappings().first()
    if not row: raise HTTPException(409,"This request is no longer available")
    db.commit()
    return dict(row)

@router.patch("/providers/{provider_id}/requests/{request_id}/status")
def update_service_request_status(provider_id:str,request_id:str,payload:StatusUpdate,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=db.execute(text("select id from public.providers where id=:id and owner_id=:uid and active=true"),{"id":provider_id,"uid":user["id"]}).mappings().first()
    if not provider: raise HTTPException(404,"Active provider profile not found")
    if payload.status not in {"in_progress","completed","cancelled"}: raise HTTPException(422,"Invalid request status")
    row=db.execute(text("""update public.service_requests set status=:status,updated_at=now()
      where id=:rid and provider_id=:pid and status in ('accepted','in_progress')
      returning id,title,status"""),{"status":payload.status,"rid":request_id,"pid":provider_id}).mappings().first()
    if not row: raise HTTPException(404,"Assigned request not found or transition not allowed")
    db.commit()
    return dict(row)


@router.get("/providers/{provider_id}/rides")
def assigned_rides(provider_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=db.execute(text("select id,service_key from public.providers where id=:id and owner_id=:uid"),{"id":provider_id,"uid":user["id"]}).mappings().first()
    if not provider or provider["service_key"]!="pdrive": raise HTTPException(404,"PDrive profile not found")
    rows=db.execute(text("select id,pickup,destination,vehicle_type,status,created_at from public.rides where driver_id=:id order by created_at desc limit 100"),{"id":provider_id}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.get("/providers/{provider_id}/shipments")
def assigned_shipments(provider_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=db.execute(text("select id,service_key from public.providers where id=:id and owner_id=:uid"),{"id":provider_id,"uid":user["id"]}).mappings().first()
    if not provider or provider["service_key"]!="psend": raise HTTPException(404,"PSend profile not found")
    rows=db.execute(text("select id,tracking_code,pickup_address,delivery_address,parcel_type,status,created_at from public.deliveries where courier_id=:id order by created_at desc limit 100"),{"id":provider_id}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.get("/providers/{provider_id}/requests")
def assigned_service_requests(provider_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=db.execute(text("select id,service_key from public.providers where id=:id and owner_id=:uid"),{"id":provider_id,"uid":user["id"]}).mappings().first()
    if not provider: raise HTTPException(404,"Provider profile not found")
    rows=db.execute(text("select id,service_key,title,description,metadata,status,created_at from public.service_requests where provider_id=:id order by created_at desc limit 100"),{"id":provider_id}).mappings().all()
    return {"items":[dict(x) for x in rows]}


@router.get("/providers/{provider_id}/settlements")
def provider_settlements(provider_id:str,db:Session=Depends(get_db),user=Depends(get_current_user)):
    provider=db.execute(text("select id from public.providers where id=:id and owner_id=:uid"),{"id":provider_id,"uid":user["id"]}).first()
    if not provider: raise HTTPException(404,"Provider profile not found")
    rows=db.execute(text("select id,order_id,gross_kes,platform_fee_kes,net_kes,status,payout_reference,created_at from public.vendor_settlements where vendor_id=:id order by created_at desc limit 100"),{"id":provider_id}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.get("/admin/settlements")
def admin_settlements(limit:int=Query(100,ge=1,le=250),db:Session=Depends(get_db),user=Depends(get_current_user)):
    _require_admin(db,user)
    rows=db.execute(text("""select s.id,s.order_id,s.gross_kes,s.platform_fee_kes,s.net_kes,s.status,s.payout_reference,s.created_at,
      p.display_name as vendor_name,p.phone as vendor_phone
      from public.vendor_settlements s join public.providers p on p.id=s.vendor_id
      order by s.created_at desc limit :limit"""),{"limit":limit}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.get("/admin/settings")
def admin_settings(db:Session=Depends(get_db),user=Depends(get_current_user)):
    _require_admin(db,user)
    row=db.execute(text("select platform_fee_percent,updated_at from public.platform_settings where id=true")).mappings().one()
    return dict(row)

@router.patch("/admin/settings/platform-fee")
def update_platform_fee(percent:float=Query(ge=0,le=30),db:Session=Depends(get_db),user=Depends(get_current_user)):
    _require_admin(db,user)
    row=db.execute(text("update public.platform_settings set platform_fee_percent=:fee,updated_at=now() where id=true returning platform_fee_percent,updated_at"),{"fee":percent}).mappings().one()
    db.commit()
    return dict(row)
