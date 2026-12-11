import os
from datetime import datetime,timedelta,timezone
from typing import Optional
import jwt
from pwdlib import PasswordHash
from fastapi import FastAPI,Depends,HTTPException,Header,Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,EmailStr,Field
from sqlalchemy import create_engine,String,Integer,Boolean,DateTime,ForeignKey,Text,Numeric,or_
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,sessionmaker,Session
URL=os.getenv("DATABASE_URL","")
if not URL: raise RuntimeError("DATABASE_URL must be configured with the Supabase PostgreSQL connection string")
# Force SQLAlchemy to use the installed psycopg 3 driver, not psycopg2.
if URL.startswith("postgres://"):
 URL="postgresql+psycopg://"+URL[len("postgres://"):]
elif URL.startswith("postgresql://"):
 URL="postgresql+psycopg://"+URL[len("postgresql://"):]
engine=create_engine(URL,pool_pre_ping=True,pool_recycle=300)
DB=sessionmaker(bind=engine,autoflush=False,autocommit=False)
SECRET=os.getenv("JWT_SECRET","development-secret-change-before-deploying")
hashing=PasswordHash.recommended()
app=FastAPI(title="PataPlug API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=[v.strip() for v in os.getenv("CORS_ORIGINS","http://localhost:5173").split(",")],allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
class Base(DeclarativeBase): pass
class User(Base):
 __tablename__="users"
 id:Mapped[int]=mapped_column(primary_key=True)
 name:Mapped[str]=mapped_column(String(120))
 email:Mapped[str]=mapped_column(String(255),unique=True,index=True)
 password_hash:Mapped[str]=mapped_column(String(255))
 role:Mapped[str]=mapped_column(String(20),default="customer")
 phone:Mapped[Optional[str]]=mapped_column(String(30),nullable=True)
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
 image_url:Mapped[Optional[str]]=mapped_column(Text,nullable=True)
 active:Mapped[bool]=mapped_column(Boolean,default=True)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class Order(Base):
 __tablename__="orders"
 id:Mapped[int]=mapped_column(primary_key=True)
 customer_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 provider_id:Mapped[int]=mapped_column(ForeignKey("users.id"))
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
 provider_id:Mapped[int]=mapped_column(ForeignKey("users.id"))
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
 if not u: raise HTTPException(401,"Account not found")
 return u
def roles(*allowed):
 def check(u:User=Depends(me)):
  if u.role not in allowed: raise HTTPException(403,"Permission denied")
  return u
 return check
def listing_out(x,d):
 owner=d.get(User,x.owner_id)
 return {"id":x.id,"owner_id":x.owner_id,"provider":owner.name if owner else "Provider","title":x.title,"description":x.description,"category":x.category,"kind":x.kind,"price":float(x.price),"location":x.location,"image_url":x.image_url}
class Register(BaseModel):
 name:str=Field(min_length=2,max_length=120)
 email:EmailStr
 password:str=Field(min_length=10,max_length=128)
 role:str="customer"
 phone:Optional[str]=None
class Login(BaseModel): email:EmailStr; password:str
class ListingIn(BaseModel):
 title:str=Field(min_length=3,max_length=180)
 description:str=""
 category:str
 kind:str="service"
 price:float=Field(ge=0)
 location:str="Kenya"
 image_url:Optional[str]=None
class OrderIn(BaseModel): listing_id:int; quantity:int=Field(1,ge=1,le=100); notes:str=""
class BookingIn(BaseModel): listing_id:int; scheduled_for:datetime; notes:str=""
class MessageIn(BaseModel): recipient_id:int; body:str=Field(min_length=1,max_length=4000)
class Status(BaseModel): status:str
@app.on_event("startup")
def startup(): Base.metadata.create_all(engine)
@app.get("/health")
def health(): return {"status":"ok","service":"PataPlug API"}
@app.post("/api/auth/register")
def register(x:Register,d:Session=Depends(session)):
 if x.role not in ("customer","provider"): raise HTTPException(400,"Invalid account type")
 email=x.email.lower()
 if d.query(User).filter_by(email=email).first(): raise HTTPException(409,"Email already registered")
 u=User(name=x.name.strip(),email=email,password_hash=hashing.hash(x.password),role=x.role,phone=x.phone)
 d.add(u);d.commit();d.refresh(u)
 return {"access_token":token(u),"user":{"id":u.id,"name":u.name,"email":u.email,"role":u.role}}
@app.post("/api/auth/login")
def login(x:Login,d:Session=Depends(session)):
 u=d.query(User).filter_by(email=x.email.lower()).first()
 if not u or not hashing.verify(x.password,u.password_hash): raise HTTPException(401,"Incorrect email or password")
 return {"access_token":token(u),"user":{"id":u.id,"name":u.name,"email":u.email,"role":u.role}}
@app.get("/api/auth/me")
def who(u:User=Depends(me)): return {"id":u.id,"name":u.name,"email":u.email,"role":u.role,"phone":u.phone}
@app.get("/api/categories")
def categories(): return ["Transport","Food & groceries","Shopping","Home services","Delivery","Travel","Healthcare","Jobs","Property","Education","Events","Beauty","Automotive","Professional services"]
@app.get("/api/listings")
def listings(q:str="",category:str="",d:Session=Depends(session)):
 z=d.query(Listing).filter(Listing.active.is_(True))
 if q:z=z.filter(or_(Listing.title.ilike(f"%{q}%"),Listing.description.ilike(f"%{q}%"),Listing.location.ilike(f"%{q}%")))
 if category:z=z.filter(Listing.category==category)
 return [listing_out(x,d) for x in z.order_by(Listing.created_at.desc()).limit(100).all()]
@app.post("/api/listings")
def add_listing(x:ListingIn,u:User=Depends(roles("provider","admin")),d:Session=Depends(session)):
 if x.kind not in ("service","product"):raise HTTPException(400,"Invalid listing type")
 a=Listing(owner_id=u.id,**x.model_dump());d.add(a);d.commit();d.refresh(a);return listing_out(a,d)
@app.get("/api/listings/mine")
def mine(u:User=Depends(me),d:Session=Depends(session)):
 return [listing_out(x,d) for x in d.query(Listing).filter_by(owner_id=u.id).all()]
@app.post("/api/orders")
def order(x:OrderIn,u:User=Depends(me),d:Session=Depends(session)):
 a=d.get(Listing,x.listing_id)
 if not a or not a.active:raise HTTPException(404,"Listing unavailable")
 if a.owner_id==u.id:raise HTTPException(400,"Cannot order your own listing")
 o=Order(customer_id=u.id,provider_id=a.owner_id,listing_id=a.id,quantity=x.quantity,total=float(a.price)*x.quantity,notes=x.notes)
 d.add(o);d.commit();d.refresh(o);return {"id":o.id,"status":o.status,"payment_status":o.payment_status,"total":float(o.total)}
@app.get("/api/orders")
def orders(u:User=Depends(me),d:Session=Depends(session)):
 rows=d.query(Order).filter(or_(Order.customer_id==u.id,Order.provider_id==u.id)).order_by(Order.created_at.desc()).all()
 return [{"id":o.id,"listing":d.get(Listing,o.listing_id).title,"quantity":o.quantity,"total":float(o.total),"status":o.status,"payment_status":o.payment_status} for o in rows]
@app.patch("/api/orders/{oid}")
def order_status(oid:int,x:Status,u:User=Depends(me),d:Session=Depends(session)):
 o=d.get(Order,oid)
 if not o or (u.id not in (o.customer_id,o.provider_id) and u.role!="admin"):raise HTTPException(404,"Order not found")
 if x.status not in ("accepted","processing","completed","cancelled"):raise HTTPException(400,"Invalid status")
 if u.id==o.customer_id and not (x.status=="cancelled" and o.status=="pending"):raise HTTPException(403,"Only provider can update order")
 o.status=x.status;d.commit();return {"id":o.id,"status":o.status}
@app.post("/api/bookings")
def book(x:BookingIn,u:User=Depends(me),d:Session=Depends(session)):
 a=d.get(Listing,x.listing_id)
 if not a or not a.active or a.owner_id==u.id:raise HTTPException(400,"Cannot book this listing")
 if x.scheduled_for.replace(tzinfo=None)<datetime.utcnow():raise HTTPException(400,"Choose a future date")
 b=Booking(customer_id=u.id,provider_id=a.owner_id,listing_id=a.id,scheduled_for=x.scheduled_for,notes=x.notes);d.add(b);d.commit();d.refresh(b)
 return {"id":b.id,"status":b.status}
@app.get("/api/bookings")
def bookings(u:User=Depends(me),d:Session=Depends(session)):
 return [{"id":b.id,"listing":d.get(Listing,b.listing_id).title,"scheduled_for":b.scheduled_for.isoformat(),"status":b.status} for b in d.query(Booking).filter(or_(Booking.customer_id==u.id,Booking.provider_id==u.id)).order_by(Booking.scheduled_for).all()]
@app.post("/api/messages")
def send(x:MessageIn,u:User=Depends(me),d:Session=Depends(session)):
 if not d.get(User,x.recipient_id) or x.recipient_id==u.id:raise HTTPException(400,"Invalid recipient")
 m=Message(sender_id=u.id,recipient_id=x.recipient_id,body=x.body);d.add(m);d.commit();d.refresh(m);return {"id":m.id}
@app.get("/api/messages")
def messages(u:User=Depends(me),d:Session=Depends(session)):
 rows=d.query(Message).filter(or_(Message.sender_id==u.id,Message.recipient_id==u.id)).order_by(Message.created_at.desc()).limit(100).all()
 return [{"id":m.id,"sender_id":m.sender_id,"sender":d.get(User,m.sender_id).name,"recipient_id":m.recipient_id,"body":m.body,"created_at":m.created_at.isoformat()} for m in rows]
@app.get("/api/admin/overview")
def admin(u:User=Depends(roles("admin")),d:Session=Depends(session)):
 return {"users":d.query(User).count(),"providers":d.query(User).filter_by(role="provider").count(),"listings":d.query(Listing).count(),"orders":d.query(Order).count(),"bookings":d.query(Booking).count()}

# Register Daraja routes and models before SQLAlchemy creates the schema.
from .mpesa import router as mpesa_router
app.include_router(mpesa_router)
