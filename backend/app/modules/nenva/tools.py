import json
from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi import HTTPException

SERVICE_KEYS={"pfix","pstay","pbook","pchat","pevents","phome","pwork","plearn","ptravel","phealth"}

TOOL_DEFINITIONS=[
 {"type":"function","function":{"name":"search_marketplace","description":"Search available PFood or PMart listings for the user. This is read-only.","parameters":{"type":"object","properties":{"service_key":{"type":"string","enum":["pfood","pmart"]},"query":{"type":"string","description":"Product or food keywords"}},"required":["service_key","query"]}}},
 {"type":"function","function":{"name":"prepare_service_request","description":"Prepare a service enquiry for the user to review. This does not submit or book it. The user must explicitly confirm it.","parameters":{"type":"object","properties":{"service_key":{"type":"string","enum":sorted(SERVICE_KEYS)},"title":{"type":"string"},"description":{"type":"string"},"metadata":{"type":"object"}},"required":["service_key","title","description"]}}}
]

def search_marketplace(db:Session,service_key:str,query:str):
 if service_key not in {"pfood","pmart"}: raise HTTPException(422,"Unsupported marketplace service")
 rows=db.execute(text("""select l.id,l.title,l.description,l.category,l.price_kes,l.price_unit,p.display_name as vendor,p.county
   from public.listings l join public.providers p on p.id=l.provider_id
   where l.service_key=:key and l.available=true and p.active=true
   and (l.stock_quantity is null or l.stock_quantity>0)
   and (l.title ilike :query or coalesce(l.description,'') ilike :query or coalesce(l.category,'') ilike :query)
   order by l.created_at desc limit 8"""),{"key":service_key,"query":"%"+query[:100]+"%"}).mappings().all()
 return [dict(x) for x in rows]

def prepare_request(db:Session,user_id:str,args:dict,prompt:str):
 key=args.get("service_key")
 if key not in SERVICE_KEYS: raise HTTPException(422,"Unsupported service request")
 title=str(args.get("title","")).strip()[:180]
 description=str(args.get("description","")).strip()[:4000]
 metadata=args.get("metadata") if isinstance(args.get("metadata"),dict) else {}
 if len(title)<3 or len(description)<3: raise HTTPException(422,"Request details are incomplete")
 row=db.execute(text("""insert into public.nenva_tasks(user_id,prompt,status,result)
   values(:uid,:prompt,'awaiting_confirmation',cast(:result as jsonb))
   returning id,created_at"""),{"uid":user_id,"prompt":prompt,"result":json.dumps({"action":{"service_key":key,"title":title,"description":description,"metadata":metadata}})}).mappings().one()
 db.commit()
 return {"id":str(row["id"]),"service_key":key,"title":title,"description":description}
