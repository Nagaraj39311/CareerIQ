from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator, model_validator


DEVELOPMENT_SECRET_KEY = "development-only-secret-change-in-production"
EXAMPLE_SECRET_KEYS = {
    DEVELOPMENT_SECRET_KEY,
    "change-this-to-a-long-random-secret",
    "replace-with-a-long-random-production-secret",
}


class Settings(BaseSettings):
    app_name: str = "CareerIQ"
    app_env: str = "development"
    secret_key: str = DEVELOPMENT_SECRET_KEY
    database_url: str = "sqlite:///./careeriq.db"
    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    openai_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    openai_model: str = "gpt-4o-mini"
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    access_token_expire_minutes: int = 60
    cors_origins: str = "http://localhost:5500,http://127.0.0.1:5500"
    upload_directory: str = "uploads"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        url = value.strip() if isinstance(value, str) else value
        if isinstance(url, str):
            if url.startswith("postgres://"):
                return "postgresql+psycopg://" + url.removeprefix("postgres://")
            if url.startswith("postgresql://"):
                return "postgresql+psycopg://" + url.removeprefix("postgresql://")
        return url

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        if self.app_env.strip().lower() in {"prod", "production"}:
            if self.secret_key in EXAMPLE_SECRET_KEYS or len(self.secret_key) < 32:
                raise ValueError(
                    "Production requires a configured SECRET_KEY of at least 32 characters"
                )
        return self


settings = Settings()
