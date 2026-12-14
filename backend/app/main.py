from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.router import api_router
app=FastAPI(title=settings.app_name,version="1.0.0",description="Modular PataPlug services API")
app.add_middleware(CORSMiddleware,allow_origins=settings.allowed_origins,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
app.include_router(api_router,prefix=settings.api_v1_prefix)
@app.get("/health",tags=["health"])
def health(): return {"status":"ok","service":"PataPlug API"}