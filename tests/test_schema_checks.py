from __future__ import annotations

import pytest
from sqlalchemy import Column, Integer, MetaData, String, Table

from ia_challenge.db.schema_checks import (
    ColumnSpec,
    SchemaValidationError,
    ensure_tables_exist,
    validate_table_schema,
)


def _create_customers_table(engine) -> None:
    metadata = MetaData()
    Table(
        "customers",
        metadata,
        Column("id", Integer, primary_key=True, nullable=False),
        Column("name", String(255), nullable=False),
        Column("email", String(255), nullable=True),
    )
    metadata.create_all(engine)


def test_ensure_tables_exist_passes(sqlite_engine) -> None:
    _create_customers_table(sqlite_engine)

    ensure_tables_exist(sqlite_engine, ["customers"])


def test_ensure_tables_exist_raises_for_missing(sqlite_engine) -> None:
    with pytest.raises(SchemaValidationError):
        ensure_tables_exist(sqlite_engine, ["missing_table"])


def test_validate_table_schema_success(sqlite_engine) -> None:
    _create_customers_table(sqlite_engine)

    validate_table_schema(
        sqlite_engine,
        "customers",
        [
            ColumnSpec("id", type_=Integer, nullable=False),
            ColumnSpec("name", type_=String, nullable=False),
            ColumnSpec("email", type_=String, nullable=True),
        ],
    )


def test_validate_table_schema_detects_missing_column(sqlite_engine) -> None:
    _create_customers_table(sqlite_engine)

    with pytest.raises(SchemaValidationError) as exc:
        validate_table_schema(
            sqlite_engine,
            "customers",
            [
                ColumnSpec("id", type_=Integer, nullable=False),
                ColumnSpec("name", type_=String, nullable=False),
                ColumnSpec("email", type_=String, nullable=True),
                ColumnSpec("status", type_=String, nullable=True),
            ],
        )

    assert "missing columns" in str(exc.value)


def test_validate_table_schema_detects_type_mismatch(sqlite_engine) -> None:
    _create_customers_table(sqlite_engine)

    with pytest.raises(SchemaValidationError) as exc:
        validate_table_schema(
            sqlite_engine,
            "customers",
            [
                ColumnSpec("id", type_=String, nullable=False),
                ColumnSpec("name", type_=String, nullable=False),
                ColumnSpec("email", type_=String, nullable=True),
            ],
        )

    assert "type mismatches" in str(exc.value)


def test_validate_table_schema_detects_nullability_mismatch(sqlite_engine) -> None:
    _create_customers_table(sqlite_engine)

    with pytest.raises(SchemaValidationError) as exc:
        validate_table_schema(
            sqlite_engine,
            "customers",
            [
                ColumnSpec("id", type_=Integer, nullable=False),
                ColumnSpec("name", type_=String, nullable=False),
                ColumnSpec("email", type_=String, nullable=False),
            ],
        )

    assert "nullability mismatches" in str(exc.value)
