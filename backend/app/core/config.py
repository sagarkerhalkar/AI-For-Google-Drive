from functools import cached_property
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "AI for Google Drive"
    app_version: str = "0.4.1"
    environment: str = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    web_origin: str = "http://localhost:3000"
    database_url: str = "sqlite:///./ai_drive_dev.db"
    jwt_secret: str = "development-only-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    reset_token_expire_minutes: int = 30
    token_encryption_key: str = ""
    google_cloud_project_id: str = "rosy-petal-499513-a0"
    google_workspace_organization: str = "nexttoppers.com"
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/v1/google/callback"
    google_scopes: str = "https://www.googleapis.com/auth/drive.readonly https://www.googleapis.com/auth/drive.activity.readonly openid email profile"

    @cached_property
    def cors_origins(self) -> list[str]:
        return list({self.web_origin, self.web_origin.replace("localhost", "127.0.0.1")})

    @property
    def is_development(self) -> bool:
        return self.environment.lower() in {"development", "dev", "local", "test"}

settings = Settings()
