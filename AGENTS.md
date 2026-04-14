**Setup**
- Python 3.10+; run `make install-dev` (editable install) before touching code or tests.
- Copy `env.example` → `.env` and populate secrets; settings load `.env` → env vars (`IA_CHALLENGE_` with `__` nesting) → YAML.
- Switch stacks with `IA_CHALLENGE_CONFIG_FILE=/path/to/alt.yaml`; never commit real credentials.

**Key Commands**
- `make lint` / `make format` wrap Ruff (100 char line limit); CI assumes both.
- `make test` runs pytest with strict markers and bundled SQLite fixtures (no MySQL required).
- Type-check manually via `python -m mypy src`; expected to pass before merge.
- `make pipeline` and `make dashboard` call `scripts/run_pipeline.py` / `scripts/generate_dashboard.py`; pass overrides with `CONFIG=`, `ENVIRONMENT=`, `LOG_LEVEL=`, `PIPELINE_FLAGS=`, `DASHBOARD_FLAGS=`.

**Architecture Notes**
- Core package: `src/ia_challenge`. Anchors: `settings.py` (config), `db/connection.py` (SQLAlchemy + caching), `db/schema_checks.py`, `ingestion/` modules (`TableIngestor` wrappers), `pipelines/commercial_pipeline.py`, `reporting/dashboard_builder.py`.
- Pipeline expects parquet inputs in `settings.storage.raw_dir`; writes cleansed data to `intermediate_dir` and curated outputs to `curated_dir`.
- Dashboard reads `commercial_sales.parquet` and emits `dashboards/comercial.html` unless overridden.

**Configuration Quirks**
- `get_settings()` is cached; after tweaking env vars call `ia_challenge.settings.get_settings.cache_clear()` and `ia_challenge.db.connection.refresh_engine()`.
- For local-only runs without MySQL, set `IA_CHALLENGE_MYSQL__DRIVER=sqlite+pysqlite` and point `IA_CHALLENGE_MYSQL__DATABASE` at a writable path.
- Logging uses `config/logging.yaml`; CLI `--log-level` overrides root level for a single run.

**Testing & Fixtures**
- Use `sqlite_engine` fixture from `tests/conftest.py` for DB-dependent tests; it provisions an isolated on-disk SQLite database.
- Tests that touch storage build temporary directories via `tmp_path`; mimic that pattern to keep runs hermetic.
- Regenerate dashboard or pipeline outputs in tests by injecting a bespoke `Settings(StorageSettings(...))` rather than touching real `data/`.

**Operational Tips**
- `scripts/run_pipeline.py --skip-ingest` assumes raw parquet already exists; combine with `--tables` to target specific ingestions.
- Dispose of SQLAlchemy engines (`engine.dispose()`) if you open new ones inside scripts or tests to avoid connection leakage.
- Keep committed sample parquet files under `data/` untouched unless tests depend on new fixtures.

**Docs Worth Reading**
- Fresh guidance lives in `README.md`, `docs/pipeline.md`, `docs/dashboard.md`, `docs/configuration.md`, and `config/ai/`—sync changes there when behaviour shifts.
