from sqlalchemy import text
from sqlalchemy.orm import Session
import json
SERVICE_KEY="phealth"
def list_records(db:Session,limit:int=50):
 return db.execute(text("select id,service_key,title,description,status from public.service_records where service_key=:key order by created_at desc limit :limit"),{"key":SERVICE_KEY,"limit":limit}).mappings().all()
def create_record(db:Session,payload):
 row=db.execute(text("insert into public.service_records(service_key,title,description,metadata) values(:key,:title,:description,cast(:metadata as jsonb)) returning id,service_key,title,description,status"),{"key":SERVICE_KEY,"title":payload.title,"description":payload.description,"metadata":json.dumps(payload.metadata)}).mappings().one();db.commit();return row
