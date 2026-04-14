"""Ingestion package for ia_challenge."""

from .base import IngestionError, TableIngestor
from .customers_ingestor import ingest_customers
from .products_ingestor import ingest_products
from .sales_ingestor import ingest_sales
from .shops_ingestor import ingest_shops

__all__ = [
    "IngestionError",
    "TableIngestor",
    "ingest_customers",
    "ingest_products",
    "ingest_sales",
    "ingest_shops",
]
