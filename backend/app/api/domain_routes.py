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


class CartLine(BaseModel):
    listing_id: UUID
    quantity: int = Field(ge=1, le=50)

class OrderCreate(BaseModel):
    service_key: str = Field(pattern="^(pfood|pmart)$")
    items: list[CartLine] = Field(min_length=1, max_length=50)
    delivery_address: str = Field(min_length=5, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)

class PaymentIntentCreate(BaseModel):
    amount_kes: float = Field(gt=0, le=1000000)
    phone_number: str = Field(min_length=10, max_length=16)
    order_id: UUID | None = None
    idempotency_key: str = Field(min_length=12, max_length=120)

@router.get("/marketplace/listings")
def marketplace_listings(service_key: str = Query(pattern="^(pfood|pmart|pfix|pstay|pbook|pevents|phome|pwork|plearn|ptravel|phealth)$"), limit: int = Query(40,ge=1,le=100), db: Session=Depends(get_db)):
    rows=db.execute(text("""
      select l.id,l.service_key,l.title,l.description,l.category,l.price_kes,l.price_unit,l.image_url,l.stock_quantity,p.display_name as provider_name,p.county
      from public.listings l join public.providers p on p.id=l.provider_id
      where l.service_key=:key and l.available=true and p.active=true and (l.stock_quantity is null or l.stock_quantity>0)
      order by l.created_at desc limit :limit
    """),{"key":service_key,"limit":limit}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.post("/orders", status_code=201)
def create_order(payload: OrderCreate, db: Session=Depends(get_db), user=Depends(get_current_user)):
    ids=[str(line.listing_id) for line in payload.items]
    rows=db.execute(text("""
      select l.id,l.provider_id,l.title,l.price_kes,l.service_key,l.stock_quantity
      from public.listings l join public.providers p on p.id=l.provider_id
      where l.id = any(cast(:ids as uuid[])) and l.available=true and p.active=true
    """),{"ids":ids}).mappings().all()
    if len(rows)!=len(set(ids)): raise HTTPException(400,"One or more items are unavailable")
    if any(x["service_key"]!=payload.service_key for x in rows): raise HTTPException(400,"Cart contains items from another service")
    vendors={str(x["provider_id"]) for x in rows}
    if len(vendors)!=1: raise HTTPException(400,"Please place separate orders for different vendors")
    lookup={str(x["id"]):x for x in rows}
    subtotal=sum(float(lookup[str(line.listing_id)]["price_kes"] or 0)*line.quantity for line in payload.items)
    if subtotal<=0: raise HTTPException(400,"Items must have valid prices")
    if not float(subtotal).is_integer(): raise HTTPException(400,"Order totals must be whole Kenyan shillings for M-Pesa checkout")
    try:
        order=db.execute(text("""
          insert into public.orders(customer_id,vendor_id,service_key,subtotal_kes,delivery_address,notes)
          values(:uid,:vendor,:key,:subtotal,:address,:notes)
          returning id,status,subtotal_kes,delivery_fee_kes,total_kes,created_at
        """),{"uid":user_id(user),"vendor":next(iter(vendors)),"key":payload.service_key,"subtotal":subtotal,"address":payload.delivery_address,"notes":payload.notes}).mappings().one()
        for line in payload.items:
            item=lookup[str(line.listing_id)]
            changed=db.execute(text("""update public.listings set stock_quantity=case when stock_quantity is null then null else stock_quantity-:qty end
              where id=:id and (stock_quantity is null or stock_quantity>=:qty)"""),{"id":str(item["id"]),"qty":line.quantity}).rowcount
            if changed!=1: raise HTTPException(409,"A product no longer has enough stock. Refresh your cart.")
            db.execute(text("""
              insert into public.order_items(order_id,listing_id,title_snapshot,quantity,unit_price_kes)
              values(:order,:listing,:title,:qty,:price)
            """),{"order":str(order["id"]),"listing":str(item["id"]),"title":item["title"],"qty":line.quantity,"price":item["price_kes"]})
        db.commit()
        return dict(order)
    except Exception:
        db.rollback()
        raise

@router.get("/orders")
def my_orders(db: Session=Depends(get_db), user=Depends(get_current_user)):
    rows=db.execute(text("select id,service_key,status,subtotal_kes,delivery_fee_kes,total_kes,delivery_address,created_at from public.orders where customer_id=:uid order by created_at desc limit 50"),{"uid":user_id(user)}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.post("/ppay/payment-intents", status_code=201)
async def create_payment_intent(payload: PaymentIntentCreate, db: Session=Depends(get_db), user=Depends(get_current_user)):
    from app.modules.ppay.daraja import phone, start_stk
    msisdn=phone(payload.phone_number)
    if not float(payload.amount_kes).is_integer(): raise HTTPException(422,"M-Pesa payments must be whole Kenyan shillings")
    if payload.order_id:
        order=db.execute(text("select id,total_kes,status from public.orders where id=:id and customer_id=:uid"),{"id":str(payload.order_id),"uid":user_id(user)}).mappings().first()
        if not order: raise HTTPException(404,"Order not found")
        if order["status"]=="cancelled": raise HTTPException(409,"This order has been cancelled")
        if abs(float(order["total_kes"])-payload.amount_kes)>0.01: raise HTTPException(400,"Payment amount does not match the order total")
    existing=db.execute(text("select id,user_id,amount_kes,order_id,status,checkout_request_id from public.payment_intents where idempotency_key=:key"),{"key":payload.idempotency_key}).mappings().first()
    if existing:
        if str(existing["user_id"])!=user_id(user) or abs(float(existing["amount_kes"])-payload.amount_kes)>0.01 or str(existing.get("order_id") or "")!=str(payload.order_id or ""):
            raise HTTPException(409,"Idempotency key has already been used")
        return dict(existing)
    row=db.execute(text("""insert into public.payment_intents(user_id,order_id,amount_kes,idempotency_key,phone_number,status)
      values(:uid,:order,:amount,:key,:phone,'created') returning id,amount_kes,provider,status,created_at"""),
      {"uid":user_id(user),"order":str(payload.order_id) if payload.order_id else None,"amount":payload.amount_kes,"key":payload.idempotency_key,"phone":msisdn}).mappings().one()
    db.commit()
    try:
        response=await start_stk(payload.amount_kes,msisdn,"PP"+str(row["id"]).replace("-","")[:10],"PataPlug order payment")
        db.execute(text("""update public.payment_intents set status='pending',merchant_request_id=:merchant,checkout_request_id=:checkout,result_desc=:desc,updated_at=now() where id=:id"""),
          {"merchant":response.get("MerchantRequestID"),"checkout":response.get("CheckoutRequestID"),"desc":response.get("CustomerMessage"),"id":str(row["id"])})
        if payload.order_id:
            db.execute(text("update public.orders set payment_status='pending' where id=:id and customer_id=:uid"),{"id":str(payload.order_id),"uid":user_id(user)})
        db.commit()
        return {"id":str(row["id"]),"amount_kes":float(row["amount_kes"]),"provider":"mpesa","status":"pending","checkout_request_id":response.get("CheckoutRequestID"),"customer_message":response.get("CustomerMessage") or "Check your phone and enter your M-Pesa PIN."}
    except Exception:
        db.rollback()
        db.execute(text("update public.payment_intents set status='failed',result_desc='STK Push could not be initiated',updated_at=now() where id=:id"),{"id":str(row["id"])})
        if payload.order_id: db.execute(text("update public.orders set payment_status='failed' where id=:id and customer_id=:uid"),{"id":str(payload.order_id),"uid":user_id(user)})
        db.commit()
        raise

@router.get("/ppay/payment-intents/{payment_id}")
def get_payment_intent(payment_id: UUID,db:Session=Depends(get_db),user=Depends(get_current_user)):
    row=db.execute(text("select id,amount_kes,provider,status,provider_reference,result_desc,created_at,updated_at from public.payment_intents where id=:id and user_id=:uid"),{"id":str(payment_id),"uid":user_id(user)}).mappings().first()
    if not row: raise HTTPException(404,"Payment not found")
    return dict(row)

@router.post("/ppay/mpesa/callback")
async def mpesa_callback(payload: dict,db:Session=Depends(get_db)):
    from app.modules.ppay.daraja import query_stk
    callback=payload.get("Body",{}).get("stkCallback",{})
    checkout=callback.get("CheckoutRequestID")
    if not checkout: return {"ResultCode":0,"ResultDesc":"Callback received"}
    payment=db.execute(text("select id,status,amount_kes,phone_number,order_id from public.payment_intents where checkout_request_id=:checkout"),{"checkout":checkout}).mappings().first()
    if not payment: return {"ResultCode":0,"ResultDesc":"Unknown checkout"}
    if payment["status"] in ("succeeded","failed"): return {"ResultCode":0,"ResultDesc":"Already processed"}
    if str(callback.get("ResultCode",""))!="0":
        db.execute(text("update public.payment_intents set status='failed',result_code=:code,result_desc=:desc,updated_at=now() where id=:id"),{"code":str(callback.get("ResultCode")),"desc":callback.get("ResultDesc","Payment not completed"),"id":str(payment["id"])})
        db.execute(text("update public.orders set payment_status='failed' where id=(select order_id from public.payment_intents where id=:id)"),{"id":str(payment["id"])})
        db.commit()
        return {"ResultCode":0,"ResultDesc":"Failure callback recorded"}
    verified=await query_stk(checkout)
    if str(verified.get("ResultCode",""))!="0": return {"ResultCode":0,"ResultDesc":"Payment is not yet verified"}
    metadata={x.get("Name"):x.get("Value") for x in callback.get("CallbackMetadata",{}).get("Item",[]) if isinstance(x,dict)}
    receipt=str(metadata.get("MpesaReceiptNumber",""))
    try:
        callback_amount=float(metadata.get("Amount",0))
        callback_phone=str(metadata.get("PhoneNumber",""))
    except (TypeError,ValueError):
        return {"ResultCode":0,"ResultDesc":"Callback metadata could not be validated"}
    if abs(callback_amount-float(payment["amount_kes"]))>0.01 or callback_phone!=str(payment["phone_number"]):
        return {"ResultCode":0,"ResultDesc":"Callback amount or phone did not match the payment request"}
    db.execute(text("""update public.payment_intents set status='succeeded',provider_reference=:receipt,result_code='0',result_desc='Payment confirmed by Safaricom STK query',updated_at=now() where id=:id"""),{"receipt":receipt or None,"id":str(payment["id"])})
    db.execute(text("update public.orders set payment_status='paid',paid_at=now() where id=(select order_id from public.payment_intents where id=:id)"),{"id":str(payment["id"])})
    db.execute(text("""insert into public.vendor_settlements(order_id,vendor_id,gross_kes,platform_fee_kes,net_kes)
      select o.id,o.vendor_id,o.subtotal_kes,
        round(o.subtotal_kes*s.platform_fee_percent/100,2),
        o.subtotal_kes-round(o.subtotal_kes*s.platform_fee_percent/100,2)
      from public.orders o cross join public.platform_settings s
      where o.id=(select order_id from public.payment_intents where id=:id) and o.vendor_id is not null
      on conflict(order_id) do nothing"""),{"id":str(payment["id"])})
    if receipt:
        db.execute(text("""insert into public.mpesa_transactions(payment_intent_id,receipt_number,phone_number,amount_kes,transaction_date,raw_callback)
          values(:id,:receipt,:phone,:amount,:date,cast(:raw as jsonb)) on conflict(receipt_number) do nothing"""),
          {"id":str(payment["id"]),"receipt":receipt,"phone":str(metadata.get("PhoneNumber","")),"amount":metadata.get("Amount"),"date":str(metadata.get("TransactionDate","")),"raw":json.dumps(payload)})
    db.commit()
    return {"ResultCode":0,"ResultDesc":"Payment verified and recorded"}


class NenvaChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    history: list[dict] = Field(default_factory=list, max_length=20)

@router.post("/nenva/chat")
async def nenva_chat(payload: NenvaChatInput, db:Session=Depends(get_db), user=Depends(get_current_user)):
    import os
    import httpx
    from app.modules.nenva.tools import TOOL_DEFINITIONS, search_marketplace, prepare_request
    api_key=os.getenv("OPENROUTER_API_KEY","").strip()
    if not api_key: raise HTTPException(503,"Nenva AI is not configured. Add OPENROUTER_API_KEY to the backend environment.")
    model=os.getenv("NENVA_MODEL","openai/gpt-oss-20b")
    messages=[{"role":"system","content":"You are Nenva, PataPlug's task assistant for Kenya. Be concise, helpful and honest. You can search live PFood and PMart listings. For service enquiries, prepare a draft only; never say it was sent or booked until the user explicitly confirms it. Never claim a payment, booking, ride, delivery or order is complete unless the API confirms it. Do not ask for M-Pesa PINs."}]
    for item in payload.history:
        role=item.get("role")
        content=item.get("content")
        if role in ("user","assistant") and isinstance(content,str): messages.append({"role":role,"content":content[:8000]})
    messages.append({"role":"user","content":payload.message})
    headers={"Authorization":"Bearer "+api_key,"Content-Type":"application/json","HTTP-Referer":os.getenv("APP_PUBLIC_URL","https://pataplug.onrender.com"),"X-Title":"PataPlug Nenva"}
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response=await client.post("https://openrouter.ai/api/v1/chat/completions",headers=headers,json={"model":model,"messages":messages,"tools":TOOL_DEFINITIONS,"tool_choice":"auto","temperature":0.3})
            if response.status_code>=400: raise HTTPException(502,"Nenva's AI provider returned an error. Check model access and billing.")
            data=response.json()
            assistant=data.get("choices",[{}])[0].get("message",{})
            calls=assistant.get("tool_calls") or []
            search_results=None
            for call in calls[:2]:
                fn=call.get("function",{})
                try: args=json.loads(fn.get("arguments") or "{}")
                except ValueError: continue
                if fn.get("name")=="search_marketplace":
                    search_results=search_marketplace(db,args.get("service_key",""),str(args.get("query","")))
                    messages.append(assistant)
                    messages.append({"role":"tool","tool_call_id":call.get("id"),"content":json.dumps(search_results,default=str)})
                elif fn.get("name")=="prepare_service_request":
                    proposal=prepare_request(db,user_id(user),args,payload.message)
                    return {"reply":"I prepared this service request for your review. Nothing has been submitted yet. Confirm below if the details are correct.","model":model,"proposed_action":proposal}
            if search_results is not None:
                response=await client.post("https://openrouter.ai/api/v1/chat/completions",headers=headers,json={"model":model,"messages":messages,"temperature":0.3})
                if response.status_code>=400: raise HTTPException(502,"Nenva could not summarize the marketplace results.")
                data=response.json()
                answer=data.get("choices",[{}])[0].get("message",{}).get("content")
                return {"reply":answer or "I found these available listings.", "model":model,"search_results":search_results}
            answer=assistant.get("content")
            if not isinstance(answer,str) or not answer.strip(): answer="I can help search PFood and PMart listings or prepare a service enquiry for your confirmation."
            return {"reply":answer,"model":model}
    except httpx.TimeoutException as exc: raise HTTPException(504,"Nenva took too long to respond. Please try again.") from exc
    except httpx.HTTPError as exc: raise HTTPException(502,"Nenva could not reach its AI provider.") from exc

@router.post("/nenva/tasks/{task_id}/confirm")
def confirm_nenva_task(task_id:UUID,db:Session=Depends(get_db),user=Depends(get_current_user)):
    task=db.execute(text("select id,status,result from public.nenva_tasks where id=:id and user_id=:uid for update"),{"id":str(task_id),"uid":user_id(user)}).mappings().first()
    if not task: raise HTTPException(404,"Nenva task not found")
    if task["status"]!="awaiting_confirmation": raise HTTPException(409,"This task is no longer awaiting confirmation")
    result=task["result"] if isinstance(task["result"],dict) else json.loads(task["result"] or "{}")
    action=result.get("action") or {}
    allowed={"pfix","pstay","pbook","pchat","pevents","phome","pwork","plearn","ptravel","phealth"}
    if action.get("service_key") not in allowed: raise HTTPException(422,"Unsupported Nenva action")
    row=db.execute(text("""insert into public.service_requests(customer_id,service_key,title,description,metadata)
      values(:uid,:key,:title,:description,cast(:metadata as jsonb))
      returning id,service_key,title,description,status,created_at"""),
      {"uid":user_id(user),"key":action["service_key"],"title":action["title"],"description":action["description"],"metadata":json.dumps(action.get("metadata") or {})}).mappings().one()
    db.execute(text("update public.nenva_tasks set status='completed',result=cast(:result as jsonb) where id=:id"),
      {"id":str(task_id),"result":json.dumps({"confirmed":True,"service_request_id":str(row["id"])})})
    db.commit()
    return {"confirmed":True,"service_request":dict(row)}

@router.post("/nenva/tasks/{task_id}/cancel")
def cancel_nenva_task(task_id:UUID,db:Session=Depends(get_db),user=Depends(get_current_user)):
    row=db.execute(text("update public.nenva_tasks set status='cancelled' where id=:id and user_id=:uid and status='awaiting_confirmation' returning id,status"),{"id":str(task_id),"uid":user_id(user)}).mappings().first()
    if not row: raise HTTPException(404,"Pending Nenva task not found")
    db.commit()
    return dict(row)
