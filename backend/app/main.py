from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os

app = FastAPI(title="PataPlug API", version="1.0.0", description="Kenya-first modular services discovery platform")

origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

MODULES = [
("PDrive","Transport"),("PFood","Food & restaurants"),("PSend","Parcel delivery"),("PMart","Shopping"),("PPay","Payments"),("PFix","Repairs & maintenance"),("PStay","Accommodation"),("PBook","Appointments"),("PChat","Messages"),("PEvents","Events & tickets"),("PHome","Home services"),("PWork","Jobs & work"),("PLearn","Learning"),("PTravel","Travel"),("PHealth","Healthcare"),("PFinance","Personal finance"),("PInsure","Insurance"),("PTransfer","Money transfers"),("PBills","Utility bills"),("PProperty","Property"),("PMove","Moving & relocation"),("PFurnish","Furniture & interiors"),("PEnergy","Energy & solar"),("PSecure","Security"),("PAuto","Vehicle services"),("PCars","Vehicles marketplace"),("PDriveSchool","Driving schools"),("PInspect","Inspections"),("PBeauty","Beauty & grooming"),("PFitness","Fitness & sports"),("PFamily","Child & family care"),("PCreative","Creative services"),("PCare","Personal care"),("PPet","Pet services"),("PLegal","Legal services"),("PConsult","Business professionals"),("PPrint","Printing & document services"),("PLogistics","Logistics & warehousing"),("PBusiness","Business support"),("PAgro","Agriculture"),("PMachinery","Machinery & equipment hire"),("PWholesale","Wholesale & suppliers"),("PBuild","Construction"),("PCommunity","Community & volunteering"),("PPublic","Public services directory"),("PRecycle","Waste & recycling"),("PFind","Lost & found"),("PCinema","Cinema"),("PMedia","Local media"),("PSports","Sports facilities"),("PExplore","Places & experiences")
]

class HealthResponse(BaseModel):
    status: str
    service: str
    version: str

@app.get("/api/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", service="PataPlug API", version="1.0.0")

@app.get("/api/services")
def list_services():
    return {"count": len(MODULES), "items": [{"code": code, "name": name, "availability": "directory_ready"} for code, name in MODULES]}

@app.get("/api/services/{code}")
def get_service(code: str):
    for module_code, name in MODULES:
        if module_code.lower() == code.lower():
            return {"code": module_code, "name": name, "availability": "directory_ready", "message": "Provider listings appear as businesses join PataPlug."}
    return {"detail": "Service category not found"}

@app.get("/")
def root():
    return {"name": "PataPlug API", "status": "running", "docs": "/docs"}
