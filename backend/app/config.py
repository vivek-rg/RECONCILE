from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

_project_root = Path(__file__).resolve().parent.parent.parent
_env_file = _project_root / ".env"
if _env_file.exists():
    load_dotenv(_env_file)
else:
    load_dotenv()
_default_db = (_project_root / "reconcile.db").resolve()



class Settings(BaseSettings):
    """RECONCILE v3 Application Settings."""

    APP_NAME: str = "Reconcile"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "reconcile_secret_key_change_in_production_32_bytes_min"
    API_V1_STR: str = "/api/v1"

    # Database URLs (Supabase PostgreSQL is the authoritative single source of truth)
    DATABASE_URL: Optional[str] = None
    DATABASE_URL_SYNC: Optional[str] = None

    # Supabase & PostgreSQL Settings
    SUPABASE_URL: str = "https://jryfalzljyviufkdqajg.supabase.co"
    SUPABASE_ANON_KEY: Optional[str] = None
    SUPABASE_SERVICE_ROLE_KEY: Optional[str] = None

    # LLM Settings (Groq Multi-Key Rotation)
    GROQ_KEY: Optional[str] = None
    GROQ_KEY2: Optional[str] = None
    GROQ_KEY3: Optional[str] = None
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    # Twilio WhatsApp
    TWILIO_ACCOUNT_SID: Optional[str] = None
    TWILIO_AUTH_TOKEN: Optional[str] = None
    TWILIO_WHATSAPP_FROM: str = "whatsapp:+14155238886"

    # SMTP Fallback
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: str = "procurement@reconcile-demo.com"

    # Signal Ingestion
    OPEN_METEO_API_URL: str = "https://api.open-meteo.com/v1/forecast"
    WEATHER_POLL_INTERVAL_HOURS: int = 6
    WEATHER_SEVERITY_WIND_THRESHOLD_KMH: float = 80.0
    WEATHER_SEVERITY_PRECIPITATION_MM: float = 100.0

    # Policy & Governance Thresholds
    AUTO_PROCEED_SAVINGS_CAP_USD: float = 5000.0
    MAX_SINGLE_SOURCE_CAP: float = 0.65
    REPLY_CONFIDENCE_THRESHOLD: float = 0.75

    model_config = SettingsConfigDict(
        env_file=[".env", "../.env"],
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
