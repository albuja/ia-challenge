"""Base ingestion utilities for ia_challenge."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import pandas as pd
from pandas import DataFrame
from sqlalchemy.engine import Engine

from ..db.connection import get_engine
from ..db.schema_checks import ColumnSpec, ensure_tables_exist, validate_table_schema
from ..logging import get_logger
from ..settings import Settings, get_settings


logger = get_logger(__name__)


class IngestionError(RuntimeError):
    """Raised when an ingestion step cannot complete successfully."""


@dataclass
class TableIngestor:
    """Ingest a relational table into the raw storage area."""

    table_name: str
    schema: Sequence[ColumnSpec] | None = None
    schema_name: str | None = None
    output_filename: str | None = None

    def run(
        self,
        *,
        settings: Settings | None = None,
        engine: Engine | None = None,
        columns: Sequence[str] | None = None,
    ) -> DataFrame:
        settings = settings or get_settings()
        engine = engine or get_engine()

        logger.info("Starting ingestion for table '%s'", self.table_name)

        if self.schema:
            ensure_tables_exist(engine, [self.table_name], schema=self.schema_name)
            validate_table_schema(engine, self.table_name, self.schema, schema=self.schema_name)

        try:
            df = pd.read_sql_table(self.table_name, engine, columns=list(columns) if columns else None)
        except Exception as exc:  # pragma: no cover - pandas/SQLAlchemy specific
            msg = f"Failed to read table '{self.table_name}': {exc}"
            raise IngestionError(msg) from exc

        output_path = self._resolve_output_path(settings)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        logger.debug("Writing %d rows to '%s'", len(df), output_path)
        df.to_parquet(output_path, index=False)

        logger.info("Completed ingestion for table '%s'", self.table_name)
        return df

    def _resolve_output_path(self, settings: Settings) -> Path:
        filename = self.output_filename or f"{self.table_name}.parquet"
        return settings.storage.raw_dir / filename


__all__ = ["TableIngestor", "IngestionError"]
