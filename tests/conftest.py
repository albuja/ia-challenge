"""Common pytest fixtures for the ia_challenge test suite."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


@pytest.fixture
def sqlite_engine(tmp_path: Path) -> Engine:
    """Provide a temporary SQLite engine for tests."""

    db_path = tmp_path / "test.sqlite"
    engine = create_engine(f"sqlite+pysqlite:///{db_path}", future=True)
    try:
        yield engine
    finally:
        engine.dispose()
