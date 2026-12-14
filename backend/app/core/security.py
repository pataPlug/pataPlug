import httpx
from fastapi import Depends,HTTPException
from fastapi.security import HTTPAuthorizationCredentials,HTTPBearer
from app.core.config import settings
bearer=HTTPBearer(auto_error=False)
def get_current_user(credentials:HTTPAuthorizationCredentials=Depends(bearer)):
 if not credentials:raise HTTPException(401,"Sign in to continue")
 if not settings.supabase_url or not settings.supabase_anon_key:raise HTTPException(503,"Supabase authentication is not configured")
 try:
  response=httpx.get(settings.supabase_url.rstrip("/")+"/auth/v1/user",headers={"apikey":settings.supabase_anon_key,"Authorization":"Bearer "+credentials.credentials},timeout=8)
  if response.status_code!=200:raise HTTPException(401,"Your session is invalid or expired")
  user=response.json()
  if not user.get("id"):raise HTTPException(401,"Invalid account session")
  return user
 except httpx.HTTPError as exc:raise HTTPException(503,"Authentication service is temporarily unavailable") from exc
