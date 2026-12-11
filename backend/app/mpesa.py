"""Safaricom Daraja integration: STK Push (customer-to-business), C2B callbacks and B2C payouts.
All credentials are server-side environment variables. Never expose them to the browser.
"""
import os,base64
from datetime import datetime,timezone
from decimal import Decimal
import httpx
from fastapi import APIRouter,Depends,HTTPException,Request
from pydantic import BaseModel,Field
from sqlalchemy import String,Numeric,DateTime,Text,Integer
from sqlalchemy.orm import Mapped,mapped_column
from .main import Base,session,me,roles,User,Order
router=APIRouter(prefix="/api/payments/mpesa",tags=["M-Pesa"])
class MpesaPayment(Base):
 __tablename__="mpesa_payments"
 id:Mapped[int]=mapped_column(primary_key=True)
 user_id:Mapped[int]=mapped_column(Integer,index=True)
 order_id:Mapped[int|None]=mapped_column(Integer,nullable=True,index=True)
 merchant_request_id:Mapped[str|None]=mapped_column(String(120),nullable=True,index=True)
 checkout_request_id:Mapped[str|None]=mapped_column(String(120),nullable=True,unique=True)
 phone:Mapped[str]=mapped_column(String(20))
 amount:Mapped[Decimal]=mapped_column(Numeric(12,2))
 account_reference:Mapped[str]=mapped_column(String(80))
 description:Mapped[str]=mapped_column(String(180))
 status:Mapped[str]=mapped_column(String(24),default="pending",index=True)
 mpesa_receipt:Mapped[str|None]=mapped_column(String(80),nullable=True,index=True)
 result_code:Mapped[str|None]=mapped_column(String(30),nullable=True)
 result_description:Mapped[str|None]=mapped_column(Text,nullable=True)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
 updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),onupdate=lambda:datetime.now(timezone.utc))
class C2BPayment(Base):
 __tablename__="mpesa_c2b_payments"
 id:Mapped[int]=mapped_column(primary_key=True)
 transaction_id:Mapped[str]=mapped_column(String(80),unique=True,index=True)
 amount:Mapped[Decimal]=mapped_column(Numeric(12,2))
 phone:Mapped[str]=mapped_column(String(20))
 bill_reference:Mapped[str]=mapped_column(String(100),default="")
 business_shortcode:Mapped[str]=mapped_column(String(30),default="")
 raw_payload:Mapped[str]=mapped_column(Text,default="")
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class B2CPayout(Base):
 __tablename__="mpesa_b2c_payouts"
 id:Mapped[int]=mapped_column(primary_key=True)
 user_id:Mapped[int]=mapped_column(Integer,index=True)
 phone:Mapped[str]=mapped_column(String(20))
 amount:Mapped[Decimal]=mapped_column(Numeric(12,2))
 conversation_id:Mapped[str|None]=mapped_column(String(120),nullable=True,index=True)
 originator_conversation_id:Mapped[str|None]=mapped_column(String(120),nullable=True)
 status:Mapped[str]=mapped_column(String(24),default="submitted")
 result_code:Mapped[str|None]=mapped_column(String(30),nullable=True)
 result_description:Mapped[str|None]=mapped_column(Text,nullable=True)
 receipt:Mapped[str|None]=mapped_column(String(80),nullable=True)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class StkRequest(BaseModel):
 phone:str=Field(min_length=10,max_length=15)
 amount:Decimal=Field(gt=0,le=250000)
 account_reference:str=Field(min_length=1,max_length=80)
 description:str=Field(default="PataPlug payment",max_length=180)
 order_id:int|None=None
class B2CRequest(BaseModel):
 phone:str=Field(min_length=10,max_length=15)
 amount:Decimal=Field(gt=0,le=250000)
 remarks:str=Field(default="PataPlug provider payout",max_length=100)
 occasion:str=Field(default="Provider payout",max_length=100)
def cfg(k,default=""):
 return os.getenv(k,default).strip()
def base_url():
 return "https://api.safaricom.co.ke" if cfg("MPESA_ENV","sandbox").lower()=="production" else "https://sandbox.safaricom.co.ke"
def phone_number(raw):
 n="".join(c for c in raw if c.isdigit())
 if n.startswith("0") and len(n)==10:n="254"+n[1:]
 if n.startswith("7") or n.startswith("1"):n="254"+n
 if not n.startswith("254") or len(n)!=12:raise HTTPException(400,"Enter a valid Kenyan M-Pesa number, e.g. 0712345678")
 return n
async def access_token():
 key,secret=cfg("MPESA_CONSUMER_KEY"),cfg("MPESA_CONSUMER_SECRET")
 if not key or not secret:raise HTTPException(503,"M-Pesa is not configured: missing consumer credentials")
 async with httpx.AsyncClient(timeout=25) as c:
  r=await c.get(base_url()+"/oauth/v1/generate?grant_type=client_credentials",auth=(key,secret))
 if r.status_code>=400:raise HTTPException(502,"Safaricom authentication failed")
 return r.json().get("access_token")
def stk_password(shortcode,passkey,timestamp):
 return base64.b64encode(f"{shortcode}{passkey}{timestamp}".encode()).decode()
@router.post("/stk")
async def stk(x:StkRequest,u:User=Depends(me),d=Depends(session)):
 if x.amount != x.amount.to_integral_value():raise HTTPException(400,"M-Pesa payments must be whole Kenyan shillings")
 if x.order_id:
  order=d.get(Order,x.order_id)
  if not order or order.customer_id!=u.id:raise HTTPException(404,"Order not found")
  if order.payment_status=="paid":raise HTTPException(409,"This order is already paid")
  if Decimal(str(order.total))!=x.amount:raise HTTPException(400,"Payment amount does not match order total")
  if order.status=="cancelled":raise HTTPException(409,"This order has been cancelled")
 shortcode=cfg("MPESA_SHORTCODE")
 passkey=cfg("MPESA_PASSKEY")
 callback=cfg("MPESA_STK_CALLBACK_URL")
 if not shortcode or not passkey or not callback:raise HTTPException(503,"M-Pesa STK is not configured. Set MPESA_SHORTCODE, MPESA_PASSKEY and MPESA_STK_CALLBACK_URL.")
 phone=phone_number(x.phone)
 now=datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
 token=await access_token()
 payload={"BusinessShortCode":shortcode,"Password":stk_password(shortcode,passkey,now),"Timestamp":now,"TransactionType":cfg("MPESA_TRANSACTION_TYPE","CustomerPayBillOnline"),"Amount":int(x.amount),"PartyA":phone,"PartyB":shortcode,"PhoneNumber":phone,"CallBackURL":callback,"AccountReference":x.account_reference,"TransactionDesc":x.description[:180]}
 async with httpx.AsyncClient(timeout=30) as c:r=await c.post(base_url()+"/mpesa/stkpush/v1/processrequest",json=payload,headers={"Authorization":"Bearer "+token})
 data=r.json()
 if r.status_code>=400 or str(data.get("ResponseCode","1"))!="0":raise HTTPException(502,data.get("errorMessage") or data.get("ResponseDescription") or "Safaricom rejected the STK request")
 p=MpesaPayment(user_id=u.id,order_id=x.order_id,merchant_request_id=data.get("MerchantRequestID"),checkout_request_id=data.get("CheckoutRequestID"),phone=phone,amount=x.amount,account_reference=x.account_reference,description=x.description,status="pending")
 d.add(p);d.commit();d.refresh(p)
 return {"payment_id":p.id,"status":p.status,"checkout_request_id":p.checkout_request_id,"customer_message":data.get("CustomerMessage","Check your phone and enter your M-Pesa PIN")}
@router.post("/callback")
async def stk_callback(request:Request,d=Depends(session)):
 data=await request.json()
 body=data.get("Body",{}).get("stkCallback",{})
 checkout=body.get("CheckoutRequestID")
 if not checkout:return {"ResultCode":0,"ResultDesc":"Accepted"}
 p=d.query(MpesaPayment).filter_by(checkout_request_id=checkout).first()
 if not p:return {"ResultCode":0,"ResultDesc":"Accepted"}
 p.result_code=str(body.get("ResultCode",""))
 p.result_description=body.get("ResultDesc","")
 if str(body.get("ResultCode"))=="0":
  meta={i.get("Name"):i.get("Value") for i in body.get("CallbackMetadata",{}).get("Item",[])}
  paid_amount=meta.get("Amount")
  receipt=str(meta.get("MpesaReceiptNumber","")).strip()
  if paid_amount is None or Decimal(str(paid_amount))!=Decimal(str(p.amount)) or not receipt:
   p.status="failed";p.result_description="Safaricom callback amount or receipt did not match the requested payment"
  else:
   p.status="paid";p.mpesa_receipt=receipt
   if p.order_id:
    order=d.get(Order,p.order_id)
    if order and Decimal(str(order.total))==Decimal(str(p.amount)) and order.status!="cancelled":order.payment_status="paid"
 else:p.status="failed"
 p.updated_at=datetime.now(timezone.utc);d.commit()
 return {"ResultCode":0,"ResultDesc":"Accepted"}
@router.get("/status/{payment_id}")
def payment_status(payment_id:int,u:User=Depends(me),d=Depends(session)):
 p=d.get(MpesaPayment,payment_id)
 if not p or (p.user_id!=u.id and u.role!="admin"):raise HTTPException(404,"Payment not found")
 return {"id":p.id,"status":p.status,"amount":float(p.amount),"receipt":p.mpesa_receipt,"result_description":p.result_description,"created_at":p.created_at.isoformat()}
@router.post("/c2b/register")
async def register_c2b(u:User=Depends(roles("admin"))):
 shortcode=cfg("MPESA_SHORTCODE");validation=cfg("MPESA_C2B_VALIDATION_URL");confirmation=cfg("MPESA_C2B_CONFIRMATION_URL")
 if not all((shortcode,validation,confirmation)):raise HTTPException(503,"Set MPESA_SHORTCODE, MPESA_C2B_VALIDATION_URL and MPESA_C2B_CONFIRMATION_URL")
 token=await access_token()
 async with httpx.AsyncClient(timeout=25) as c:r=await c.post(base_url()+"/mpesa/c2b/v1/registerurl",json={"ShortCode":shortcode,"ResponseType":cfg("MPESA_C2B_RESPONSE_TYPE","Completed"),"ConfirmationURL":confirmation,"ValidationURL":validation},headers={"Authorization":"Bearer "+token})
 if r.status_code>=400:raise HTTPException(502,"Safaricom C2B URL registration failed")
 return r.json()
@router.post("/c2b/validation")
async def c2b_validation(request:Request):
 return {"ResultCode":0,"ResultDesc":"Accepted"}
@router.post("/c2b/confirmation")
async def c2b_confirmation(request:Request,d=Depends(session)):
 data=await request.json()
 tx=str(data.get("TransID","")).strip()
 if tx and not d.query(C2BPayment).filter_by(transaction_id=tx).first():
  amount=Decimal(str(data.get("TransAmount","0")))
  ref=str(data.get("BillRefNumber","")).strip()
  d.add(C2BPayment(transaction_id=tx,amount=amount,phone=str(data.get("MSISDN","")),bill_reference=ref,business_shortcode=str(data.get("BusinessShortCode","")),raw_payload=str(data)))
  if ref.startswith("PP-") and ref[3:].isdigit():
   order=d.get(Order,int(ref[3:]))
   if order and Decimal(str(order.total))==amount and order.payment_status!="paid":order.payment_status="paid"
  d.commit()
 return {"ResultCode":0,"ResultDesc":"Accepted"}
@router.post("/b2c")
async def b2c(x:B2CRequest,u:User=Depends(roles("admin"))):
 shortcode=cfg("MPESA_B2C_SHORTCODE",cfg("MPESA_SHORTCODE"))
 initiator=cfg("MPESA_B2C_INITIATOR_NAME")
 credential=cfg("MPESA_B2C_SECURITY_CREDENTIAL")
 result_url=cfg("MPESA_B2C_RESULT_URL");timeout_url=cfg("MPESA_B2C_TIMEOUT_URL")
 if not all((shortcode,initiator,credential,result_url,timeout_url)):raise HTTPException(503,"B2C requires MPESA_B2C_INITIATOR_NAME, MPESA_B2C_SECURITY_CREDENTIAL, MPESA_B2C_RESULT_URL and MPESA_B2C_TIMEOUT_URL")
 token=await access_token()
 payload={"InitiatorName":initiator,"SecurityCredential":credential,"CommandID":cfg("MPESA_B2C_COMMAND_ID","BusinessPayment"),"Amount":int(x.amount),"PartyA":shortcode,"PartyB":phone_number(x.phone),"Remarks":x.remarks,"QueueTimeOutURL":timeout_url,"ResultURL":result_url,"Occasion":x.occasion}
 async with httpx.AsyncClient(timeout=30) as c:r=await c.post(base_url()+"/mpesa/b2c/v3/paymentrequest",json=payload,headers={"Authorization":"Bearer "+token})
 data=r.json()
 if r.status_code>=400 or str(data.get("ResponseCode","1"))!="0":raise HTTPException(502,data.get("errorMessage") or data.get("ResponseDescription") or "Safaricom rejected B2C request")
 payout=B2CPayout(user_id=u.id,phone=phone_number(x.phone),amount=x.amount,conversation_id=data.get("ConversationID"),originator_conversation_id=data.get("OriginatorConversationID"),status="submitted")
 d.add(payout);d.commit();d.refresh(payout)
 return {"payout_id":payout.id,"status":payout.status,"conversation_id":payout.conversation_id,"originator_conversation_id":payout.originator_conversation_id,"response_description":data.get("ResponseDescription")}
@router.post("/b2c/result")
async def b2c_result(request:Request,d=Depends(session)):
 data=await request.json()
 result=data.get("Result",{})
 cid=result.get("ConversationID")
 payout=d.query(B2CPayout).filter_by(conversation_id=cid).first() if cid else None
 if payout:
  code=str(result.get("ResultCode",""))
  payout.result_code=code;payout.result_description=str(result.get("ResultDesc",""))
  payout.status="paid" if code=="0" else "failed"
  params={x.get("Key"):x.get("Value") for x in result.get("ResultParameters",{}).get("ResultParameter",[])}
  payout.receipt=str(params.get("TransactionReceipt","")) or None
  d.commit()
 return {"ResultCode":0,"ResultDesc":"Accepted"}
@router.post("/b2c/timeout")
async def b2c_timeout(request:Request,d=Depends(session)):
 data=await request.json()
 cid=data.get("ConversationID")
 payout=d.query(B2CPayout).filter_by(conversation_id=cid).first() if cid else None
 if payout:payout.status="timeout";d.commit()
 return {"ResultCode":0,"ResultDesc":"Accepted"}
