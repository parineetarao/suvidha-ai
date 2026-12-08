from functools import lru_cache
from typing import Literal
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Shared app settings. Others append fields here — don't restructure."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App identity / runtime mode
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    # Postgres — host differs between running on the developer's machine
    # (localhost) and running inside the backend container (the `postgres`
    # service name), so it's the one field docker-compose.yml overrides.
    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str
    postgres_port: int = 5432

    # Redis
    redis_url: str

    # CORS
    cors_origins: str = "http://localhost:3000"

    # Member 1 (Identity & Access) — auth/OTP config
    jwt_secret: str
    jwt_access_ttl_min: int = 15
    jwt_refresh_ttl_days: int = 30
    otp_pepper: str

    # SameSite of the refresh-token cookie: "strict" when the site and the API share one registrable
    # domain; "none" when they are on different domains (e.g. a vercel.app frontend and an API on
    # its own domain), otherwise the browser never sends the cookie and every reload logs the user out.
    refresh_cookie_samesite: Literal["strict", "lax", "none"] = "strict"

    sms_mode: str = "mock"
    msg91_api_key: str = ""
    msg91_template_id: str = "" 

    email_mode: str = "mock"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    email_from: str = "noreply@suvidhaai.local"

    # faster-whisper model for speech-to-text (VOICE_MODEL_SIZE). See reports/voice_eval.md before changing.
    voice_model_size: str = "large-v3-turbo"

    @property
    def database_url(self) -> str:
        # Credentials are URL-encoded so passwords containing @, :, / or # don't break parsing.
        return (
            f"postgresql+psycopg://{quote_plus(self.postgres_user)}:{quote_plus(self.postgres_password)}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
