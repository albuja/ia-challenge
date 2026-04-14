"""Database connection utilities for ia_challenge."""

from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from typing import Any, Iterator

from sqlalchemy import text
from sqlalchemy.engine import Engine, Connection, URL, create_engine
from sqlalchemy.exc import SQLAlchemyError

from ..settings import Settings, get_settings


class DatabaseConnectionError(RuntimeError):
    """Raised when the application cannot reach the database."""


def build_url(settings: Settings | None = None) -> URL:
    """Construct the SQLAlchemy URL from configured settings."""

    settings = settings or get_settings()
    mysql_cfg = settings.mysql

    if mysql_cfg.driver.startswith("sqlite"):
        return URL.create(mysql_cfg.driver, database=str(mysql_cfg.database))

    return URL.create(
        mysql_cfg.driver,
        username=mysql_cfg.user or None,
        password=mysql_cfg.password or None,
        host=mysql_cfg.host,
        port=mysql_cfg.port,
        database=mysql_cfg.database,
        query=mysql_cfg.query or None,
    )


def _build_engine_kwargs(settings: Settings) -> dict[str, Any]:
    base_kwargs: dict[str, Any] = {
        "pool_pre_ping": True,
    }

    if settings.mysql.driver.startswith("mysql"):
        base_kwargs["pool_size"] = settings.mysql.pool_size
        base_kwargs.setdefault("connect_args", {})
        base_kwargs["connect_args"]["connect_timeout"] = settings.mysql.connect_timeout

    return base_kwargs


def create_engine_from_settings(settings: Settings | None = None, **engine_kwargs: Any) -> Engine:
    """Create a SQLAlchemy engine using application settings."""

    settings = settings or get_settings()
    url = build_url(settings)
    kwargs = _build_engine_kwargs(settings)
    kwargs.update(engine_kwargs)
    return create_engine(url, **kwargs)


@lru_cache()
def get_engine() -> Engine:
    """Return a cached engine instance."""

    return create_engine_from_settings()


def refresh_engine() -> Engine:
    """Refresh and return the cached engine."""

    get_engine.cache_clear()  # type: ignore[attr-defined]
    return get_engine()


def check_connection(engine: Engine | None = None) -> bool:
    """Return True if a simple query succeeds, otherwise raise an error."""

    engine = engine or get_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as exc:  # pragma: no cover - re-raising
        raise DatabaseConnectionError("Unable to reach the database") from exc


@contextmanager
def get_connection(engine: Engine | None = None) -> Iterator[Connection]:
    """Yield a DBAPI connection from the engine context manager."""

    active_engine = engine or get_engine()
    connection = active_engine.connect()
    try:
        yield connection
    finally:
        connection.close()


__all__ = [
    "build_url",
    "create_engine_from_settings",
    "get_engine",
    "refresh_engine",
    "check_connection",
    "get_connection",
    "DatabaseConnectionError",
]
