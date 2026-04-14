"""Schema validation helpers for ia_challenge."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

from sqlalchemy import inspect
from sqlalchemy.engine import Engine
from sqlalchemy.sql.type_api import TypeEngine


class SchemaValidationError(ValueError):
    """Raised when a table schema does not meet the required contract."""


@dataclass(frozen=True)
class ColumnSpec:
    """Expected definition for a table column."""

    name: str
    type_: str | type[TypeEngine] | TypeEngine | None = None
    nullable: bool | None = None


def _type_repr(type_: str | type[TypeEngine] | TypeEngine | None) -> str | None:
    if type_ is None:
        return None
    if isinstance(type_, str):
        return _normalize_type_name(type_.lower())
    if isinstance(type_, type) and issubclass(type_, TypeEngine):
        return _normalize_type_name(type_.__name__.lower())
    if isinstance(type_, TypeEngine):
        return _normalize_type_name(type(type_).__name__.lower())
    msg = f"Unsupported type specification: {type(type_).__name__}"
    raise TypeError(msg)


def _normalize_type_name(name: str) -> str:
    synonyms = {
        "varchar": "string",
        "text": "string",
        "longtext": "string",
    }
    return synonyms.get(name, name)


def ensure_tables_exist(engine: Engine, tables: Iterable[str], schema: str | None = None) -> None:
    """Validate that the listed tables are present in the database."""

    inspector = inspect(engine)
    available = {table.lower() for table in inspector.get_table_names(schema=schema)}
    missing = [table for table in tables if table.lower() not in available]
    if missing:
        raise SchemaValidationError(f"Missing tables: {', '.join(missing)}")


def validate_table_schema(
    engine: Engine,
    table_name: str,
    expected_columns: Sequence[ColumnSpec],
    schema: str | None = None,
) -> None:
    """Check that a table matches the expected column layout."""

    inspector = inspect(engine)
    columns = {col["name"].lower(): col for col in inspector.get_columns(table_name, schema=schema)}
    if not columns:
        raise SchemaValidationError(f"Table '{table_name}' not found")

    missing = []
    type_mismatches = []
    nullability_mismatches = []

    for spec in expected_columns:
        column = columns.get(spec.name.lower())
        if column is None:
            missing.append(spec.name)
            continue

        expected_type = _type_repr(spec.type_)
        if expected_type is not None:
            actual_type = _type_repr(column["type"])
            if actual_type != expected_type:
                type_mismatches.append((spec.name, expected_type, actual_type))

        if spec.nullable is not None and bool(column.get("nullable")) != spec.nullable:
            nullability_mismatches.append((spec.name, spec.nullable, bool(column.get("nullable"))))

    problems: list[str] = []
    if missing:
        problems.append(f"missing columns: {', '.join(missing)}")
    if type_mismatches:
        formatted = ", ".join(
            f"{name} expected {expected} got {actual}" for name, expected, actual in type_mismatches
        )
        problems.append(f"type mismatches: {formatted}")
    if nullability_mismatches:
        formatted = ", ".join(
            f"{name} expected nullable={expected} got {actual}"
            for name, expected, actual in nullability_mismatches
        )
        problems.append(f"nullability mismatches: {formatted}")

    if problems:
        raise SchemaValidationError(
            f"Table '{table_name}' failed validation: " + "; ".join(problems)
        )


__all__ = [
    "SchemaValidationError",
    "ColumnSpec",
    "ensure_tables_exist",
    "validate_table_schema",
]
