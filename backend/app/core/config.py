from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    database_url: str = "sqlite:///./data/portfolio.db"
    jwt_secret: str = "change-me-to-a-long-random-string-32chars"
    admin_username: str = "admin"
    admin_password: str = "change-this-password"
    github_username: str = "pankajkumar8709"
    github_token: str = ""
    upload_dir: str = "./uploads"
    cookie_secure: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.app_env == "production":
            if self.jwt_secret == "change-me-to-a-long-random-string-32chars" or len(self.jwt_secret) < 32:
                raise ValueError("JWT_SECRET must be changed and at least 32 characters in production")
            if self.admin_password == "change-this-password" or len(self.admin_password) < 12:
                raise ValueError("ADMIN_PASSWORD must be changed and at least 12 characters in production")
        return self

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)


@lru_cache

def get_settings() -> Settings:
    return Settings()
