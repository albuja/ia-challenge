# Configuration Guide

## Settings Hierarchy
The project centralises configuration in `ia_challenge.settings.Settings`, loaded with the following precedence:
1. Explicit keyword arguments supplied when instantiating `Settings`.
2. Values read from `.env` (UTF-8, located at the project root).
3. Environment variables prefixed with `IA_CHALLENGE_` and nested using `__` (e.g. `IA_CHALLENGE_MYSQL__HOST`).
4. YAML configuration file (`config/mysql.yaml` by default).

Override the YAML location with the `IA_CHALLENGE_CONFIG_FILE` environment variable or the `--config` flag on the CLI tools. After changing environment variables at runtime, clear the cached settings with `ia_challenge.settings.get_settings.cache_clear()` and refresh the SQLAlchemy engine via `ia_challenge.db.connection.refresh_engine()`.

## Storage Settings
- `storage.raw_dir`: default `data/raw`; ingestion writes raw parquet exports here.
- `storage.intermediate_dir`: default `data/intermediate`; pipeline writes cleansed snapshots when `save_intermediate` is enabled.
- `storage.curated_dir`: default `data/curated`; final enriched datasets and dashboard inputs live here.

All paths are resolved relative to the project root. Provide absolute overrides for alternative storage backends or temporary directories during testing.

## Database Settings
- Default driver is `mysql+pymysql` with placeholders for host, user, and database.
- For local development without MySQL, switch to SQLite:
  ```bash
  export IA_CHALLENGE_MYSQL__DRIVER=sqlite+pysqlite
  export IA_CHALLENGE_MYSQL__DATABASE=/tmp/ia_challenge.db
  ```
- Connection pooling and timeouts are configured through `pool_size` and `connect_timeout` fields. Additional query parameters can be supplied via the `query` dictionary.
- Use the `scripts/run_pipeline.py` `--log-level DEBUG` option to capture connection diagnostics when troubleshooting.

## Logging
- Logging configuration seeks `config/logging.yaml`; if unavailable, a basic console logger is initialised at the configured level (default `INFO`).
- Override the level for individual runs with the CLI `--log-level` flag or by setting `IA_CHALLENGE_LOGGING__LEVEL`.
- Update the YAML file to customise formatters, handlers, or destinations; ensure the schema matches the standard Python `dictConfig` structure.

## Environment Files
- Start by copying `env.example` to `.env` and fill in sensitive credentials (never commit `.env`).
- Masks for nested settings follow the Pydantic `env_nested_delimiter` of `__`, so a storage override would use `IA_CHALLENGE_STORAGE__RAW_DIR`.

## CLI Variable Passthrough
`Makefile` targets accept configurable variables that forward to the scripts:
- `CONFIG`: sets the YAML file path (`--config`).
- `ENVIRONMENT`: populates `IA_CHALLENGE_ENVIRONMENT` (`--environment`).
- `LOG_LEVEL`: enforces logging level.
- `PIPELINE_FLAGS` / `DASHBOARD_FLAGS`: additional raw arguments appended to each command.

## Operational Recommendations
- Version control YAML files but keep secrets in `.env` or environment variables.
- When deploying, set `IA_CHALLENGE_ENVIRONMENT` to distinguish configs across environments.
- Use separate storage directories per environment to prevent accidental overwrites.
- Document any non-standard overrides in `config/ai/context.md` so automation agents remain aligned with runtime expectations.
