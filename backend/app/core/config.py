from pydantic_settings import BaseSettings,SettingsConfigDict
class Settings(BaseSettings):
 app_name:str="PataPlug API";app_env:str="development";api_v1_prefix:str="/api/v1";database_url:str="";cors_origins:str="http://localhost:5173";supabase_url:str="";supabase_anon_key:str=""
 model_config=SettingsConfigDict(env_file=".env",extra="ignore")
 @property
 def allowed_origins(self):return [x.strip() for x in self.cors_origins.split(",") if x.strip()]
settings=Settings()
