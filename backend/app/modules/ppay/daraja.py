import os, base64
from datetime import datetime
import httpx
from fastapi import HTTPException

def config():
    names=("MPESA_CONSUMER_KEY","MPESA_CONSUMER_SECRET","MPESA_SHORTCODE","MPESA_PASSKEY","MPESA_CALLBACK_URL")
    values={n:os.getenv(n,"").strip() for n in names}
    missing=[n for n,v in values.items() if not v]
    if missing: raise HTTPException(503,"M-Pesa is not configured. Add: "+", ".join(missing))
    values["base"]= "https://api.safaricom.co.ke" if os.getenv("MPESA_ENV","sandbox").lower()=="production" else "https://sandbox.safaricom.co.ke"
    return values

async def token(c):
    async with httpx.AsyncClient(timeout=20) as client:
        r=await client.get(c["base"]+"/oauth/v1/generate",params={"grant_type":"client_credentials"},auth=(c["MPESA_CONSUMER_KEY"],c["MPESA_CONSUMER_SECRET"]))
    if r.status_code>=400: raise HTTPException(502,"Could not authenticate with Safaricom Daraja")
    return r.json()["access_token"]

def phone(value):
    digits="".join(x for x in value if x.isdigit())
    if digits.startswith("0"): digits="254"+digits[1:]
    if digits.startswith("+"): digits=digits[1:]
    if len(digits)==9: digits="254"+digits
    if not (digits.startswith("254") and len(digits)==12): raise HTTPException(422,"Enter a valid Kenyan M-Pesa phone number, for example 0712345678")
    return digits

async def start_stk(amount,msisdn,account_ref,description):
    c=config()
    now=datetime.utcnow().strftime("%Y%m%d%H%M%S")
    password=base64.b64encode((c["MPESA_SHORTCODE"]+c["MPESA_PASSKEY"]+now).encode()).decode()
    body={"BusinessShortCode":c["MPESA_SHORTCODE"],"Password":password,"Timestamp":now,"TransactionType":"CustomerPayBillOnline",
      "Amount":int(round(float(amount))),"PartyA":msisdn,"PartyB":c["MPESA_SHORTCODE"],"PhoneNumber":msisdn,
      "CallBackURL":c["MPESA_CALLBACK_URL"],"AccountReference":account_ref[:12],"TransactionDesc":description[:13]}
    async with httpx.AsyncClient(timeout=30) as client:
        r=await client.post(c["base"]+"/mpesa/stkpush/v1/processrequest",json=body,headers={"Authorization":"Bearer "+await token(c),"Content-Type":"application/json"})
    data=r.json()
    if r.status_code>=400 or str(data.get("ResponseCode","1"))!="0":
        raise HTTPException(502,data.get("errorMessage") or data.get("ResponseDescription") or "Safaricom rejected the STK Push request")
    return data

async def query_stk(checkout_id):
    c=config()
    now=datetime.utcnow().strftime("%Y%m%d%H%M%S")
    password=base64.b64encode((c["MPESA_SHORTCODE"]+c["MPESA_PASSKEY"]+now).encode()).decode()
    body={"BusinessShortCode":c["MPESA_SHORTCODE"],"Password":password,"Timestamp":now,"CheckoutRequestID":checkout_id}
    async with httpx.AsyncClient(timeout=30) as client:
        r=await client.post(c["base"]+"/mpesa/stkpushquery/v1/query",json=body,headers={"Authorization":"Bearer "+await token(c),"Content-Type":"application/json"})
    if r.status_code>=400: raise HTTPException(502,"Safaricom payment verification failed")
    return r.json()
