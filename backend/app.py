import base64,secrets
from datetime import datetime,timedelta,timezone
from typing import Optional
import httpx
from fastapi import FastAPI,Depends,HTTPException,Request,Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer,OAuth2PasswordRequestForm
from pydantic import BaseModel,EmailStr,Field
from pydantic_settings import BaseSettings
from jose import jwt,JWTError
from passlib.context import CryptContext
from sqlalchemy import create_engine,String,Integer,Float,Boolean,DateTime,ForeignKey,Text,select,func
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,sessionmaker,Session

class Settings(BaseSettings):
 DATABASE_URL:str="sqlite:///./pataplug.db"
 JWT_SECRET:str="replace-this-secret"
 FRONTEND_URL:str="http://localhost:5173"
 CORS_ORIGINS:str="http://localhost:5173"
 DARAJA_ENV:str="sandbox"
 DARAJA_CONSUMER_KEY:str=""
 DARAJA_CONSUMER_SECRET:str=""
 DARAJA_SHORTCODE:str=""
 DARAJA_PASSKEY:str=""
 DARAJA_CALLBACK_URL:str=""
 STRIPE_SECRET_KEY:str=""
 STRIPE_WEBHOOK_SECRET:str=""
 OPENROUTER_API_KEY:str=""
 NENVA_MODEL:str="openai/gpt-4o-mini"
 NENVA_BASE_URL:str="https://openrouter.ai/api/v1"
 ACCESS_TOKEN_MINUTES:int=10080
 class Config: env_file=".env"
cfg=Settings()
# Render may provide postgres:// or postgresql://; use the installed psycopg 3 driver explicitly.
database_url=cfg.DATABASE_URL
if database_url.startswith("postgres://"):
 database_url="postgresql+psycopg://"+database_url[len("postgres://"):]
elif database_url.startswith("postgresql://"):
 database_url="postgresql+psycopg://"+database_url[len("postgresql://"):]
engine=create_engine(database_url,pool_pre_ping=True,connect_args={"check_same_thread":False} if database_url.startswith("sqlite") else {})
DB=sessionmaker(bind=engine,autoflush=False,autocommit=False)
class Base(DeclarativeBase): pass
class User(Base):
 __tablename__="users"
 id:Mapped[int]=mapped_column(primary_key=True)
 name:Mapped[str]=mapped_column(String(120))
 email:Mapped[str]=mapped_column(String(255),unique=True,index=True)
 phone:Mapped[str]=mapped_column(String(30),default="")
 password_hash:Mapped[str]=mapped_column(String(255))
 role:Mapped[str]=mapped_column(String(20),default="customer")
 active:Mapped[bool]=mapped_column(Boolean,default=True)
 created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Provider(Base):
 __tablename__="providers"
 id:Mapped[int]=mapped_column(primary_key=True)
 user_id:Mapped[int]=mapped_column(ForeignKey("users.id"),unique=True)
 service:Mapped[str]=mapped_column(String(30),index=True)
 business_name:Mapped[str]=mapped_column(String(160))
 county:Mapped[str]=mapped_column(String(80),default="")
 description:Mapped[str]=mapped_column(Text,default="")
 approved:Mapped[bool]=mapped_column(Boolean,default=False)
 available:Mapped[bool]=mapped_column(Boolean,default=True)
class RequestRecord(Base):
 __tablename__="service_requests"
 id:Mapped[int]=mapped_column(primary_key=True)
 reference:Mapped[str]=mapped_column(String(40),unique=True,index=True)
 customer_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 service:Mapped[str]=mapped_column(String(30),index=True)
 title:Mapped[str]=mapped_column(String(180))
 description:Mapped[str]=mapped_column(Text,default="")
 pickup:Mapped[str]=mapped_column(String(255),default="")
 destination:Mapped[str]=mapped_column(String(255),default="")
 amount:Mapped[float]=mapped_column(Float,default=0)
 status:Mapped[str]=mapped_column(String(24),default="requested")
 provider_id:Mapped[Optional[int]]=mapped_column(ForeignKey("users.id"),nullable=True)
 created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Payment(Base):
 __tablename__="payments"
 id:Mapped[int]=mapped_column(primary_key=True)
 reference:Mapped[str]=mapped_column(String(50),unique=True,index=True)
 user_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 request_id:Mapped[Optional[int]]=mapped_column(ForeignKey("service_requests.id"),nullable=True)
 provider:Mapped[str]=mapped_column(String(20))
 provider_reference:Mapped[str]=mapped_column(String(120),default="")
 amount:Mapped[float]=mapped_column(Float)
 phone:Mapped[str]=mapped_column(String(30),default="")
 status:Mapped[str]=mapped_column(String(20),default="pending")
 raw_response:Mapped[str]=mapped_column(Text,default="")
 created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Ledger(Base):
 __tablename__="wallet_ledger"
 id:Mapped[int]=mapped_column(primary_key=True)
 user_id:Mapped[int]=mapped_column(ForeignKey("users.id"),index=True)
 payment_id:Mapped[Optional[int]]=mapped_column(ForeignKey("payments.id"),nullable=True)
 entry_type:Mapped[str]=mapped_column(String(12))
 amount:Mapped[float]=mapped_column(Float)
 reference:Mapped[str]=mapped_column(String(60),unique=True)
 note:Mapped[str]=mapped_column(String(180),default="")
 created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
Base.metadata.create_all(engine)
pwd=CryptContext(schemes=["bcrypt"],deprecated="auto")
oauth=OAuth2PasswordBearer(tokenUrl="/api/auth/token")
app=FastAPI(title="PataPlug API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in cfg.CORS_ORIGINS.split(",")],allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
def db():
 s=DB()
 try: yield s
 finally:s.close()
def make_token(u):
 return jwt.encode({"sub":str(u.id),"role":u.role,"exp":datetime.now(timezone.utc)+timedelta(minutes=cfg.ACCESS_TOKEN_MINUTES)},cfg.JWT_SECRET,algorithm="HS256")
def me(token:str=Depends(oauth),s:Session=Depends(db)):
 try: uid=int(jwt.decode(token,cfg.JWT_SECRET,algorithms=["HS256"])["sub"])
 except Exception: raise HTTPException(401,"Invalid or expired session")
 u=s.get(User,uid)
 if not u or not u.active:raise HTTPException(401,"Account unavailable")
 return u
def allow(*roles):
 def dep(u:User=Depends(me)):
  if u.role not in roles:raise HTTPException(403,"Permission denied")
  return u
 return dep
class Register(BaseModel):
 name:str=Field(min_length=2,max_length=120);email:EmailStr;phone:str;password:str=Field(min_length=10);role:str="customer"
class RequestIn(BaseModel):
 service:str;title:str;description:str="";pickup:str="";destination:str="";amount:float=Field(default=0,ge=0,le=10000000)
class ProviderIn(BaseModel):
 service:str;business_name:str;county:str="";description:str=""
class PayIn(BaseModel):
 amount:float=Field(gt=0,le=1000000);phone:str="";request_id:Optional[int]=None;provider:str="mpesa"
class ChatIn(BaseModel):
 message:str;history:list[dict]=[]
SERVICES=[("pdrive","PDrive","Rides and car hire"),("pfood","PFood","Restaurants and food delivery"),("psend","PSend","Parcel and courier"),("pmart","PMart","Marketplace and shopping"),("ppay","PPay","Payments and wallet"),("pfix","PFix","Repairs and home services"),("pstay","PStay","Hotels and accommodation"),("pbook","PBook","Appointments"),("pchat","PChat","Messaging and calls"),("pevents","PEvents","Events and tickets"),("phome","PHome","Property and rentals"),("pwork","PWork","Jobs and gigs"),("plearn","PLearn","Courses and tutors"),("ptravel","PTravel","Travel and experiences"),("phealth","PHealth","Healthcare discovery"),("nenva","Nenva AI","Intelligent assistant")]
@app.get("/health")
def health():return {"ok":True,"service":"PataPlug API"}
@app.get("/api/services")
def services():return [{"id":a,"name":b,"description":c} for a,b,c in SERVICES]
@app.post("/api/auth/register")
def register(d:Register,s:Session=Depends(db)):
 if d.role not in ("customer","provider","driver","business"):raise HTTPException(400,"Invalid role")
 if s.scalar(select(User).where(User.email==d.email.lower())):raise HTTPException(409,"Email already registered")
 u=User(name=d.name,email=d.email.lower(),phone=d.phone,password_hash=pwd.hash(d.password),role=d.role);s.add(u);s.commit();s.refresh(u)
 return {"access_token":make_token(u),"token_type":"bearer","user":{"id":u.id,"name":u.name,"email":u.email,"role":u.role}}
@app.post("/api/auth/token")
def login(f:OAuth2PasswordRequestForm=Depends(),s:Session=Depends(db)):
 u=s.scalar(select(User).where(User.email==f.username.lower()))
 if not u or not pwd.verify(f.password,u.password_hash):raise HTTPException(401,"Incorrect email or password")
 return {"access_token":make_token(u),"token_type":"bearer"}
@app.get("/api/auth/me")
def who(u:User=Depends(me)):return {"id":u.id,"name":u.name,"email":u.email,"phone":u.phone,"role":u.role}
@app.post("/api/providers")
def provider(d:ProviderIn,u:User=Depends(allow("provider","business")),s:Session=Depends(db)):
 p=s.scalar(select(Provider).where(Provider.user_id==u.id))
 if not p:p=Provider(user_id=u.id,service=d.service,business_name=d.business_name,county=d.county,description=d.description);s.add(p)
 else:p.service=d.service;p.business_name=d.business_name;p.county=d.county;p.description=d.description
 s.commit();return {"submitted":True,"approved":p.approved}
@app.get("/api/providers")
def providers(service:str="",county:str="",s:Session=Depends(db)):
 q=select(Provider).where(Provider.approved==True,Provider.available==True)
 if service:q=q.where(Provider.service==service)
 if county:q=q.where(Provider.county.ilike("%"+county+"%"))
 return [{"id":p.id,"user_id":p.user_id,"service":p.service,"business_name":p.business_name,"county":p.county,"description":p.description} for p in s.scalars(q.limit(100))]
def out(r):return {"id":r.id,"reference":r.reference,"service":r.service,"title":r.title,"description":r.description,"pickup":r.pickup,"destination":r.destination,"amount":r.amount,"status":r.status,"created_at":r.created_at.isoformat()}
@app.post("/api/requests")
def create_request(d:RequestIn,u:User=Depends(me),s:Session=Depends(db)):
 if d.service not in [x[0] for x in SERVICES if x[0]!="nenva"]:raise HTTPException(400,"Unknown service")
 r=RequestRecord(reference="PP-"+secrets.token_hex(5).upper(),customer_id=u.id,service=d.service,title=d.title,description=d.description,pickup=d.pickup,destination=d.destination,amount=d.amount);s.add(r);s.commit();s.refresh(r);return out(r)
@app.get("/api/requests")
def requests(u:User=Depends(me),s:Session=Depends(db)):
 q=select(RequestRecord) if u.role in ("admin","provider","driver","business") else select(RequestRecord).where(RequestRecord.customer_id==u.id)
 return [out(r) for r in s.scalars(q.order_by(RequestRecord.created_at.desc()).limit(150))]
@app.patch("/api/requests/{rid}/status")
def request_status(rid:int,status:str,u:User=Depends(allow("admin","provider","driver","business")),s:Session=Depends(db)):
 r=s.get(RequestRecord,rid)
 if not r:raise HTTPException(404,"Request not found")
 if status not in ("accepted","in_progress","completed","cancelled","rejected"):raise HTTPException(400,"Invalid status")
 if u.role!="admin" and r.provider_id not in (None,u.id):raise HTTPException(403,"Not assigned")
 r.status=status
 if u.role!="admin":r.provider_id=u.id
 s.commit();return out(r)
def daraja():
 auth=base64.b64encode((cfg.DARAJA_CONSUMER_KEY+":"+cfg.DARAJA_CONSUMER_SECRET).encode()).decode()
 base="https://sandbox.safaricom.co.ke" if cfg.DARAJA_ENV=="sandbox" else "https://api.safaricom.co.ke"
 x=httpx.get(base+"/oauth/v1/generate?grant_type=client_credentials",headers={"Authorization":"Basic "+auth},timeout=20);x.raise_for_status()
 return x.json()["access_token"],base
@app.post("/api/payments/checkout")
def checkout(d:PayIn,u:User=Depends(me),s:Session=Depends(db)):
 if d.provider not in ("mpesa","card"):raise HTTPException(400,"Use mpesa or card")
 req=s.get(RequestRecord,d.request_id) if d.request_id else None
 if d.request_id and (not req or req.customer_id!=u.id and u.role!="admin"):raise HTTPException(404,"Request not found")
 ref="PAY-"+secrets.token_hex(6).upper()
 p=Payment(reference=ref,user_id=u.id,request_id=req.id if req else None,provider=d.provider,amount=d.amount,phone=d.phone);s.add(p);s.commit();s.refresh(p)
 if d.provider=="mpesa":
  if not all([cfg.DARAJA_CONSUMER_KEY,cfg.DARAJA_CONSUMER_SECRET,cfg.DARAJA_SHORTCODE,cfg.DARAJA_PASSKEY,cfg.DARAJA_CALLBACK_URL]):raise HTTPException(503,"Daraja credentials and public callback URL are required")
  try:
   access,base=daraja();stamp=datetime.now().strftime("%Y%m%d%H%M%S");password=base64.b64encode((cfg.DARAJA_SHORTCODE+cfg.DARAJA_PASSKEY+stamp).encode()).decode()
   phone=d.phone.replace("+","");phone="254"+phone.lstrip("0") if phone.startswith("0") else phone
   body={"BusinessShortCode":cfg.DARAJA_SHORTCODE,"Password":password,"Timestamp":stamp,"TransactionType":"CustomerPayBillOnline","Amount":int(round(d.amount)),"PartyA":phone,"PartyB":cfg.DARAJA_SHORTCODE,"PhoneNumber":phone,"CallBackURL":cfg.DARAJA_CALLBACK_URL,"AccountReference":ref,"TransactionDesc":"PataPlug payment"}
   res=httpx.post(base+"/mpesa/stkpush/v1/processrequest",json=body,headers={"Authorization":"Bearer "+access},timeout=30);res.raise_for_status();payload=res.json();p.raw_response=str(payload);p.provider_reference=payload.get("CheckoutRequestID","");s.commit()
   if payload.get("ResponseCode")!="0":p.status="failed";s.commit();raise HTTPException(502,"STK push rejected")
   return {"reference":ref,"status":"pending","message":"Approve the STK prompt on your phone."}
  except HTTPException:raise
  except Exception:p.status="failed";s.commit();raise HTTPException(502,"Daraja request failed")
 if not cfg.STRIPE_SECRET_KEY:raise HTTPException(503,"Stripe is not configured")
 try:
  import stripe
  stripe.api_key=cfg.STRIPE_SECRET_KEY
  session=stripe.checkout.Session.create(mode="payment",success_url=cfg.FRONTEND_URL+"/?payment=return&ref="+ref,cancel_url=cfg.FRONTEND_URL+"/?payment=cancelled",line_items=[{"price_data":{"currency":"kes","product_data":{"name":"PataPlug payment"},"unit_amount":int(round(d.amount*100))},"quantity":1}],metadata={"payment_reference":ref})
  p.provider_reference=session.id;s.commit();return {"reference":ref,"status":"pending","checkout_url":session.url}
 except Exception:raise HTTPException(502,"Stripe checkout failed")
@app.post("/api/payments/mpesa/callback")
async def mpesa_callback(request:Request,s:Session=Depends(db)):
 body=await request.json();stk=body.get("Body",{}).get("stkCallback",{});p=s.scalar(select(Payment).where(Payment.provider_reference==stk.get("CheckoutRequestID","")))
 if p:
  if int(stk.get("ResultCode",1))==0:
   p.status="paid";items=stk.get("CallbackMetadata",{}).get("Item",[]);receipt=next((i.get("Value") for i in items if i.get("Name")=="MpesaReceiptNumber"),"")
   if receipt:p.provider_reference=str(receipt)
   if not s.scalar(select(Ledger).where(Ledger.reference==p.reference)):s.add(Ledger(user_id=p.user_id,payment_id=p.id,entry_type="credit",amount=p.amount,reference=p.reference,note="Verified M-Pesa payment"))
   if p.request_id:s.get(RequestRecord,p.request_id).status="paid"
  else:p.status="failed"
  p.raw_response=str(body);s.commit()
 return {"ResultCode":0,"ResultDesc":"Accepted"}
@app.post("/api/payments/stripe/webhook")
async def stripe_webhook(request:Request,s:Session=Depends(db),sig:Optional[str]=Header(default=None,alias="Stripe-Signature")):
 if not cfg.STRIPE_WEBHOOK_SECRET:raise HTTPException(503,"Webhook secret not configured")
 import stripe
 try:event=stripe.Webhook.construct_event(await request.body(),sig,cfg.STRIPE_WEBHOOK_SECRET)
 except Exception:raise HTTPException(400,"Invalid webhook signature")
 if event["type"]=="checkout.session.completed":
  obj=event["data"]["object"];p=s.scalar(select(Payment).where(Payment.reference==obj.get("metadata",{}).get("payment_reference")))
  if p and p.status!="paid":
   p.status="paid";p.provider_reference=obj.get("payment_intent","");s.add(Ledger(user_id=p.user_id,payment_id=p.id,entry_type="credit",amount=p.amount,reference=p.reference,note="Verified card payment"))
   if p.request_id:s.get(RequestRecord,p.request_id).status="paid"
   s.commit()
 return {"received":True}
@app.get("/api/payments/{ref}")
def payment_status(ref:str,u:User=Depends(me),s:Session=Depends(db)):
 p=s.scalar(select(Payment).where(Payment.reference==ref,Payment.user_id==u.id))
 if not p:raise HTTPException(404,"Payment not found")
 return {"reference":p.reference,"provider":p.provider,"amount":p.amount,"status":p.status}
@app.get("/api/wallet")
def wallet(u:User=Depends(me),s:Session=Depends(db)):
 rows=list(s.scalars(select(Ledger).where(Ledger.user_id==u.id).order_by(Ledger.created_at.desc()).limit(100)))
 return {"balance":round(sum(x.amount if x.entry_type=="credit" else -x.amount for x in rows),2),"currency":"KES","transactions":[{"type":x.entry_type,"amount":x.amount,"reference":x.reference,"note":x.note,"created_at":x.created_at.isoformat()} for x in rows]}
@app.post("/api/nenva/chat")
async def nenva(d:ChatIn,u:User=Depends(me)):
 if not cfg.OPENROUTER_API_KEY:raise HTTPException(503,"Nenva needs OPENROUTER_API_KEY")
 system="You are Nenva, PataPlug's assistant for a Kenyan multi-service platform: rides, food, parcels, shopping, payments, repairs, stays, appointments, messaging, events, property, jobs, learning, travel and healthcare discovery. Be useful and concise. Never claim you completed bookings, payments, transfers, account changes or contacted anyone. Direct the user to the relevant PataPlug flow to complete actions."
 msgs=[{"role":"system","content":system}]+[{"role":m.get("role","user"),"content":str(m.get("content",""))[:4000]} for m in d.history[-10:]]+[{"role":"user","content":d.message[:4000]}]
 async with httpx.AsyncClient(timeout=45) as c:r=await c.post(cfg.NENVA_BASE_URL.rstrip("/")+"/chat/completions",headers={"Authorization":"Bearer "+cfg.OPENROUTER_API_KEY,"Content-Type":"application/json","HTTP-Referer":cfg.FRONTEND_URL,"X-Title":"PataPlug"},json={"model":cfg.NENVA_MODEL,"messages":msgs})
 if r.status_code>=400:raise HTTPException(502,"Nenva provider error")
 return {"reply":r.json()["choices"][0]["message"]["content"]}
@app.get("/api/admin/overview")
def admin_overview(u:User=Depends(allow("admin")),s:Session=Depends(db)):
 return {"users":s.scalar(select(func.count(User.id))) or 0,"requests":s.scalar(select(func.count(RequestRecord.id))) or 0,"payments":s.scalar(select(func.count(Payment.id))) or 0,"paid_volume":s.scalar(select(func.coalesce(func.sum(Payment.amount),0)).where(Payment.status=="paid")) or 0,"pending_providers":s.scalar(select(func.count(Provider.id)).where(Provider.approved==False)) or 0}
@app.get("/api/admin/providers")
def admin_providers(u:User=Depends(allow("admin")),s:Session=Depends(db)):
 return [{"id":p.id,"user_id":p.user_id,"service":p.service,"business_name":p.business_name,"county":p.county,"approved":p.approved} for p in s.scalars(select(Provider).limit(200))]
@app.patch("/api/admin/providers/{pid}/approve")
def approve(pid:int,approved:bool=True,u:User=Depends(allow("admin")),s:Session=Depends(db)):
 p=s.get(Provider,pid)
 if not p:raise HTTPException(404,"Provider not found")
 p.approved=approved;s.commit();return {"id":pid,"approved":approved}
@app.get("/api/admin/payments")
def admin_payments(u:User=Depends(allow("admin")),s:Session=Depends(db)):
 return [{"reference":p.reference,"user_id":p.user_id,"provider":p.provider,"amount":p.amount,"status":p.status} for p in s.scalars(select(Payment).order_by(Payment.created_at.desc()).limit(200))]
