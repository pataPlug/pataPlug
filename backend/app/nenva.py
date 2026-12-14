"""Nenva AI agent for PataPlug: grounded marketplace tools, memory and user-approved actions."""
import json, os
from datetime import datetime, timezone
from typing import Optional
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import String, Text, DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, Session

from .main import Base, User, Listing, Booking, Order, Message, me, session
from .rides import Ride, VALID_VEHICLES, fare_for, haversine_km

router = APIRouter(prefix="/api/assistant", tags=["Nenva AI"])

class NenvaConversation(Base):
    __tablename__ = "nenva_conversations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(180), default="New conversation")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class NenvaMessage(Base):
    __tablename__ = "nenva_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("nenva_conversations.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class NenvaMemory(Base):
    __tablename__ = "nenva_memories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    content: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class NenvaAction(Base):
    __tablename__ = "nenva_actions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("nenva_conversations.id"), index=True)
    action_type: Mapped[str] = mapped_column(String(40))
    payload: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    result: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=6000)
    conversation_id: Optional[int] = None

class MemoryIn(BaseModel):
    content: str = Field(default="", max_length=8000)

def _json(value):
    return json.dumps(value, ensure_ascii=False, default=str)

def _action_out(a):
    return {"id": a.id, "type": a.action_type, "payload": json.loads(a.payload), "status": a.status,
            "result": json.loads(a.result) if a.result else None, "created_at": a.created_at.isoformat()}

def _provider_config():
    order = [x.strip().lower() for x in os.getenv("PATAPLUG_AI_PROVIDER_ORDER", "openrouter,groq").split(",") if x.strip()]
    providers = {
        "openrouter": ("https://openrouter.ai/api/v1/chat/completions", os.getenv("OPENROUTER_API_KEY"), os.getenv("PATAPLUG_NENVA_MODEL", os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini"))),
        "groq": ("https://api.groq.com/openai/v1/chat/completions", os.getenv("GROQ_API_KEY"), os.getenv("PATAPLUG_NENVA_GROQ_MODEL", "llama-3.3-70b-versatile")),
        "openai": ("https://api.openai.com/v1/chat/completions", os.getenv("OPENAI_API_KEY"), os.getenv("PATAPLUG_NENVA_OPENAI_MODEL", "gpt-4o-mini")),
    }
    return [(name, *providers[name]) for name in order if name in providers and providers[name][1]]

def _system_prompt(user, memory):
    return (
        "You are Nenva, PataPlug's capable AI action agent. PataPlug is a Kenya-first discovery, "
        "services and commerce platform. Be warm, direct, accurate and action-oriented. Use tools for "
        "live PataPlug data; never invent providers, prices, availability, bookings or order status. "
        "The signed-in user's identity and permissions are enforced by the server. The current user is "
        f"{user.name} (role: {user.role}). Currency is KSh. Current date/time is {datetime.now(timezone.utc).isoformat()}. "
        "You may search public active listings and read only this user's own activity. For bookings, "
        "orders, rides and sending messages, prepare an action and ask the user to approve it in the interface. "
        "For ride requests, collect pickup and destination, use geocode_place for both locations, confirm the vehicle category, "
        "then prepare_ride. Cash is the only enabled ride payment method. Never claim a ride is booked until the user approves "
        "and the server creates it. "
        "Never claim an action is complete until its execution result confirms success. Never initiate "
        "payments, ask for an M-Pesa PIN, change account permissions, or disclose another user's private data. "
        "If details are missing, ask one concise question. For bookings use an ISO-8601 date/time with timezone. "
        "Remember useful preferences only when the user explicitly asks you to remember them; use the memory "
        "setting for persistent notes. Keep responses readable and explain what happens next. "
        + (f"User-provided memory: {memory}" if memory else "")
    )

TOOLS = [
 {"type":"function","function":{"name":"search_listings","description":"Search active PataPlug services and products. Use for finding providers, services, products, price comparisons and nearby search by town/area. Coordinates are optional and only use them if the user supplied them in chat.","parameters":{"type":"object","properties":{"query":{"type":"string"},"category":{"type":"string"},"kind":{"type":"string","enum":["service","product",""]},"location":{"type":"string"},"limit":{"type":"integer","minimum":1,"maximum":12}},"required":[]}}},
 {"type":"function","function":{"name":"my_activity","description":"Read the signed-in user's own recent orders, bookings and rides only.","parameters":{"type":"object","properties":{"kind":{"type":"string","enum":["orders","bookings","rides","both"]}},"required":[]}}},
 {"type":"function","function":{"name":"geocode_place","description":"Find coordinates for a Kenyan pickup or destination place name. Use this before preparing a ride if the user has given place names but not GPS coordinates.","parameters":{"type":"object","properties":{"query":{"type":"string","description":"Place, landmark, town or address in Kenya"}},"required":["query"]}}},
 {"type":"function","function":{"name":"prepare_ride","description":"Prepare a cash ride request for user review and approval. Requires pickup and destination addresses with coordinates, plus a vehicle type. Do not execute it.","parameters":{"type":"object","properties":{"pickup_address":{"type":"string"},"pickup_latitude":{"type":"number"},"pickup_longitude":{"type":"number"},"destination_address":{"type":"string"},"destination_latitude":{"type":"number"},"destination_longitude":{"type":"number"},"vehicle_type":{"type":"string","enum":["boda","tuk_tuk","car","van"]},"customer_note":{"type":"string"}},"required":["pickup_address","pickup_latitude","pickup_longitude","destination_address","destination_latitude","destination_longitude","vehicle_type"]}}},
 {"type":"function","function":{"name":"prepare_booking","description":"Prepare a booking request for the user to review and approve. Do not execute it yet. Requires listing_id and scheduled_for ISO date-time.","parameters":{"type":"object","properties":{"listing_id":{"type":"integer"},"scheduled_for":{"type":"string"},"notes":{"type":"string"}},"required":["listing_id","scheduled_for"]}}},
 {"type":"function","function":{"name":"prepare_order","description":"Prepare an order for the user to review and approve. Payment is NOT taken by this action.","parameters":{"type":"object","properties":{"listing_id":{"type":"integer"},"quantity":{"type":"integer","minimum":1,"maximum":100},"notes":{"type":"string"}},"required":["listing_id"]}}},
 {"type":"function","function":{"name":"prepare_message","description":"Prepare a message to a PataPlug provider/customer for user approval. Do not send yet.","parameters":{"type":"object","properties":{"recipient_id":{"type":"integer"},"body":{"type":"string"}},"required":["recipient_id","body"]}}}
]

def _run_tool(name, args, user, conversation, db):
    if name == "search_listings":
        q = (args.get("query") or "").strip()
        category = (args.get("category") or "").strip()
        location = (args.get("location") or "").strip()
        kind = (args.get("kind") or "").strip()
        query = db.query(Listing).filter(Listing.active.is_(True))
        if q:
            from sqlalchemy import or_
            query = query.filter(or_(Listing.title.ilike(f"%{q}%"), Listing.description.ilike(f"%{q}%"), Listing.category.ilike(f"%{q}%")))
        if category: query = query.filter(Listing.category.ilike(f"%{category}%"))
        if location: query = query.filter(Listing.location.ilike(f"%{location}%"))
        if kind in ("service", "product"): query = query.filter(Listing.kind == kind)
        rows = query.order_by(Listing.created_at.desc()).limit(max(1, min(int(args.get("limit", 8)), 12))).all()
        return [{"id":x.id,"title":x.title,"description":x.description[:500],"category":x.category,"kind":x.kind,
                 "price_ksh":float(x.price),"location":x.location,"provider_id":x.owner_id,
                 "provider":db.get(User,x.owner_id).name if db.get(User,x.owner_id) else "Provider"} for x in rows]
    if name == "my_activity":
        kind = args.get("kind", "both")
        result = {}
        if kind in ("orders","both"):
            rows = db.query(Order).filter((Order.customer_id==user.id)|(Order.provider_id==user.id)).order_by(Order.created_at.desc()).limit(20).all()
            result["orders"]=[{"id":x.id,"listing":db.get(Listing,x.listing_id).title if db.get(Listing,x.listing_id) else "Listing",
              "status":x.status,"payment_status":x.payment_status,"total_ksh":float(x.total),"customer":x.customer_id==user.id} for x in rows]
        if kind in ("bookings","both"):
            rows = db.query(Booking).filter((Booking.customer_id==user.id)|(Booking.provider_id==user.id)).order_by(Booking.scheduled_for.desc()).limit(20).all()
            result["bookings"]=[{"id":x.id,"listing":db.get(Listing,x.listing_id).title if db.get(Listing,x.listing_id) else "Listing",
              "status":x.status,"scheduled_for":x.scheduled_for.isoformat(),"customer":x.customer_id==user.id} for x in rows]
        if kind in ("rides","both"):
            rows = db.query(Ride).filter((Ride.customer_id==user.id)|(Ride.driver_id==user.id)).order_by(Ride.requested_at.desc()).limit(20).all()
            result["rides"]=[{"id":x.id,"pickup":x.pickup_address,"destination":x.destination_address,
              "status":x.status,"vehicle_type":x.vehicle_type,"estimated_fare_ksh":float(x.estimated_fare),
              "payment_status":x.payment_status,"customer":x.customer_id==user.id} for x in rows]
        return result
    if name == "geocode_place":
        query = str(args.get("query") or "").strip()
        if not query: return {"error":"Provide a place name or address."}
        try:
            response = httpx.get("https://photon.komoot.io/api/", params={"q": query + ", Kenya", "limit": 1}, timeout=8.0)
            response.raise_for_status()
            feature = (response.json().get("features") or [None])[0]
            if not feature: return {"error":"Could not find that place in Kenya. Ask the user for a nearby landmark or more specific location."}
            longitude, latitude = feature["geometry"]["coordinates"]
            props = feature.get("properties") or {}
            return {"place":", ".join(str(props[k]) for k in ("name","street","city","state") if props.get(k)),
                    "latitude":latitude,"longitude":longitude}
        except Exception:
            return {"error":"Location search is temporarily unavailable. Ask the user to set the pickup or destination on the ride booking screen."}
    if name in ("prepare_booking","prepare_order","prepare_message","prepare_ride"):
        payload = dict(args)
        if name == "prepare_ride":
            if user.role == "driver": return {"error":"Driver accounts cannot request passenger rides."}
            vehicle = str(payload.get("vehicle_type") or "")
            if vehicle not in VALID_VEHICLES: return {"error":"Choose boda, tuk-tuk, car or van."}
            pickup = str(payload.get("pickup_address") or "").strip()
            destination = str(payload.get("destination_address") or "").strip()
            if not pickup or not destination: return {"error":"Both pickup and destination are required."}
            try:
                lat1=float(payload["pickup_latitude"]); lon1=float(payload["pickup_longitude"])
                lat2=float(payload["destination_latitude"]); lon2=float(payload["destination_longitude"])
                if not (-90<=lat1<=90 and -90<=lat2<=90 and -180<=lon1<=180 and -180<=lon2<=180):
                    return {"error":"Invalid pickup or destination coordinates."}
                distance=haversine_km(lat1,lon1,lat2,lon2)
                if distance<0.05 or distance>300: return {"error":"Choose a valid destination within 300 km."}
            except Exception: return {"error":"Valid pickup and destination coordinates are required."}
            payload.update({"pickup_address":pickup,"destination_address":destination,"vehicle_type":vehicle,
                            "distance_km":round(distance,2),"estimated_fare_ksh":fare_for(distance,vehicle),
                            "payment_method":"cash","customer_note":str(payload.get("customer_note") or "")[:1000]})
            action_type="create_ride"
        elif name == "prepare_booking":
            listing = db.get(Listing, int(payload["listing_id"]))
            if not listing or not listing.active or listing.kind != "service" or listing.owner_id == user.id:
                return {"error":"That service is unavailable or cannot be booked by this account."}
            try:
                dt = datetime.fromisoformat(payload["scheduled_for"].replace("Z","+00:00"))
                if dt.tzinfo is None: return {"error":"Please provide a timezone-aware date and time."}
                if dt <= datetime.now(timezone.utc): return {"error":"Choose a future date and time."}
            except Exception: return {"error":"The date/time must be a valid ISO-8601 date-time with timezone."}
            payload["scheduled_for"] = dt.isoformat()
            payload["listing_title"] = listing.title
            action_type = "create_booking"
        elif name == "prepare_order":
            listing = db.get(Listing, int(payload["listing_id"]))
            if not listing or not listing.active or listing.kind != "product" or listing.owner_id == user.id:
                return {"error":"That product is unavailable or cannot be ordered by this account."}
            qty = max(1, min(int(payload.get("quantity",1)),100))
            total = round(float(listing.price)*qty,2)
            if not total.is_integer(): return {"error":"This total must be a whole KSh amount for PataPlug M-Pesa checkout."}
            payload.update({"quantity":qty,"total_ksh":total,"listing_title":listing.title})
            action_type = "create_order"
        else:
            recipient_id = int(payload["recipient_id"])
            recipient = db.get(User, recipient_id)
            if not recipient or recipient.id == user.id or not recipient.active:
                return {"error":"That recipient is not available."}
            body = str(payload["body"]).strip()
            if not body or len(body)>4000: return {"error":"Message must be between 1 and 4000 characters."}
            payload["body"] = body
            payload["recipient_name"] = recipient.name
            action_type = "send_message"
        action = NenvaAction(user_id=user.id, conversation_id=conversation.id, action_type=action_type, payload=_json(payload))
        db.add(action); db.commit(); db.refresh(action)
        return {"approval_required":True,"action":_action_out(action),"message":"Prepared only. The user must approve before execution."}
    return {"error":"Unknown tool"}

@router.get("/status")
def nenva_status(user: User = Depends(me)):
    configured = _provider_config()
    return {"name":"Nenva","ready":bool(configured),"providers":[{"name":x[0],"model":x[3]} for x in configured],
            "message":"AI provider configured" if configured else "Add OPENROUTER_API_KEY or GROQ_API_KEY to the PataPlug API environment."}

@router.get("/conversations")
def conversations(user: User = Depends(me), db: Session = Depends(session)):
    rows = db.query(NenvaConversation).filter_by(user_id=user.id).order_by(NenvaConversation.updated_at.desc()).limit(50).all()
    return [{"id":x.id,"title":x.title,"updated_at":x.updated_at.isoformat()} for x in rows]

@router.get("/conversations/{conversation_id}")
def conversation_history(conversation_id:int, user:User=Depends(me), db:Session=Depends(session)):
    c = db.query(NenvaConversation).filter_by(id=conversation_id,user_id=user.id).first()
    if not c: raise HTTPException(404,"Conversation not found")
    messages = db.query(NenvaMessage).filter_by(conversation_id=c.id,user_id=user.id).order_by(NenvaMessage.created_at.asc()).limit(100).all()
    pending = db.query(NenvaAction).filter_by(conversation_id=c.id,user_id=user.id,status="pending").order_by(NenvaAction.id.asc()).all()
    return {"conversation":{"id":c.id,"title":c.title},"messages":[{"role":m.role,"content":m.content,"created_at":m.created_at.isoformat()} for m in messages],"pending_actions":[_action_out(a) for a in pending]}

@router.get("/memory")
def get_memory(user:User=Depends(me), db:Session=Depends(session)):
    item=db.query(NenvaMemory).filter_by(user_id=user.id).first()
    return {"content":item.content if item else ""}

@router.put("/memory")
def save_memory(x:MemoryIn,user:User=Depends(me),db:Session=Depends(session)):
    item=db.query(NenvaMemory).filter_by(user_id=user.id).first()
    if not item: item=NenvaMemory(user_id=user.id); db.add(item)
    item.content=x.content.strip(); item.updated_at=datetime.now(timezone.utc); db.commit()
    return {"content":item.content,"saved":True}

@router.post("/chat")
async def chat(x:ChatIn,user:User=Depends(me),db:Session=Depends(session)):
    providers=_provider_config()
    if not providers: raise HTTPException(503,"Nenva AI is not configured. Add OPENROUTER_API_KEY or GROQ_API_KEY to the PataPlug API environment.")
    conversation = db.query(NenvaConversation).filter_by(id=x.conversation_id,user_id=user.id).first() if x.conversation_id else None
    if x.conversation_id and not conversation: raise HTTPException(404,"Conversation not found")
    if not conversation:
        conversation=NenvaConversation(user_id=user.id,title=x.message.strip()[:80] or "New conversation")
        db.add(conversation); db.commit(); db.refresh(conversation)
    memory=db.query(NenvaMemory).filter_by(user_id=user.id).first()
    db.add(NenvaMessage(conversation_id=conversation.id,user_id=user.id,role="user",content=x.message))
    db.commit()
    history=db.query(NenvaMessage).filter_by(conversation_id=conversation.id,user_id=user.id).order_by(NenvaMessage.created_at.desc()).limit(20).all()
    messages=[{"role":"system","content":_system_prompt(user,memory.content if memory else "")}]
    for m in reversed(history): messages.append({"role":m.role,"content":m.content})
    chosen=None; final_text=""
    async with httpx.AsyncClient(timeout=httpx.Timeout(55.0,connect=12.0)) as client:
        for provider,url,key,model in providers:
            try:
                working=list(messages)
                for _ in range(5):
                    response=await client.post(url,headers={"Authorization":f"Bearer {key}","Content-Type":"application/json","HTTP-Referer":"https://pataplug.onrender.com","X-Title":"PataPlug Nenva"},json={"model":model,"messages":working,"tools":TOOLS,"tool_choice":"auto","temperature":0.35})
                    response.raise_for_status()
                    data=response.json(); choice=data["choices"][0]["message"]
                    calls=choice.get("tool_calls") or []
                    if not calls:
                        final_text=choice.get("content") or "I couldn't produce a response. Please try again."
                        chosen={"provider":provider,"model":model}; break
                    working.append(choice)
                    for call in calls:
                        name=call["function"]["name"]
                        try: args=json.loads(call["function"].get("arguments") or "{}")
                        except Exception: args={}
                        result=_run_tool(name,args,user,conversation,db)
                        working.append({"role":"tool","tool_call_id":call["id"],"content":_json(result)})
                if chosen: break
            except Exception:
                continue
    if not chosen: raise HTTPException(502,"Nenva could not reach an AI provider. Check provider keys, model access and API logs.")
    db.add(NenvaMessage(conversation_id=conversation.id,user_id=user.id,role="assistant",content=final_text))
    conversation.updated_at=datetime.now(timezone.utc); db.commit()
    pending=db.query(NenvaAction).filter_by(conversation_id=conversation.id,user_id=user.id,status="pending").order_by(NenvaAction.id.desc()).limit(5).all()
    return {"conversation_id":conversation.id,"reply":final_text,"provider":chosen["provider"],"model":chosen["model"],"pending_actions":[_action_out(a) for a in pending]}

@router.post("/actions/{action_id}/execute")
def execute_action(action_id:int,user:User=Depends(me),db:Session=Depends(session)):
    action=db.query(NenvaAction).filter_by(id=action_id,user_id=user.id,status="pending").first()
    if not action: raise HTTPException(404,"Pending action not found")
    p=json.loads(action.payload); now=datetime.now(timezone.utc)
    if action.action_type=="create_booking":
        listing=db.get(Listing,int(p["listing_id"]))
        dt=datetime.fromisoformat(p["scheduled_for"])
        if not listing or not listing.active or listing.kind!="service" or listing.owner_id==user.id or dt<=now:
            raise HTTPException(409,"The service or requested time is no longer valid.")
        item=Booking(customer_id=user.id,provider_id=listing.owner_id,listing_id=listing.id,scheduled_for=dt,notes=str(p.get("notes",""))[:4000])
        db.add(item); db.flush(); result={"booking_id":item.id,"status":item.status,"listing":listing.title}
    elif action.action_type=="create_order":
        listing=db.get(Listing,int(p["listing_id"])); qty=int(p["quantity"])
        if not listing or not listing.active or listing.kind!="product" or listing.owner_id==user.id:
            raise HTTPException(409,"The product is no longer available.")
        total=round(float(listing.price)*qty,2)
        if not total.is_integer(): raise HTTPException(409,"Order total is not eligible for M-Pesa checkout.")
        item=Order(customer_id=user.id,provider_id=listing.owner_id,listing_id=listing.id,quantity=qty,total=total,notes=str(p.get("notes",""))[:4000])
        db.add(item); db.flush(); result={"order_id":item.id,"status":item.status,"payment_status":item.payment_status,"total_ksh":total,"listing":listing.title,"next_step":"Open Orders in PataPlug to pay with M-Pesa."}
    elif action.action_type=="create_ride":
        if user.role == "driver": raise HTTPException(403,"Driver accounts cannot request passenger rides.")
        distance=float(p["distance_km"])
        item=Ride(customer_id=user.id,vehicle_type=p["vehicle_type"],pickup_address=p["pickup_address"],
            pickup_latitude=float(p["pickup_latitude"]),pickup_longitude=float(p["pickup_longitude"]),
            destination_address=p["destination_address"],destination_latitude=float(p["destination_latitude"]),
            destination_longitude=float(p["destination_longitude"]),distance_km=distance,
            estimated_fare=float(p["estimated_fare_ksh"]),payment_method="cash",
            customer_note=str(p.get("customer_note",""))[:1000])
        db.add(item); db.flush()
        result={"ride_id":item.id,"status":item.status,"vehicle_type":item.vehicle_type,
                "distance_km":round(distance,2),"estimated_fare_ksh":float(item.estimated_fare),
                "payment_method":"cash","next_step":"PataPlug is matching your request with nearby approved drivers. Open My trips to follow updates."}
    elif action.action_type=="send_message":
        recipient=db.get(User,int(p["recipient_id"]))
        if not recipient or not recipient.active or recipient.id==user.id: raise HTTPException(409,"Recipient is no longer available.")
        item=Message(sender_id=user.id,recipient_id=recipient.id,body=str(p["body"])[:4000])
        db.add(item); db.flush(); result={"message_id":item.id,"sent_to":recipient.name,"status":"sent"}
    else: raise HTTPException(400,"Unsupported action type")
    action.status="completed"; action.result=_json(result); action.completed_at=now
    db.commit()
    return {"success":True,"action":_action_out(action)}

@router.post("/actions/{action_id}/reject")
def reject_action(action_id:int,user:User=Depends(me),db:Session=Depends(session)):
    action=db.query(NenvaAction).filter_by(id=action_id,user_id=user.id,status="pending").first()
    if not action: raise HTTPException(404,"Pending action not found")
    action.status="rejected"; action.completed_at=datetime.now(timezone.utc); db.commit()
    return {"success":True,"action":_action_out(action)}
