from typing import List, Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "AI-SecureTour Backend"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    STORAGE_MODE: Literal["memory", "supabase"] = "supabase"

    # New Supabase key variable names (never commit or log actual values)
    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""
    SUPABASE_SECRET_KEY: str = ""
    AUTH_MODE: Literal["supabase", "local_dev"] = "supabase"

    # Temporary local JWT signing until M1 switches fully to Supabase Auth JWT verification.
    # No hardcoded secret default is permitted.
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    # Explicit allowlist only (never combine "*" with allow_credentials=True)
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    HONEYTOKEN_SECRET_HEADER: str = "X-Internal-Debug-Key"
    HONEYTOKEN_SECRET_VALUE: str = ""

    MAX_PEDESTRIAN_SPEED_KMH: float = 40.0
    MAX_VEHICLE_SPEED_KMH: float = 160.0
    TELEPORTATION_MAX_SPEED_KMH: float = 300.0
    DEFAULT_GROUP_RADIUS_METERS: float = 150.0


settings = Settings()
