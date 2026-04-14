# IA Challenge Commercial Analytics

## Overview
- Consolidates transactional data from a relational source into curated commercial analytics artefacts.
- Ships opinionated ingestion utilities, a transformation pipeline, and a Plotly-powered dashboard for decision makers.
- Provides reproducible development tooling via `make` targets, automated tests, and typed configuration models.

## Repository Layout
- `src/ia_challenge/` – core package with ingestion, pipeline, reporting, database, and settings modules.
- `data/` – default storage root; contains `raw/`, `intermediate/`, and `curated/` parquet artefacts.
- `scripts/` – CLI entry points for running the pipeline (`run_pipeline.py`) and dashboard (`generate_dashboard.py`).
- `tests/` – pytest suite covering ingestion flows, pipeline outputs, and dashboard generation.
- `config/` – YAML configuration (`mysql.yaml`, `logging.yaml`) and AI documentation under `config/ai/`.
- `docs/` – in-depth guides on configuration, pipeline operations, and dashboard usage.

## Getting Started
1. Ensure Python 3.10 or newer is available.
2. (Optional) Create and activate a virtual environment.
3. Install dependencies:
   ```bash
   make install-dev
   ```
4. Copy the sample environment file and adjust secrets:
   ```bash
   cp env.example .env
   ```
5. Review `config/mysql.yaml` for database defaults or set environment overrides as needed.

## Configuration Model
- Settings load in this order: function kwargs → `.env` → environment variables (prefix `IA_CHALLENGE_` with `__` for nesting) → YAML file (`config/mysql.yaml` by default).
- Override the YAML path with `IA_CHALLENGE_CONFIG_FILE` or the `--config` flag on the CLIs.
- Storage directories default to `data/raw`, `data/intermediate`, and `data/curated`; ensure they are writable when running locally.
- Logging pulls from `config/logging.yaml`, falling back to a sensible console formatter when absent.
- Additional guidance lives in `docs/configuration.md`.

## Running the Data Pipeline
- Execute every ingestion step and rebuild curated sales outputs:
  ```bash
  make pipeline
  ```
- Customise execution via flags, for example:
  ```bash
  make pipeline PIPELINE_FLAGS="--tables customers sales"
  make pipeline CONFIG=config/dev.yaml LOG_LEVEL=DEBUG
  ```
- Direct CLI usage (see `docs/pipeline.md` for full option descriptions):
  ```bash
  python scripts/run_pipeline.py --help
  ```

## Generating the Dashboard
- Produces `dashboards/comercial.html` by default:
  ```bash
  make dashboard
  ```
- Override the output destination or configuration:
  ```bash
  make dashboard DASHBOARD_FLAGS="--output dashboards/latest.html"
  ```
- The dashboard visualises total revenue, rolling daily trends, shop contribution, and product sales.
- Refer to `docs/dashboard.md` for customisation and publishing tips.

## Development Workflow
- Linting: `make lint`
- Formatting: `make format`
- Tests: `make test`
- Coverage: `make coverage`
- Type checking (manual): `python -m mypy src`
- Use `make clean` to remove caches and build artefacts.

## Testing Strategy
- End-to-end pipeline test (`tests/test_commercial_pipeline.py`) validates transformations and stored parquet outputs.
- Dashboard test (`tests/test_dashboard_builder.py`) ensures HTML rendering and key components.
- Ingestion and schema checks include table validation via SQLAlchemy and pandas fixtures.

## Contributing Tips
- Follow the 100-character line length enforced by Ruff.
- Prefer typed functions; the project enables `disallow_untyped_defs` via mypy.
- Clear cached settings or engines when modifying environment variables at runtime using `ia_challenge.settings.get_settings.cache_clear()` and `ia_challenge.db.connection.refresh_engine()`.
- Additional AI-oriented usage notes are documented under `config/ai/`.

## Further Reading
- Pipeline operations: `docs/pipeline.md`
- Dashboard publishing: `docs/dashboard.md`
- Configuration deep dive: `docs/configuration.md`
- AI context and automation guidance: `config/ai/`
