import os
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, model_validator

class Settings(BaseSettings):
    PROJECT_NAME: str = "HisabPay Backend"
    VERSION: str = "1.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # Supply a unique random secret via environment; never use the development placeholder in production.
    JWT_SECRET_KEY: str = Field(default="local-only-change-this-secret-before-deploying-32chars", validation_alias="JWT_SECRET_KEY")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    FIREBASE_CREDENTIALS_PATH: Optional[str] = None
    FIREBASE_CREDENTIALS_JSON: Optional[str] = None
    FIREBASE_PROJECT_ID: Optional[str] = None
    FIREBASE_STORAGE_BUCKET: Optional[str] = None

    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    AI_MODEL: str = "gpt-4o-mini"

    CORS_ORIGINS: List[str] = [
        "http://localhost:8081",
        "http://localhost:19006",
        "http://localhost:3000",
        "exp://localhost:8081",
    ]
    DEFAULT_CURRENCY: str = "INR"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=True)

    @model_validator(mode="after")
    def validate_deployment_security(self):
        if self.ENVIRONMENT.lower() in {"production", "prod"}:
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production.")
            if self.JWT_SECRET_KEY.startswith("local-only-") or len(self.JWT_SECRET_KEY) < 32:
                raise ValueError("Set a unique JWT_SECRET_KEY of at least 32 characters in production.")
            if "*" in self.CORS_ORIGINS:
                raise ValueError("Wildcard CORS origins are not allowed in production.")
            if not self.FIREBASE_CREDENTIALS_PATH and not self.FIREBASE_CREDENTIALS_JSON:
                raise ValueError("Firebase credentials (FIREBASE_CREDENTIALS_PATH or FIREBASE_CREDENTIALS_JSON) are required in production.")
        return self

settings = Settings()
