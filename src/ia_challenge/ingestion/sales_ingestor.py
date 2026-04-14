"""Sales ingestion entry point."""

from __future__ import annotations

from pandas import DataFrame
from sqlalchemy.engine import Engine

from ..db.schema_checks import ColumnSpec
from ..settings import Settings
from .base import TableIngestor


SALES_SCHEMA = (
    ColumnSpec("cod_factura", nullable=None),
    ColumnSpec("cod_sucursal", nullable=None),
    ColumnSpec("cod_cliente", nullable=None),
    ColumnSpec("cod_producto", nullable=None),
    ColumnSpec("fecha_venta", nullable=None),
    ColumnSpec("cantidad", nullable=None),
    ColumnSpec("precio_unitario", nullable=None),
    ColumnSpec("_loadtime", nullable=None),
)

_INGESTOR = TableIngestor("sales", schema=SALES_SCHEMA)


def ingest_sales(*, settings: Settings | None = None, engine: Engine | None = None) -> DataFrame:
    """Ingest the sales table and persist it in raw storage."""

    return _INGESTOR.run(settings=settings, engine=engine)


__all__ = ["ingest_sales", "SALES_SCHEMA"]
