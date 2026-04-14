"""Customers ingestion entry point."""

from __future__ import annotations

from pandas import DataFrame
from sqlalchemy.engine import Engine

from ..db.schema_checks import ColumnSpec
from ..settings import Settings
from .base import TableIngestor


CUSTOMERS_SCHEMA = (
    ColumnSpec("id_cliente", nullable=False),
    ColumnSpec("identificacion", nullable=None),
    ColumnSpec("nombre", nullable=None),
    ColumnSpec("email", nullable=None),
    ColumnSpec("telefono", nullable=None),
    ColumnSpec("direccion", nullable=None),
    ColumnSpec("estado", nullable=None),
    ColumnSpec("_loadtime", nullable=None),
)

_INGESTOR = TableIngestor("customers", schema=CUSTOMERS_SCHEMA)


def ingest_customers(
    *, settings: Settings | None = None, engine: Engine | None = None
) -> DataFrame:
    """Ingest the customers table and persist it in raw storage."""

    return _INGESTOR.run(settings=settings, engine=engine)


__all__ = ["ingest_customers", "CUSTOMERS_SCHEMA"]
