from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "RepoLens"
    app_env: str = "development"
    database_url: str = f"sqlite:///{(ROOT_DIR / 'repolens.db').as_posix()}"
    github_token: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    github_request_timeout: float = 15.0
    github_max_concurrency: int = 2
    search_cache_ttl_seconds: int = 300
    trending_refresh_interval_minutes: int = 60

    model_config = SettingsConfigDict(
        env_file=[str(ROOT_DIR / ".env"), ".env"],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

