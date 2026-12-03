from functools import lru_cache
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "development"
    cors_origins: str = "http://localhost:3000"
    trusted_hosts: str = ""
    request_body_limit_bytes: int = 12582912
    rate_limit_per_minute: int = 120
    auth_rate_limit_per_minute: int = 20
    monitoring_metrics_token: str | None = None
    database_url: str
    supabase_url: str
    supabase_anon_key: str
    document_bucket: str = "private-legal-documents"
    max_document_size_bytes: int = 10485760
    document_text_encryption_key: str | None = None
    supabase_jwks_url: str
    supabase_jwt_issuer: str
    supabase_jwt_audience: str = "authenticated"
    ai_provider: str = "gemini"
    ai_api_key: str | None = None
    ai_base_url: str | None = None
    ai_model: str | None = None
    ai_max_output_tokens: int = 1800
    ai_request_timeout_seconds: int = 45
    embedding_model: str | None = None
    embedding_dimensions: int = 1536
    embedding_batch_size: int = 32
    bhashini_inference_api_key: str | None = None
    bhashini_translation_service_id: str = "ai4bharat/indictrans-v2-all-gpu--t4"
    bhashini_api_url: str = "https://dhruva-api.bhashini.gov.in/services/inference/pipeline"
    translation_max_characters: int = 12000
    translation_chunk_characters: int = 1800
    razorpay_key_id: str | None = None
    razorpay_key_secret: str | None = None
    razorpay_webhook_secret: str | None = None
    razorpay_api_base: str = "https://api.razorpay.com/v1"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        if not value.startswith(("postgresql+psycopg://", "postgresql://")):
            raise ValueError("DATABASE_URL must use PostgreSQL")
        return value

    @property
    def allowed_hosts(self) -> list[str]:
        return [x.strip() for x in self.trusted_hosts.split(",") if x.strip()]

    @property
    def allowed_origins(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()
