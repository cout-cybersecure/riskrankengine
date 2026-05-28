"""Application configuration loaded from the environment.

All tunables live here so nothing reads ``os.environ`` directly. ``settings`` is
a module-level singleton imported across the app.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RISKRANK_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RiskRank Engine"
    environment: str = "development"
    log_level: str = "INFO"

    # Database. Defaults to a local SQLite file so the app and tests run with no
    # external services; docker-compose overrides this with a PostgreSQL DSN.
    database_url: str = "sqlite+pysqlite:///./riskrank.db"

    # When true the app creates tables from model metadata at startup. Handy for
    # local/SQLite runs and tests; disabled in containers that use Alembic.
    auto_create_tables: bool = True

    # SQL echo for debugging.
    db_echo: bool = False

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
