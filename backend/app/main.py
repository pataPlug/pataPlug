import math, os
from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from pwdlib import PasswordHash
from fastapi import FastAPI, Depends, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, String, Integer, Boolean, DateTime, ForeignKey, Text, Numeric, Float, UniqueConstraint, or_, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session

URL=os.getenv("DATABASE_URL","")
if not URL: raise RuntimeError("DATABASE_URL must be configured")
if URL.startswith("postgres://"): URL="postgresql+psycopg://"+URL[len("postgres://"):]
elif URL.startswith("postgresql://"): URL="postgresql+psycopg://"+URL[len("postgresql://"):]
engine=create_engine(URL,pool_pre_ping=True,pool_recycle=300)
DB=sessionmaker(bind=engine,autoflush=False,autocommit=False)
SECRET=os.getenv("JWT_SECRET","")
if not SECRET: raise RuntimeError("JWT_SECRET must be configured")
hashing=PasswordHash.recommended()
app=FastAPI(title="PataPlug API",version="1.1.0")
DEFAULT_CORS_ORIGINS="https://pataplug.onrender.com,http://localhost:5173,http://127.0.0.1:5173"
CORS_VALUE=os.getenv("CORS_ORIGINS","").strip() or DEFAULT_CORS_ORIGINS
CORS_ORIGINS=[v.strip().rstrip("/") for v in CORS_VALUE.split(",") if v.strip()]
app.add_middleware(CORSMiddleware,allow_origins=CORS_ORIGINS,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
class Base(DeclarativeBase): pass
class User(Base):
 __tablename__="users"
 id:Mapped[int]=mapped_column(primary_key=True)
 name:Mapped[str]=mapped_column(String(120))
 email:Mapped[str]=mapped_column(String(255),unique=True,index=True)
 password_hash:Mapped[str]=mapped_column(String(255))
 role:Mapped[str]=mapped_column(String(20),default="customer")
 phone:Mapped[Optional[str]]=mapped_column(String(30),nullable=True)
 active:Mapped[bool]=mapped_column(Boolean,default=True)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class ProviderProfile(Base):
 __tablename__="provider_profiles"
 id:Mapped[int]=mapped_column(primary_key=True)
 user_id:Mapped[int]=mapped_column(ForeignKey("users.id"),unique=True,index=True)
 business_name:Mapped[str]=mapped_column(String(160),default="")
 bio:Mapped[str]=mapped_column(Text,default="")
 phone:Mapped[str]=mapped_column(String(30),default="")
 website:Mapped[str]=mapped_column(String(255),default="")
 address:Mapped[str]=mapped_column(String(255),default="")
 latitude:Mapped[Optional[float]]=mapped_column(Float,nullable=True)
 longitude:Mapped[Optional[float]]=mapped_column(Float,nullable=True)
 verified:Mapped[bool]=mapped_column(Boolean,default=False)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class Listing(Base):
 __tablename__="listings"
 id:Mapped[int]=mapped_column(primary_key=True)
 owner_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 title:Mapped[str]=mapped_column(String(180))
 description:Mapped[str]=mapped_column(Text,default="")
 category:Mapped[str]=mapped_column(String(80),index=True)
 kind:Mapped[str]=mapped_column(String(20),default="service")
 price:Mapped[float]=mapped_column(Numeric(12,2),default=0)
 location:Mapped[str]=mapped_column(String(180),default="Kenya")
 latitude:Mapped[Optional[float]]=mapped_column(Float,nullable=True)
 longitude:Mapped[Optional[float]]=mapped_column(Float,nullable=True)
 image_url:Mapped[Optional[str]]=mapped_column(Text,nullable=True)
 active:Mapped[bool]=mapped_column(Boolean,default=True)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class Order(Base):
 __tablename__="orders"
 id:Mapped[int]=mapped_column(primary_key=True)
 customer_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 provider_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 listing_id:Mapped[int]=mapped_column(ForeignKey("listings.id"))
 quantity:Mapped[int]=mapped_column(Integer,default=1)
 total:Mapped[float]=mapped_column(Numeric(12,2))
 status:Mapped[str]=mapped_column(String(24),default="pending")
 payment_status:Mapped[str]=mapped_column(String(24),default="unpaid")
 notes:Mapped[str]=mapped_column(Text,default="")
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class Booking(Base):
 __tablename__="bookings"
 id:Mapped[int]=mapped_column(primary_key=True)
 customer_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 provider_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 listing_id:Mapped[int]=mapped_column(ForeignKey("listings.id"))
 scheduled_for:Mapped[datetime]=mapped_column(DateTime(timezone=True))
 status:Mapped[str]=mapped_column(String(24),default="requested")
 notes:Mapped[str]=mapped_column(Text,default="")
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class Message(Base):
 __tablename__="messages"
 id:Mapped[int]=mapped_column(primary_key=True)
 sender_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 recipient_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 body:Mapped[str]=mapped_column(Text)
 read_at:Mapped[Optional[datetime]]=mapped_column(DateTime(timezone=True),nullable=True)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class Review(Base):
 __tablename__="reviews"
 __table_args__=(UniqueConstraint("listing_id","customer_id",name="uq_review_listing_customer"),)
 id:Mapped[int]=mapped_column(primary_key=True)
 listing_id:Mapped[int]=mapped_column(ForeignKey("listings.id"),index=True)
 customer_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 provider_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 order_id:Mapped[Optional[int]]=mapped_column(ForeignKey("orders.id"),nullable=True)
 booking_id:Mapped[Optional[int]]=mapped_column(ForeignKey("bookings.id"),nullable=True)
 rating:Mapped[int]=mapped_column(Integer)
 comment:Mapped[str]=mapped_column(Text,default="")
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
def session():
 d=DB()
 try: yield d
 finally: d.close()
def token(u):
 now=datetime.now(timezone.utc)
 return jwt.encode({"sub":str(u.id),"iat":now,"exp":now+timedelta(days=7)},SECRET,algorithm="HS256")
def me(authorization:Optional[str]=Header(None),d:Session=Depends(session)):
 if not authorization or not authorization.startswith("Bearer "): raise HTTPException(401,"Please sign in")
 try: u=d.get(User,int(jwt.decode(authorization[7:],SECRET,algorithms=["HS256"])["sub"]))
 except Exception: raise HTTPException(401,"Session expired; sign in again")
 if not u or not u.active: raise HTTPException(401,"Account unavailable")
 return u
def roles(*allowed):
 def check(u:User=Depends(me)):
  if u.role not in allowed: raise HTTPException(403,"Permission denied")
  return u
 return check
def user_out(u): return {"id":u.id,"name":u.name,"email":u.email,"role":u.role,"phone":u.phone,"active":u.active,"created_at":u.created_at.isoformat()}
def profile_out(p,u): return {"user_id":u.id,"name":u.name,"email":u.email,"role":u.role,"business_name":p.business_name if p else u.name,"bio":p.bio if p else "","phone":(p.phone if p and p.phone else u.phone) or "","website":p.website if p else "","address":p.address if p else "","latitude":p.latitude if p else None,"longitude":p.longitude if p else None,"verified":bool(p and p.verified)}
def listing_out(x,d):
 owner=d.get(User,x.owner_id); p=d.query(ProviderProfile).filter_by(user_id=x.owner_id).first()
 rating=d.query(func.avg(Review.rating),func.count(Review.id)).filter(Review.listing_id==x.id).first()
 return {"id":x.id,"owner_id":x.owner_id,"provider":(p.business_name if p and p.business_name else owner.name if owner else "Provider"),"provider_verified":bool(p and p.verified),"title":x.title,"description":x.description,"category":x.category,"kind":x.kind,"price":float(x.price),"location":x.location,"latitude":x.latitude if x.latitude is not None else (p.latitude if p else None),"longitude":x.longitude if x.longitude is not None else (p.longitude if p else None),"image_url":x.image_url,"rating":round(float(rating[0] or 0),1),"review_count":int(rating[1] or 0)}
class Register(BaseModel):
 name:str=Field(min_length=2,max_length=120); email:EmailStr; password:str=Field(min_length=10,max_length=128); role:str="customer"; phone:Optional[str]=None
class Login(BaseModel): email:EmailStr; password:str
class ListingIn(BaseModel):
 title:str=Field(min_length=3,max_length=180); description:str=""; category:str; kind:str="service"; price:float=Field(ge=0); location:str="Kenya"; latitude:Optional[float]=None; longitude:Optional[float]=None; image_url:Optional[str]=None
class OrderIn(BaseModel): listing_id:int; quantity:int=Field(1,ge=1,le=100); notes:str=""
class BookingIn(BaseModel): listing_id:int; scheduled_for:datetime; notes:str=""
class MessageIn(BaseModel): recipient_id:int; body:str=Field(min_length=1,max_length=4000)
class Status(BaseModel): status:str
class ProfileIn(BaseModel):
 business_name:str=Field(default="",max_length=160); bio:str=Field(default="",max_length=4000); phone:str=Field(default="",max_length=30); website:str=Field(default="",max_length=255); address:str=Field(default="",max_length=255); latitude:Optional[float]=None; longitude:Optional[float]=None
class ReviewIn(BaseModel): listing_id:int; rating:int=Field(ge=1,le=5); comment:str=Field(default="",max_length=2000); order_id:Optional[int]=None; booking_id:Optional[int]=None
class AdminUserUpdate(BaseModel): active:Optional[bool]=None; role:Optional[str]=None
class AdminListingUpdate(BaseModel): active:bool
@app.on_event("startup")
def startup():
 Base.metadata.create_all(engine)
 # Safely bring older production databases in line with the User model.
 # IF NOT EXISTS makes this migration safe to run on every startup.
 with engine.begin() as conn:
  conn.exec_driver_sql("ALTER TABLE users ADD COLUMN IF NOT EXISTS active BOOLEAN NOT NULL DEFAULT TRUE")
@app.get("/health")
def health(): return {"status":"ok","service":"PataPlug API","version":"1.1.0"}
@app.post("/api/auth/register")
def register(x:Register,d:Session=Depends(session)):
 if x.role not in ("customer","provider"): raise HTTPException(400,"Invalid account type")
 email=x.email.lower()
 if d.query(User).filter_by(email=email).first(): raise HTTPException(409,"Email already registered")
 u=User(name=x.name.strip(),email=email,password_hash=hashing.hash(x.password),role=x.role,phone=x.phone)
 d.add(u);d.commit();d.refresh(u)
 if u.role=="provider": d.add(ProviderProfile(user_id=u.id,business_name=u.name,phone=u.phone or ""));d.commit()
 return {"access_token":token(u),"user":user_out(u)}
@app.post("/api/auth/login")
def login(x:Login,d:Session=Depends(session)):
 u=d.query(User).filter_by(email=x.email.lower()).first()
 if not u or not u.active or not hashing.verify(x.password,u.password_hash): raise HTTPException(401,"Incorrect email or password")
 return {"access_token":token(u),"user":user_out(u)}
@app.get("/api/auth/me")
def who(u:User=Depends(me)): return user_out(u)
@app.get("/api/categories")
def categories(): return ["Transport","Food & groceries","Shopping","Home services","Delivery","Travel","Healthcare","Jobs","Property","Education","Events","Beauty","Automotive","Professional services"]
@app.get("/api/listings")
def listings(q:str="",category:str="",lat:Optional[float]=None,lon:Optional[float]=None,radius_km:float=25,kind:str="",d:Session=Depends(session)):
 z=d.query(Listing).filter(Listing.active.is_(True))
 if q: z=z.filter(or_(Listing.title.ilike(f"%{q}%"),Listing.description.ilike(f"%{q}%"),Listing.location.ilike(f"%{q}%")))
 if category and category!="All": z=z.filter(Listing.category==category)
 if kind in ("service","product"): z=z.filter(Listing.kind==kind)
 rows=[listing_out(x,d) for x in z.order_by(Listing.created_at.desc()).limit(300).all()]
 if lat is not None and lon is not None:
  def distance(a):
   if a["latitude"] is None or a["longitude"] is None:return None
   p1,p2=math.radians(lat),math.radians(a["latitude"]);dp=math.radians(a["latitude"]-lat);dl=math.radians(a["longitude"]-lon)
   h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
   return 6371*2*math.asin(math.sqrt(h))
  for a in rows:a["distance_km"]=round(distance(a),1) if distance(a) is not None else None
  rows=[a for a in rows if a["distance_km"] is not None and a["distance_km"]<=max(1,min(radius_km,200))]
  rows.sort(key=lambda a:a["distance_km"])
 return rows
@app.post("/api/listings")
def add_listing(x:ListingIn,u:User=Depends(roles("provider","admin")),d:Session=Depends(session)):
 if x.kind not in ("service","product"):raise HTTPException(400,"Invalid listing type")
 a=Listing(owner_id=u.id,**x.model_dump());d.add(a);d.commit();d.refresh(a);return listing_out(a,d)
@app.get("/api/listings/mine")
def mine(u:User=Depends(me),d:Session=Depends(session)): return [listing_out(x,d) for x in d.query(Listing).filter_by(owner_id=u.id).order_by(Listing.created_at.desc()).all()]
@app.patch("/api/listings/{listing_id}")
def edit_listing(listing_id:int,x:ListingIn,u:User=Depends(me),d:Session=Depends(session)):
 a=d.get(Listing,listing_id)
 if not a or (a.owner_id!=u.id and u.role!="admin"):raise HTTPException(404,"Listing not found")
 for k,v in x.model_dump().items():setattr(a,k,v)
 d.commit();return listing_out(a,d)
@app.get("/api/providers/{provider_id}")
def provider_detail(provider_id:int,d:Session=Depends(session)):
 u=d.get(User,provider_id)
 if not u or u.role!="provider" or not u.active:raise HTTPException(404,"Provider not found")
 p=d.query(ProviderProfile).filter_by(user_id=u.id).first()
 ls=d.query(Listing).filter_by(owner_id=u.id,active=True).all()
 return {**profile_out(p,u),"listings":[listing_out(x,d) for x in ls]}
@app.get("/api/provider/profile")
def get_provider_profile(u:User=Depends(roles("provider","admin")),d:Session=Depends(session)):
 p=d.query(ProviderProfile).filter_by(user_id=u.id).first()
 return profile_out(p,u)
@app.put("/api/provider/profile")
def save_provider_profile(x:ProfileIn,u:User=Depends(roles("provider","admin")),d:Session=Depends(session)):
 p=d.query(ProviderProfile).filter_by(user_id=u.id).first()
 if not p:p=ProviderProfile(user_id=u.id);d.add(p)
 for k,v in x.model_dump().items():setattr(p,k,v)
 d.commit();return profile_out(p,u)
@app.post("/api/orders")
def order(x:OrderIn,u:User=Depends(me),d:Session=Depends(session)):
 a=d.get(Listing,x.listing_id)
 if not a or not a.active:raise HTTPException(404,"Listing unavailable")
 if a.owner_id==u.id:raise HTTPException(400,"Cannot order your own listing")
 total=round(float(a.price)*x.quantity,2)
 if not total.is_integer():raise HTTPException(400,"Order totals must be whole Kenyan shillings for M-Pesa checkout. Ask the provider to set a whole-shilling price.")
 o=Order(customer_id=u.id,provider_id=a.owner_id,listing_id=a.id,quantity=x.quantity,total=total,notes=x.notes);d.add(o);d.commit();d.refresh(o)
 return {"id":o.id,"status":o.status,"payment_status":o.payment_status,"total":float(o.total)}
@app.get("/api/orders")
def orders(u:User=Depends(me),d:Session=Depends(session)):
 rows=d.query(Order).filter(or_(Order.customer_id==u.id,Order.provider_id==u.id)).order_by(Order.created_at.desc()).all()
 return [{"id":o.id,"listing":d.get(Listing,o.listing_id).title,"listing_id":o.listing_id,"customer_id":o.customer_id,"provider_id":o.provider_id,"quantity":o.quantity,"total":float(o.total),"status":o.status,"payment_status":o.payment_status,"created_at":o.created_at.isoformat(),"notes":o.notes} for o in rows]
@app.patch("/api/orders/{oid}")
def order_status(oid:int,x:Status,u:User=Depends(me),d:Session=Depends(session)):
 o=d.get(Order,oid)
 if not o or (u.id not in (o.customer_id,o.provider_id) and u.role!="admin"):raise HTTPException(404,"Order not found")
 allowed=("accepted","processing","completed","cancelled")
 if x.status not in allowed:raise HTTPException(400,"Invalid status")
 if u.id==o.customer_id and not (x.status=="cancelled" and o.status=="pending"):raise HTTPException(403,"Only provider can update order")
 o.status=x.status;d.commit();return {"id":o.id,"status":o.status}
@app.post("/api/bookings")
def book(x:BookingIn,u:User=Depends(me),d:Session=Depends(session)):
 a=d.get(Listing,x.listing_id)
 if not a or not a.active or a.owner_id==u.id:raise HTTPException(400,"Cannot book this listing")
 dt=x.scheduled_for if x.scheduled_for.tzinfo else x.scheduled_for.replace(tzinfo=timezone.utc)
 if dt<datetime.now(timezone.utc):raise HTTPException(400,"Choose a future date")
 b=Booking(customer_id=u.id,provider_id=a.owner_id,listing_id=a.id,scheduled_for=dt,notes=x.notes);d.add(b);d.commit();d.refresh(b)
 return {"id":b.id,"status":b.status}
@app.get("/api/bookings")
def bookings(u:User=Depends(me),d:Session=Depends(session)):
 rows=d.query(Booking).filter(or_(Booking.customer_id==u.id,Booking.provider_id==u.id)).order_by(Booking.scheduled_for).all()
 return [{"id":b.id,"listing":d.get(Listing,b.listing_id).title,"listing_id":b.listing_id,"customer_id":b.customer_id,"provider_id":b.provider_id,"scheduled_for":b.scheduled_for.isoformat(),"status":b.status,"notes":b.notes} for b in rows]
@app.patch("/api/bookings/{bid}")
def booking_status(bid:int,x:Status,u:User=Depends(me),d:Session=Depends(session)):
 b=d.get(Booking,bid)
 if not b or (u.id not in (b.customer_id,b.provider_id) and u.role!="admin"):raise HTTPException(404,"Booking not found")
 if x.status not in ("confirmed","completed","cancelled","declined"):raise HTTPException(400,"Invalid status")
 if u.id==b.customer_id and x.status!="cancelled":raise HTTPException(403,"Only provider can update booking")
 b.status=x.status;d.commit();return {"id":b.id,"status":b.status}
@app.post("/api/messages")
def send(x:MessageIn,u:User=Depends(me),d:Session=Depends(session)):
 if not d.get(User,x.recipient_id) or x.recipient_id==u.id:raise HTTPException(400,"Invalid recipient")
 m=Message(sender_id=u.id,recipient_id=x.recipient_id,body=x.body);d.add(m);d.commit();d.refresh(m);return {"id":m.id}
@app.get("/api/messages")
def messages(u:User=Depends(me),d:Session=Depends(session)):
 rows=d.query(Message).filter(or_(Message.sender_id==u.id,Message.recipient_id==u.id)).order_by(Message.created_at.asc()).limit(500).all()
 peers={}
 for m in rows:
  peer=m.recipient_id if m.sender_id==u.id else m.sender_id
  other=d.get(User,peer)
  item=peers.setdefault(peer,{"user_id":peer,"name":other.name if other else "Account","messages":[],"unread":0,"last_message":m.created_at.isoformat()})
  item["messages"].append({"id":m.id,"sender_id":m.sender_id,"recipient_id":m.recipient_id,"body":m.body,"created_at":m.created_at.isoformat(),"read":m.read_at is not None})
  if m.recipient_id==u.id and m.read_at is None:item["unread"]+=1
  item["last_message"]=m.created_at.isoformat()
 return sorted(peers.values(),key=lambda x:x["last_message"],reverse=True)
@app.get("/api/messages/{peer_id}")
def conversation(peer_id:int,u:User=Depends(me),d:Session=Depends(session)):
 if not d.get(User,peer_id):raise HTTPException(404,"Conversation not found")
 rows=d.query(Message).filter(or_((Message.sender_id==u.id)&(Message.recipient_id==peer_id),(Message.sender_id==peer_id)&(Message.recipient_id==u.id))).order_by(Message.created_at.asc()).limit(500).all()
 now=datetime.now(timezone.utc)
 for m in rows:
  if m.recipient_id==u.id and m.read_at is None:m.read_at=now
 d.commit()
 return [{"id":m.id,"sender_id":m.sender_id,"recipient_id":m.recipient_id,"body":m.body,"created_at":m.created_at.isoformat(),"read":m.read_at is not None} for m in rows]
@app.post("/api/reviews")
def add_review(x:ReviewIn,u:User=Depends(me),d:Session=Depends(session)):
 listing=d.get(Listing,x.listing_id)
 if not listing:raise HTTPException(404,"Listing not found")
 eligible=False
 if x.order_id:
  o=d.get(Order,x.order_id);eligible=bool(o and o.listing_id==x.listing_id and o.customer_id==u.id and o.status=="completed")
 if x.booking_id:
  b=d.get(Booking,x.booking_id);eligible=eligible or bool(b and b.listing_id==x.listing_id and b.customer_id==u.id and b.status=="completed")
 if not eligible:raise HTTPException(403,"A completed order or booking is required to review this provider")
 if d.query(Review).filter_by(listing_id=x.listing_id,customer_id=u.id).first():raise HTTPException(409,"You have already reviewed this listing")
 r=Review(listing_id=x.listing_id,customer_id=u.id,provider_id=listing.owner_id,order_id=x.order_id,booking_id=x.booking_id,rating=x.rating,comment=x.comment);d.add(r);d.commit();return {"id":r.id,"message":"Review submitted"}
@app.get("/api/listings/{listing_id}/reviews")
def listing_reviews(listing_id:int,d:Session=Depends(session)):
 rows=d.query(Review).filter_by(listing_id=listing_id).order_by(Review.created_at.desc()).all()
 return [{"id":r.id,"customer":d.get(User,r.customer_id).name,"rating":r.rating,"comment":r.comment,"created_at":r.created_at.isoformat()} for r in rows]
@app.get("/api/admin/overview")
def admin_overview(u:User=Depends(roles("admin")),d:Session=Depends(session)):
 from .mpesa import MpesaPayment,B2CPayout,C2BPayment
 return {"users":d.query(User).count(),"providers":d.query(User).filter_by(role="provider").count(),"listings":d.query(Listing).count(),"orders":d.query(Order).count(),"bookings":d.query(Booking).count(),"reviews":d.query(Review).count(),"payments":d.query(MpesaPayment).count(),"c2b_payments":d.query(C2BPayment).count(),"payouts":d.query(B2CPayout).count(),"gross_paid":float(d.query(func.coalesce(func.sum(MpesaPayment.amount),0)).filter(MpesaPayment.status=="paid").scalar() or 0)}
@app.get("/api/admin/users")
def admin_users(u:User=Depends(roles("admin")),d:Session=Depends(session)):
 return [user_out(x) for x in d.query(User).order_by(User.created_at.desc()).limit(500).all()]
@app.patch("/api/admin/users/{uid}")
def admin_user_update(uid:int,x:AdminUserUpdate,u:User=Depends(roles("admin")),d:Session=Depends(session)):
 target=d.get(User,uid)
 if not target:raise HTTPException(404,"User not found")
 if target.id==u.id and x.active is False:raise HTTPException(400,"You cannot disable your own account")
 if x.role is not None:
  if x.role not in ("customer","provider","admin"):raise HTTPException(400,"Invalid role")
  target.role=x.role
 if x.active is not None:target.active=x.active
 d.commit();return user_out(target)
@app.get("/api/admin/listings")
def admin_listings(u:User=Depends(roles("admin")),d:Session=Depends(session)):
 return [listing_out(x,d)|{"active":x.active} for x in d.query(Listing).order_by(Listing.created_at.desc()).limit(500).all()]
@app.patch("/api/admin/listings/{lid}")
def admin_listing_update(lid:int,x:AdminListingUpdate,u:User=Depends(roles("admin")),d:Session=Depends(session)):
 a=d.get(Listing,lid)
 if not a:raise HTTPException(404,"Listing not found")
 a.active=x.active;d.commit();return {"id":a.id,"active":a.active}
@app.get("/api/admin/orders")
def admin_orders(u:User=Depends(roles("admin")),d:Session=Depends(session)):
 rows=d.query(Order).order_by(Order.created_at.desc()).limit(500).all()
 return [{"id":o.id,"customer":d.get(User,o.customer_id).name,"provider":d.get(User,o.provider_id).name,"listing":d.get(Listing,o.listing_id).title,"total":float(o.total),"status":o.status,"payment_status":o.payment_status,"created_at":o.created_at.isoformat()} for o in rows]
@app.get("/api/admin/payments")
def admin_payments(u:User=Depends(roles("admin")),d:Session=Depends(session)):
 from .mpesa import MpesaPayment,C2BPayment,B2CPayout
 return {"stk":[{"id":p.id,"amount":float(p.amount),"phone":p.phone,"status":p.status,"receipt":p.mpesa_receipt,"created_at":p.created_at.isoformat()} for p in d.query(MpesaPayment).order_by(MpesaPayment.created_at.desc()).limit(300).all()],"c2b":[{"id":p.id,"amount":float(p.amount),"phone":p.phone,"reference":p.bill_reference,"transaction_id":p.transaction_id,"created_at":p.created_at.isoformat()} for p in d.query(C2BPayment).order_by(C2BPayment.created_at.desc()).limit(300).all()],"b2c":[{"id":p.id,"amount":float(p.amount),"phone":p.phone,"status":p.status,"receipt":p.receipt,"created_at":p.created_at.isoformat()} for p in d.query(B2CPayout).order_by(B2CPayout.created_at.desc()).limit(300).all()]}
from .mpesa import router as mpesa_router
app.include_router(mpesa_router)
from .nenva import router as nenva_router
app.include_router(nenva_router)


# Register the complete ride-hailing API after the core models and dependencies exist.
from app.rides import router as rides_router
app.include_router(rides_router)
