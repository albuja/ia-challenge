"""Shops ingestion entry point."""

from __future__ import annotations

from pandas import DataFrame
from sqlalchemy.engine import Engine

from ..db.schema_checks import ColumnSpec
from ..settings import Settings
from .base import TableIngestor


SHOPS_SCHEMA = (
    ColumnSpec("id_sucursal", nullable=None),
    ColumnSpec("nombre_sucursal", nullable=None),
    ColumnSpec("ciudad", nullable=None),
    ColumnSpec("latitud", nullable=None),
    ColumnSpec("longitud", nullable=None),
    ColumnSpec("_loadtime", nullable=None),
)

_INGESTOR = TableIngestor("shops", schema=SHOPS_SCHEMA)


def ingest_shops(*, settings: Settings | None = None, engine: Engine | None = None) -> DataFrame:
    """Ingest the shops table and persist it in raw storage."""

    return _INGESTOR.run(settings=settings, engine=engine)


__all__ = ["ingest_shops", "SHOPS_SCHEMA"]
