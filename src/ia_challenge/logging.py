"""Logging configuration utilities for ia_challenge."""

from __future__ import annotations

import logging
from logging import Logger
from logging.config import dictConfig
from pathlib import Path
from typing import Any

import yaml

from .settings import get_settings


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        msg = f"Expected dict in logging YAML, got {type(data).__name__}"
        raise TypeError(msg)
    return data


def configure_logging(level_override: str | None = None) -> None:
    """Initialise logging using YAML config, falling back to a basic configuration."""

    settings = get_settings()
    config = _load_yaml(settings.logging.config_file)
    if config:
        dictConfig(config)
    else:
        logging.basicConfig(
            level=getattr(logging, (level_override or settings.logging.level).upper(), logging.INFO),
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )

    if level_override:
        logging.getLogger().setLevel(level_override.upper())


def get_logger(name: str) -> Logger:
    """Convenience helper that returns a configured logger."""

    configure_logging()
    return logging.getLogger(name)


__all__ = ["configure_logging", "get_logger"]
