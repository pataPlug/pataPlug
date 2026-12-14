from uuid import UUID
import json
from fastapi import APIRouter,Depends,HTTPException,Query
from pydantic import BaseModel,Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_user

router=APIRouter(prefix="/services",tags=["service requests"])
ALLOWED={"pdrive","pfood","psend","pmart","ppay","pfix","pstay","pbook","pchat","pevents","phome","pwork","plearn","ptravel","phealth","nenva"}

class RequestCreate(BaseModel):
    title:str=Field(min_length=3,max_length=180)
    description:str|None=Field(default=None,max_length=4000)
    metadata:dict=Field(default_factory=dict)

class RequestUpdate(BaseModel):
    status:str=Field(pattern="^cancelled$")

def check_service(key):
    if key not in ALLOWED: raise HTTPException(404,"Service not found")
    return key

@router.get("/{service_key}")
def list_requests(service_key:str,limit:int=Query(50,ge=1,le=100),db:Session=Depends(get_db),user=Depends(get_current_user)):
    key=check_service(service_key)
    rows=db.execute(text("""select id,service_key,title,description,status,metadata,created_at
      from public.service_requests where service_key=:key and customer_id=:uid
      order by created_at desc limit :limit"""),{"key":key,"uid":user["id"],"limit":limit}).mappings().all()
    return {"items":[dict(x) for x in rows]}

@router.post("/{service_key}",status_code=201)
def create_request(service_key:str,payload:RequestCreate,db:Session=Depends(get_db),user=Depends(get_current_user)):
    key=check_service(service_key)
    row=db.execute(text("""insert into public.service_requests(customer_id,service_key,request_type,title,description,metadata)
      values(:uid,:key,'general',:title,:description,cast(:metadata as jsonb))
      returning id,service_key,title,description,status,metadata,created_at"""),
      {"uid":user["id"],"key":key,"title":payload.title,"description":payload.description,"metadata":json.dumps(payload.metadata)}).mappings().one()
    db.commit()
    return dict(row)

@router.patch("/{service_key}/{record_id}")
def cancel_request(service_key:str,record_id:UUID,payload:RequestUpdate,db:Session=Depends(get_db),user=Depends(get_current_user)):
    key=check_service(service_key)
    row=db.execute(text("""update public.service_requests set status='cancelled',updated_at=now()
      where id=:id and service_key=:key and customer_id=:uid and status='pending'
      returning id,service_key,title,description,status,metadata,created_at"""),
      {"id":str(record_id),"key":key,"uid":user["id"]}).mappings().first()
    if not row: raise HTTPException(404,"Pending request not found")
    db.commit()
    return dict(row)
