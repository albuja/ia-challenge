"""Products ingestion entry point."""

from __future__ import annotations

from pandas import DataFrame
from sqlalchemy.engine import Engine

from ..db.schema_checks import ColumnSpec
from ..settings import Settings
from .base import TableIngestor


PRODUCTS_SCHEMA = (
    ColumnSpec("id_producto", nullable=None),
    ColumnSpec("nombre_producto", nullable=None),
    ColumnSpec("descripcion", nullable=None),
    ColumnSpec("precio_unitario", nullable=None),
    ColumnSpec("stock", nullable=None),
    ColumnSpec("marca", nullable=None),
    ColumnSpec("_loadtime", nullable=None),
)

_INGESTOR = TableIngestor("products", schema=PRODUCTS_SCHEMA)


def ingest_products(*, settings: Settings | None = None, engine: Engine | None = None) -> DataFrame:
    """Ingest the products table and persist it in raw storage."""

    return _INGESTOR.run(settings=settings, engine=engine)


__all__ = ["ingest_products", "PRODUCTS_SCHEMA"]
