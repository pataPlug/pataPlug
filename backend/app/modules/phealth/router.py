from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.modules.phealth.schemas import PHealthRecordCreate
from app.modules.phealth import service
router=APIRouter()
@router.get("")
def list_items(limit:int=50,db:Session=Depends(get_db)):
 try:return {"items":[dict(x) for x in service.list_records(db,min(max(limit,1),100))]}
 except Exception as exc:raise HTTPException(503,"Database unavailable or migration not applied") from exc
@router.post("",status_code=201)
def create_item(payload:PHealthRecordCreate,db:Session=Depends(get_db)):
 try:return dict(service.create_record(db,payload))
 except Exception as exc:raise HTTPException(503,"Could not save record; check database configuration") from exc
