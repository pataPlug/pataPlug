from datetime import datetime, timedelta, timezone
from decimal import Decimal
import os, uuid
import jwt
from pwdlib import PasswordHash
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import create_engine, String, Integer, Boolean, DateTime, ForeignKey, Numeric, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker, Session

DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./pataplug.db")
connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {}
engine=create_engine(DATABASE_URL,pool_pre_ping=True,connect_args=connect_args)
SessionLocal=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
SECRET=os.getenv("JWT_SECRET","local-development-secret-change-before-deploy")
EXPIRE=int(os.getenv("JWT_EXPIRE_MINUTES","10080"))
ADMIN_EMAIL=os.getenv("ADMIN_EMAIL","").strip().lower()
passwords=PasswordHash.recommended()
bearer=HTTPBearer(auto_error=False)

class Base(DeclarativeBase): pass
class User(Base):
    __tablename__="users"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    name:Mapped[str]=mapped_column(String(120))
    email:Mapped[str]=mapped_column(String(255),unique=True,index=True)
    phone:Mapped[str|None]=mapped_column(String(30),nullable=True)
    password_hash:Mapped[str]=mapped_column(String(255))
    role:Mapped[str]=mapped_column(String(20),default="customer")
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Product(Base):
    __tablename__="products"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    seller_id:Mapped[str|None]=mapped_column(ForeignKey("users.id"),nullable=True)
    name:Mapped[str]=mapped_column(String(180))
    category:Mapped[str]=mapped_column(String(60),index=True)
    description:Mapped[str]=mapped_column(Text,default="")
    image_url:Mapped[str]=mapped_column(Text,default="")
    price:Mapped[Decimal]=mapped_column(Numeric(12,2))
    stock:Mapped[int]=mapped_column(Integer,default=0)
    active:Mapped[bool]=mapped_column(Boolean,default=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Order(Base):
    __tablename__="orders"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    order_number:Mapped[str]=mapped_column(String(24),unique=True,index=True)
    customer_id:Mapped[str]=mapped_column(ForeignKey("users.id"))
    total:Mapped[Decimal]=mapped_column(Numeric(12,2))
    payment_method:Mapped[str]=mapped_column(String(30))
    payment_status:Mapped[str]=mapped_column(String(30),default="pending")
    status:Mapped[str]=mapped_column(String(30),default="received")
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class OrderItem(Base):
    __tablename__="order_items"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    order_id:Mapped[str]=mapped_column(ForeignKey("orders.id"))
    product_id:Mapped[str]=mapped_column(ForeignKey("products.id"))
    product_name:Mapped[str]=mapped_column(String(180))
    quantity:Mapped[int]=mapped_column(Integer)
    unit_price:Mapped[Decimal]=mapped_column(Numeric(12,2))
class Ride(Base):
    __tablename__="rides"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    customer_id:Mapped[str]=mapped_column(ForeignKey("users.id"))
    driver_id:Mapped[str|None]=mapped_column(ForeignKey("users.id"),nullable=True)
    pickup:Mapped[str]=mapped_column(String(255))
    destination:Mapped[str]=mapped_column(String(255))
    ride_type:Mapped[str]=mapped_column(String(40))
    status:Mapped[str]=mapped_column(String(30),default="requested")
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Payment(Base):
    __tablename__="payments"
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=lambda:str(uuid.uuid4()))
    user_id:Mapped[str]=mapped_column(ForeignKey("users.id"))
    order_id:Mapped[str|None]=mapped_column(ForeignKey("orders.id"),nullable=True)
    amount:Mapped[Decimal]=mapped_column(Numeric(12,2))
    currency:Mapped[str]=mapped_column(String(3),default="KES")
    method:Mapped[str]=mapped_column(String(30))
    status:Mapped[str]=mapped_column(String(30),default="pending")
    provider_reference:Mapped[str|None]=mapped_column(String(120),nullable=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)

Base.metadata.create_all(engine)
def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()
def token_for(user):
    now=datetime.now(timezone.utc)
    return jwt.encode({"sub":user.id,"role":user.role,"iat":now,"exp":now+timedelta(minutes=EXPIRE)},SECRET,algorithm="HS256")
def current_user(c:HTTPAuthorizationCredentials|None=Depends(bearer),s:Session=Depends(db)):
    if not c: raise HTTPException(401,"Sign in is required.")
    try: uid=jwt.decode(c.credentials,SECRET,algorithms=["HS256"])["sub"]
    except Exception: raise HTTPException(401,"Session expired. Please sign in again.")
    user=s.get(User,uid)
    if not user: raise HTTPException(401,"Account not found.")
    return user
def roles(*allowed):
    def check(u:User=Depends(current_user)):
        if u.role not in allowed: raise HTTPException(403,"You do not have permission for this workspace.")
        return u
    return check
def user_out(u): return {"id":u.id,"name":u.name,"email":u.email,"phone":u.phone,"role":u.role}
def product_out(p): return {"id":p.id,"name":p.name,"category":p.category,"description":p.description,"image_url":p.image_url,"price":float(p.price),"stock":p.stock,"seller_id":p.seller_id}
app=FastAPI(title=os.getenv("APP_NAME","PataPlug API"),version="1.0.0")
origins=[x.strip() for x in os.getenv("FRONTEND_ORIGINS","http://localhost:5173").split(",") if x.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
@app.get("/health")
def health(): return {"status":"ok","service":"PataPlug API"}
@app.get("/api/v1/platform")
def platform(): return {"name":"PataPlug","country":"Kenya","currency":"KES","modules":["pay","move","commerce"]}
class Register(BaseModel):
    name:str=Field(min_length=2,max_length=120)
    email:EmailStr
    password:str=Field(min_length=10,max_length=128)
    phone:str|None=None
    role:str="customer"
class Login(BaseModel):
    email:EmailStr
    password:str
@app.post("/api/v1/auth/register")
def register(body:Register,s:Session=Depends(db)):
    email=str(body.email).lower()
    if s.query(User).filter_by(email=email).first(): raise HTTPException(409,"An account with this email already exists.")
    if body.role not in ("customer","seller","driver"): raise HTTPException(400,"Choose a valid account type.")
    assigned_role="admin" if ADMIN_EMAIL and email==ADMIN_EMAIL else body.role
    u=User(name=body.name.strip(),email=email,phone=body.phone,password_hash=passwords.hash(body.password),role=assigned_role)
    s.add(u);s.commit();s.refresh(u)
    return {"access_token":token_for(u),"token_type":"bearer","user":user_out(u)}
@app.post("/api/v1/auth/login")
def login(body:Login,s:Session=Depends(db)):
    u=s.query(User).filter_by(email=str(body.email).lower()).first()
    if not u or not passwords.verify(body.password,u.password_hash): raise HTTPException(401,"Email or password is incorrect.")
    return {"access_token":token_for(u),"token_type":"bearer","user":user_out(u)}
@app.get("/api/v1/auth/me")
def me(u:User=Depends(current_user)): return user_out(u)
@app.get("/api/v1/products")
def products(category:str|None=None,q:str|None=None,s:Session=Depends(db)):
    query=s.query(Product).filter_by(active=True)
    if category and category!="All": query=query.filter(Product.category==category)
    if q: query=query.filter(Product.name.ilike(f"%{q}%"))
    found=query.order_by(Product.created_at.desc()).limit(100).all()
    if not found:
        return []
    return [product_out(p) for p in found]
class ProductCreate(BaseModel):
    name:str=Field(min_length=2,max_length=180)
    category:str=Field(min_length=2,max_length=60)
    description:str=""
    image_url:str=""
    price:Decimal=Field(gt=0)
    stock:int=Field(ge=0)
@app.post("/api/v1/seller/products")
def create_product(body:ProductCreate,u:User=Depends(roles("seller","admin")),s:Session=Depends(db)):
    p=Product(seller_id=u.id,**body.model_dump());s.add(p);s.commit();s.refresh(p);return product_out(p)
@app.get("/api/v1/seller/products")
def seller_products(u:User=Depends(roles("seller","admin")),s:Session=Depends(db)):
    return [product_out(p) for p in s.query(Product).filter_by(seller_id=u.id).all()]
class CartLine(BaseModel):
    product_id:str
    quantity:int=Field(ge=1,le=50)
class Checkout(BaseModel):
    items:list[CartLine]=Field(min_length=1)
    payment_method:str="M-Pesa"
    phone:str|None=None
@app.post("/api/v1/orders")
def checkout(body:Checkout,u:User=Depends(current_user),s:Session=Depends(db)):
    if body.payment_method not in ("M-Pesa","Card"): raise HTTPException(400,"Unsupported payment method.")
    ids=[x.product_id for x in body.items]
    if len(ids)!=len(set(ids)): raise HTTPException(400,"Duplicate cart lines are not allowed.")
    found={p.id:p for p in s.query(Product).filter(Product.id.in_(ids),Product.active==True).with_for_update().all()}
    if len(found)!=len(ids): raise HTTPException(400,"One or more products are no longer available.")
    total=Decimal("0")
    for line in body.items:
        p=found[line.product_id]
        if p.stock<line.quantity: raise HTTPException(409,f"Insufficient stock for {p.name}.")
        total+=p.price*line.quantity
    order=Order(order_number="PP"+uuid.uuid4().hex[:10].upper(),customer_id=u.id,total=total,payment_method=body.payment_method)
    s.add(order);s.flush()
    for line in body.items:
        p=found[line.product_id];p.stock-=line.quantity
        s.add(OrderItem(order_id=order.id,product_id=p.id,product_name=p.name,quantity=line.quantity,unit_price=p.price))
    payment=Payment(user_id=u.id,order_id=order.id,amount=total,method=body.payment_method)
    s.add(payment);s.commit();s.refresh(order)
    return {"id":order.id,"order_number":order.order_number,"total":float(total),"status":order.status,"payment_status":order.payment_status,"payment_id":payment.id}
@app.get("/api/v1/orders")
def my_orders(u:User=Depends(current_user),s:Session=Depends(db)):
    return [{"id":o.id,"order_number":o.order_number,"total":float(o.total),"status":o.status,"payment_status":o.payment_status,"created_at":o.created_at.isoformat()} for o in s.query(Order).filter_by(customer_id=u.id).order_by(Order.created_at.desc()).limit(100)]
class RideCreate(BaseModel):
    pickup:str=Field(min_length=2,max_length=255)
    destination:str=Field(min_length=2,max_length=255)
    ride_type:str="Standard"
@app.post("/api/v1/rides")
def request_ride(body:RideCreate,u:User=Depends(current_user),s:Session=Depends(db)):
    r=Ride(customer_id=u.id,**body.model_dump());s.add(r);s.commit();s.refresh(r)
    return {"id":r.id,"pickup":r.pickup,"destination":r.destination,"ride_type":r.ride_type,"status":r.status,"created_at":r.created_at.isoformat()}
@app.get("/api/v1/rides")
def my_rides(u:User=Depends(current_user),s:Session=Depends(db)):
    return [{"id":r.id,"pickup":r.pickup,"destination":r.destination,"ride_type":r.ride_type,"status":r.status} for r in s.query(Ride).filter_by(customer_id=u.id).order_by(Ride.created_at.desc()).limit(100)]
@app.get("/api/v1/driver/rides")
def driver_rides(u:User=Depends(roles("driver","admin")),s:Session=Depends(db)):
    return [{"id":r.id,"pickup":r.pickup,"destination":r.destination,"ride_type":r.ride_type,"status":r.status} for r in s.query(Ride).filter_by(status="requested").all()]
class RideStatus(BaseModel): status:str
@app.patch("/api/v1/driver/rides/{ride_id}")
def update_ride(ride_id:str,body:RideStatus,u:User=Depends(roles("driver","admin")),s:Session=Depends(db)):
    if body.status not in ("accepted","arriving","in_progress","completed","cancelled"): raise HTTPException(400,"Invalid trip status.")
    r=s.get(Ride,ride_id)
    if not r: raise HTTPException(404,"Ride not found.")
    if r.driver_id and r.driver_id!=u.id: raise HTTPException(409,"Ride already assigned.")
    if body.status=="accepted": r.driver_id=u.id
    r.status=body.status;s.commit();return {"id":r.id,"status":r.status}
@app.get("/api/v1/admin/overview")
def admin_overview(u:User=Depends(roles("admin")),s:Session=Depends(db)):
    return {"customers":s.query(User).filter_by(role="customer").count(),"sellers":s.query(User).filter_by(role="seller").count(),"drivers":s.query(User).filter_by(role="driver").count(),"products":s.query(Product).count(),"orders":s.query(Order).count(),"rides":s.query(Ride).count(),"payments_pending":s.query(Payment).filter_by(status="pending").count()}
@app.get("/api/v1/admin/payments")
def admin_payments(u:User=Depends(roles("admin")),s:Session=Depends(db)):
    return [{"id":p.id,"amount":float(p.amount),"currency":p.currency,"method":p.method,"status":p.status,"created_at":p.created_at.isoformat()} for p in s.query(Payment).order_by(Payment.created_at.desc()).limit(100)]
