"""Application settings management for the ia_challenge package."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_FILE = PROJECT_ROOT / "config" / "mysql.yaml"
CONFIG_FILE_ENV = "IA_CHALLENGE_CONFIG_FILE"


class MySQLSettings(BaseModel):
    """Connection parameters for the MySQL source database."""

    driver: str = Field(default="mysql+pymysql")
    host: str = Field(default="localhost")
    port: int = Field(default=3306)
    user: str = Field(default="root")
    password: str = Field(default="", repr=False)
    database: str = Field(default="ia_challenge")
    connect_timeout: int = Field(default=10, ge=1)
    pool_size: int = Field(default=5, ge=1)
    query: dict[str, str] = Field(default_factory=dict)


class StorageSettings(BaseModel):
    """Filesystem locations for intermediate artifacts."""

    raw_dir: Path = Field(default=PROJECT_ROOT / "data" / "raw")
    intermediate_dir: Path = Field(default=PROJECT_ROOT / "data" / "intermediate")
    curated_dir: Path = Field(default=PROJECT_ROOT / "data" / "curated")


class LoggingSettings(BaseModel):
    """Path-based configuration for logging."""

    config_file: Path = Field(default=PROJECT_ROOT / "config" / "logging.yaml")
    level: str = Field(default="INFO")


class Settings(BaseSettings):
    """Main settings object loaded from env variables, .env files and YAML."""

    environment: str = Field(default="dev")
    mysql: MySQLSettings = Field(default_factory=MySQLSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)

    model_config = SettingsConfigDict(
        env_prefix="IA_CHALLENGE_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: Callable[[BaseSettings], dict[str, Any]],
        env_settings: Callable[[BaseSettings], dict[str, Any]],
        dotenv_settings: Callable[[BaseSettings], dict[str, Any]],
        file_secret_settings: Callable[[BaseSettings], dict[str, Any]],
    ) -> tuple[Callable[[BaseSettings], dict[str, Any]], ...]:
        """Customize how settings sources are merged."""

        def yaml_settings(_: BaseSettings | None = None) -> dict[str, Any]:
            config_path = Path(os.getenv(CONFIG_FILE_ENV, DEFAULT_CONFIG_FILE))
            if not config_path.exists():
                return {}
            with config_path.open("r", encoding="utf-8") as handle:
                data = yaml.safe_load(handle) or {}
            if not isinstance(data, dict):
                msg = f"Expected dict in YAML settings, got {type(data).__name__}"
                raise TypeError(msg)
            return data

        return (
            init_settings,
            dotenv_settings,
            env_settings,
            yaml_settings,
            file_secret_settings,
        )


@lru_cache()
def get_settings() -> Settings:
    """Return a cached Settings instance."""

    return Settings()


__all__ = ["Settings", "get_settings", "PROJECT_ROOT", "DEFAULT_CONFIG_FILE", "CONFIG_FILE_ENV"]
