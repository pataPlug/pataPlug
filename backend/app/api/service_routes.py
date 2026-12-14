from uuid import UUID
from fastapi import APIRouter,Depends,HTTPException,Query
from pydantic import BaseModel,Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_user
router=APIRouter(prefix="/services",tags=["services"])
ALLOWED={"pdrive","pfood","psend","pmart","ppay","pfix","pstay","pbook","pchat","pevents","phome","pwork","plearn","ptravel","phealth","nenva"}
class RequestCreate(BaseModel):
 title:str=Field(min_length=3,max_length=180)
 description:str|None=Field(default=None,max_length=4000)
 metadata:dict=Field(default_factory=dict)
class RequestUpdate(BaseModel):status:str=Field(pattern="^(received|accepted|in_progress|completed|cancelled)$")
def check_service(key):
 if key not in ALLOWED:raise HTTPException(404,"Service not found")
 return key
@router.get("/{service_key}")
def list_requests(service_key:str,limit:int=Query(50,ge=1,le=100),db:Session=Depends(get_db),user=Depends(get_current_user)):
 key=check_service(service_key)
 try:
  rows=db.execute(text("select id,service_key,title,description,status,metadata,created_at from public.service_records where service_key=:key and owner_id=:owner order by created_at desc limit :limit"),{"key":key,"owner":user["id"],"limit":limit}).mappings().all()
  return {"items":[dict(row) for row in rows]}
 except Exception as exc:raise HTTPException(503,"Could not load service requests. Check the Supabase migration.") from exc
@router.post("/{service_key}",status_code=201)
def create_request(service_key:str,payload:RequestCreate,db:Session=Depends(get_db),user=Depends(get_current_user)):
 key=check_service(service_key)
 try:
  row=db.execute(text("insert into public.service_records(service_key,owner_id,title,description,metadata) values(:key,:owner,:title,:description,cast(:metadata as jsonb)) returning id,service_key,title,description,status,metadata,created_at"),{"key":key,"owner":user["id"],"title":payload.title,"description":payload.description,"metadata":__import__("json").dumps(payload.metadata)}).mappings().one();db.commit();return dict(row)
 except Exception as exc:
  db.rollback();raise HTTPException(503,"Could not save request. Check the Supabase migration.") from exc
@router.patch("/{service_key}/{record_id}")
def update_request(service_key:str,record_id:UUID,payload:RequestUpdate,db:Session=Depends(get_db),user=Depends(get_current_user)):
 key=check_service(service_key)
 try:
  row=db.execute(text("update public.service_records set status=:status,updated_at=now() where id=:id and service_key=:key and owner_id=:owner returning id,service_key,title,description,status,metadata,created_at"),{"status":payload.status,"id":str(record_id),"key":key,"owner":user["id"]}).mappings().first()
  if not row:raise HTTPException(404,"Request not found")
  db.commit();return dict(row)
 except HTTPException:raise
 except Exception as exc:
  db.rollback();raise HTTPException(503,"Could not update request") from exc
