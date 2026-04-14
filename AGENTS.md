**Setup**
- Python 3.10+; run `make install-dev` (wraps `pip install -e .[dev]`) before hacking so editable imports resolve under the `src` layout.
- Copy `env.example` to `.env` and fill credentials; config loads from `.env`, process env (prefix `IA_CHALLENGE_` with `__` for nesting), then `config/mysql.yaml`.
- Override the YAML config path with `IA_CHALLENGE_CONFIG_FILE` when you need an alternate stack; keep secrets out of git.

**Commands**
- `make lint` → `python -m ruff check src tests`; `make format` auto-formats via `python -m ruff format src tests` (line length 100).
- `make test` runs `pytest -ra --strict-markers`; suites rely on the bundled SQLite fixtures—no MySQL needed.
- Type-check manually with `python -m mypy src` (not exposed via Makefile but enforced in CI-equivalent workflows).
- `make pipeline` / `make dashboard` currently fail because `scripts/run_pipeline.py` and `scripts/generate_dashboard.py` are absent; restore those scripts before wiring these targets.

**Architecture**
- Package code lives in `src/ia_challenge`. Major modules: `settings.py` (central config), `db/connection.py` (SQLAlchemy engine helpers), `db/schema_checks.py` (schema validation), and `ingestion/` (table-specific wrappers around `TableIngestor`).
- Ingestion steps validate schemas via `ColumnSpec` before reading; update the schema tuple alongside any warehouse DDL change or ingestion will abort.
- Raw artifacts land in `data/raw` (configurable via `StorageSettings`); intermediate/curated dirs follow the same convention.

**Config**
- `get_settings()` is `@lru_cache`d; if you change env variables mid-run, call `ia_challenge.settings.get_settings.cache_clear()` (and `db.connection.refresh_engine()` if you already created an engine) before reloading modules.
- `config/mysql.yaml` ships with a public host placeholder; for local work set `IA_CHALLENGE_MYSQL__DRIVER=sqlite+pysqlite` and point `IA_CHALLENGE_MYSQL__DATABASE` at a temp path to avoid external connections.
- Logging pulls from `config/logging.yaml`; missing file falls back to `basicConfig`.

**Testing**
- Prefer the `sqlite_engine` fixture from `tests/conftest.py` when you need a database in new tests; it yields an isolated on-disk SQLite DB and is already used across the suite.
- Tests write parquet files under a temp `StorageSettings`; if you hardcode paths, mirror the `tmp_path` pattern from `tests/test_ingestion.py` to keep runs hermetic.

**Gotchas**
- There is no README or automation describing the pipeline; trust the code under `src/` and the config files—prose elsewhere may be stale or absent.
- The repo tracks empty placeholder folders (`analytics/`, `pipelines/`, `reporting/`, `scripts/`); keep them if you rely on them for module wiring but expect to add real implementations when extending the pipeline.
