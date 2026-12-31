from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_ENV: str = "development"
    APP_NAME: str = "TrustVault"
    API_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "dev-only-secret-change-in-production-trustvault-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Database
    DATABASE_URL: str = "sqlite:///./data/trustvault.db"

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # Storage (ciphertext only)
    STORAGE_BACKEND: str = "local"
    S3_ENDPOINT_URL: str = "http://localhost:9000"
    S3_ACCESS_KEY: str = "trustvault_minio"
    S3_SECRET_KEY: str = "trustvault_minio_secret"
    S3_BUCKET: str = "trustvault-ciphertext"
    S3_REGION: str = "ap-south-1"
    LOCAL_STORAGE_DIR: str = "./data/ciphertext"

    # Chain Abstraction
    ACTIVE_CHAIN: str = "local"
    CHAIN_RPC_URL: str = "http://127.0.0.1:8545"
    CHAIN_ID: int = 31337
    DEPLOYER_PRIVATE_KEY: str = ""
    ANCHOR_REGISTRY_ADDRESS: str = ""
    AGREEMENT_ESCROW_ADDRESS: str = ""
    CREDENTIAL_REGISTRY_ADDRESS: str = ""
    RECOVERY_MODULE_ADDRESS: str = ""
    PAYMASTER_ADDRESS: str = ""

    # Swappable Providers
    OTP_PROVIDER: str = "mock"
    SMS_PROVIDER: str = "mock"
    REMITTANCE_PROVIDER: str = "mock"
    LLM_PROVIDER: str = "local_rules"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"
    HOSTED_LLM_API_KEY: str = ""
    OCR_PROVIDER: str = "auto"
    VOICE_STT_PROVIDER: str = "browser_fallback"
    VOICE_TTS_PROVIDER: str = "browser_fallback"

    # WebAuthn
    WEBAUTHN_RP_ID: str = "localhost"
    WEBAUTHN_RP_NAME: str = "TrustVault"
    WEBAUTHN_ORIGIN: str = "http://localhost:3000"

    # Security / Privacy
    RATE_LIMIT_PER_MINUTE: int = 120
    MAX_UPLOAD_MB: int = 10
    DP_EPSILON: float = 1.0
    ENABLE_OTEL: bool = False

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
