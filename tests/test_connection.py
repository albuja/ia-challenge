from __future__ import annotations

from unittest import mock

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from ia_challenge.db.connection import (
    DatabaseConnectionError,
    build_url,
    check_connection,
    create_engine_from_settings,
)
from ia_challenge.settings import MySQLSettings, Settings


def test_build_url_mysql_renders_expected_string() -> None:
    settings = Settings(
        mysql=MySQLSettings(
            driver="mysql+pymysql",
            host="db.example.com",
            port=3307,
            user="app",
            password="secret",
            database="warehouse",
        )
    )

    url = build_url(settings)
    rendered = url.render_as_string(hide_password=False)

    assert rendered.startswith("mysql+pymysql://app:secret@db.example.com:3307/warehouse")


def test_create_engine_from_settings_connects(tmp_path) -> None:
    db_path = tmp_path / "test.sqlite"
    settings = Settings(
        mysql=MySQLSettings(
            driver="sqlite+pysqlite",
            database=str(db_path),
        )
    )

    engine = create_engine_from_settings(settings)
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        assert result.scalar_one() == 1


def test_check_connection_success(sqlite_engine) -> None:
    with sqlite_engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    assert check_connection(sqlite_engine) is True


def test_check_connection_failure(sqlite_engine) -> None:
    with mock.patch.object(
        sqlite_engine,
        "connect",
        side_effect=OperationalError("SELECT 1", {}, Exception("boom")),
    ):
        with pytest.raises(DatabaseConnectionError):
            check_connection(sqlite_engine)
