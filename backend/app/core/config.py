from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI-SecureTour Backend"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    
    JWT_SECRET: str = "ai-securetour-super-secret-key-2026-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    
    CORS_ORIGINS: List[str] = ["*"]
    
    HONEYTOKEN_SECRET_HEADER: str = "X-Internal-Debug-Key"
    HONEYTOKEN_SECRET_VALUE: str = "sec_honey_token_99x_fake"
    
    MAX_PEDESTRIAN_SPEED_KMH: float = 40.0
    MAX_VEHICLE_SPEED_KMH: float = 160.0
    TELEPORTATION_MAX_SPEED_KMH: float = 300.0
    DEFAULT_GROUP_RADIUS_METERS: float = 150.0

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
