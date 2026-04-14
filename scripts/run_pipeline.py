"""CLI entry point for executing the commercial data pipeline."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Sequence

from ia_challenge.db.connection import (
    DatabaseConnectionError,
    check_connection,
    create_engine_from_settings,
)
from ia_challenge.ingestion import (
    IngestionError,
    ingest_customers,
    ingest_products,
    ingest_sales,
    ingest_shops,
)
from ia_challenge.logging import configure_logging, get_logger
from ia_challenge.pipelines.commercial_pipeline import run_commercial_pipeline
from ia_challenge.settings import CONFIG_FILE_ENV, get_settings


INGESTION_STEPS = {
    "customers": ingest_customers,
    "products": ingest_products,
    "sales": ingest_sales,
    "shops": ingest_shops,
}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run ingestions and the commercial pipeline to refresh curated data.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Optional path to an alternate YAML configuration file.",
    )
    parser.add_argument(
        "--environment",
        help="Override the logical environment label (maps to IA_CHALLENGE_ENVIRONMENT).",
    )
    parser.add_argument(
        "--log-level",
        help="Force a specific log level (INFO, DEBUG, etc.).",
    )
    parser.add_argument(
        "--skip-ingest",
        action="store_true",
        help="Do not run any ingestion steps before executing the pipeline.",
    )
    parser.add_argument(
        "--tables",
        nargs="+",
        choices=sorted(INGESTION_STEPS.keys()),
        help="Subset of ingestion tables to refresh prior to the pipeline.",
    )
    parser.add_argument(
        "--no-save-intermediate",
        dest="save_intermediate",
        action="store_false",
        help="Skip writing intermediate parquet artefacts during the pipeline run.",
    )
    parser.set_defaults(save_intermediate=True)
    return parser


def _apply_overrides(config: Path | None, environment: str | None) -> Settings:
    if config:
        os.environ[CONFIG_FILE_ENV] = str(config)
    if environment:
        os.environ["IA_CHALLENGE_ENVIRONMENT"] = environment

    get_settings.cache_clear()  # type: ignore[attr-defined]
    return get_settings()


def _selected_tables(requested: Sequence[str] | None) -> list[str]:
    order = ["customers", "products", "sales", "shops"]
    if not requested:
        return order
    requested_set = set(requested)
    return [name for name in order if name in requested_set]


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.skip_ingest and args.tables:
        parser.error("--skip-ingest cannot be combined with --tables")

    settings = _apply_overrides(args.config, args.environment)
    configure_logging(args.log_level)
    logger = get_logger("scripts.run_pipeline")

    engine = None

    if not args.skip_ingest:
        selected = _selected_tables(args.tables)
        if not selected:
            logger.warning("No ingestion tables selected; skipping ingestion phase")
        else:
            logger.info("Preparing database engine for ingestion")
            engine = create_engine_from_settings(settings)
            try:
                check_connection(engine)
            except DatabaseConnectionError as exc:
                logger.error("Database connectivity check failed: %s", exc)
                return 1

            for table in selected:
                ingest_fn = INGESTION_STEPS[table]
                logger.info("Ingesting '%s' table", table)
                try:
                    frame = ingest_fn(settings=settings, engine=engine)
                except IngestionError as exc:
                    logger.error("Ingestion for '%s' failed: %s", table, exc)
                    return 1
                except Exception:  # pragma: no cover - defensive guardrail
                    logger.exception("Unexpected error while ingesting '%s'", table)
                    return 1
                else:
                    logger.info("Ingested %d rows from '%s'", len(frame.index), table)

            logger.info("Completed ingestion for %d table(s)", len(selected))

    try:
        result = run_commercial_pipeline(
            settings=settings,
            save_intermediate=args.save_intermediate,
        )
    except FileNotFoundError as exc:
        logger.error("Pipeline aborted: %s", exc)
        return 2
    except Exception:  # pragma: no cover - defensive guardrail
        logger.exception("Pipeline execution failed")
        return 2
    finally:
        if engine is not None:
            engine.dispose()

    logger.info(
        "Pipeline finished: %d enriched sales rows, %d shop metrics rows",
        len(result.sales.index),
        len(result.shop_metrics.index),
    )
    logger.info(
        "Curated sales dataset available at %s",
        settings.storage.curated_dir / "commercial_sales.parquet",
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
