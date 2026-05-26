from pydantic_settings import BaseSettings
from pydantic import field_validator
import secrets


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://helix:helix@postgres:5432/helix"
    redis_url: str = "redis://redis:6379/0"

    # Security
    secret_key: str = secrets.token_hex(32)
    encryption_key: str = ""  # Fernet key — auto-generated if empty
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    # Semantic cache
    cache_enabled: bool = True
    cache_similarity_threshold: float = 0.95
    cache_ttl_hours: int = 24

    # Gateway
    default_timeout_seconds: int = 120
    max_retries: int = 2

    # CORS
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
