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
    leetcode_username: str = "pankaj8709"
    upload_dir: str = "./uploads"
    cookie_secure: bool = False
    # Number of reverse proxies in front of the app (0 = none). Used to find the real client IP.
    trusted_proxy_count: int = 0
    # Public base URL, e.g. https://example.com. Used for canonical links, sitemap and share tags.
    site_url: str = ""
    # Hours between automatic GitHub and LeetCode syncs. 0 disables the schedule.
    github_sync_hours: int = 6
    # Contact form email notifications. Disabled when smtp_host is empty.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_starttls: bool = True
    notify_email: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.app_env == "production":
            problems = []
            if self.jwt_secret == "change-me-to-a-long-random-string-32chars" or len(self.jwt_secret) < 32:
                problems.append("JWT_SECRET must be changed and at least 32 characters")
            if self.admin_password == "change-this-password" or len(self.admin_password) < 12:
                problems.append("ADMIN_PASSWORD must be changed and at least 12 characters")
            if not self.cookie_secure:
                problems.append("COOKIE_SECURE must be true (the site must be served over HTTPS)")
            if not self.site_url.startswith("https://"):
                problems.append("SITE_URL must be the public https:// address, e.g. https://example.com")
            if problems:
                raise ValueError("Invalid production settings: " + "; ".join(problems))
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)


@lru_cache
def get_settings() -> Settings:
    return Settings()
