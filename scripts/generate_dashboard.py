"""CLI entry point for building the commercial analytics dashboard."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Sequence

from ia_challenge.logging import configure_logging, get_logger
from ia_challenge.reporting.dashboard_builder import build_commercial_dashboard
from ia_challenge.settings import CONFIG_FILE_ENV, get_settings


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate the commercial HTML dashboard from curated datasets.",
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
        "--output",
        type=Path,
        help="Destination HTML file. Defaults to dashboards/comercial.html in the project root.",
    )
    return parser


def _apply_overrides(config: Path | None, environment: str | None) -> None:
    if config:
        os.environ[CONFIG_FILE_ENV] = str(config)
    if environment:
        os.environ["IA_CHALLENGE_ENVIRONMENT"] = environment
    get_settings.cache_clear()  # type: ignore[attr-defined]


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    _apply_overrides(args.config, args.environment)

    settings = get_settings()
    configure_logging(args.log_level)
    logger = get_logger("scripts.generate_dashboard")

    output_path = args.output if args.output else None

    try:
        artefact = build_commercial_dashboard(settings=settings, output_path=output_path)
    except FileNotFoundError as exc:
        logger.error("Dashboard build aborted: %s", exc)
        return 2
    except ValueError as exc:
        logger.error("Dashboard data validation failed: %s", exc)
        return 2
    except Exception:  # pragma: no cover - defensive guardrail
        logger.exception("Dashboard generation failed")
        return 2

    logger.info("Dashboard generated at %s", artefact.output_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
