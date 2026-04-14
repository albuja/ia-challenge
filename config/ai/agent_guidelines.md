# AI Agent Execution Guidelines

## Environment Preparation
- Always initialise the workspace with `make install-dev` to ensure editable installs resolve under `src/`.
- Copy `env.example` to `.env` and populate required secrets if tasks touch external systems.
- Use virtual environments when possible to avoid polluting system packages.

## Tooling Expectations
- Prefer project-provided `make` targets for linting, formatting, testing, and artefact generation.
- For filesystem interactions, use repository-aware helpers (`Read`, `Write`, `apply_patch`) instead of shell utilities that bypass guardrails.
- Manage configuration via environment variables or CLI flags; avoid modifying committed YAML defaults unless explicitly requested.

## Coding Standards
- Maintain type hints; mypy runs with `disallow_untyped_defs`.
- Respect Ruff configuration (line length 100, target Python 3.10).
- Persist readable logging and avoid excessive inline comments—document intent in the new markdown files when context is non-obvious.

## Testing Discipline
- Run `make test` after substantial code changes; add focused tests in `tests/` mirroring existing patterns.
- Use isolated SQLite fixtures provided in `tests/conftest.py` when exercising database-dependent code.
- Capture coverage metrics with `make coverage` when validating broader modifications.

## Documentation Duties
- Update `README.md` and `docs/` guides when behaviour changes.
- Record AI-specific considerations or runtime assumptions in `config/ai/context.md` so future agents inherit accurate knowledge.
- Follow ASCII-only rule unless interacting with files that already include Unicode glyphs.

## Safety and Data Handling
- Keep secrets out of version control; rely on environment variables or external secret stores.
- Validate schema changes across ingestion and pipeline modules to prevent data quality regressions.
- Dispose of SQLAlchemy engines after use in long-running scripts to avoid connection leaks.

## Operational Runbook
- Use `make pipeline PIPELINE_FLAGS="--skip-ingest"` when only transformations are required.
- Trigger dashboard builds with `make dashboard DASHBOARD_FLAGS="--output dashboards/preview.html"` for review artefacts.
- Clear cached settings and engines when toggling configuration during a single session using `get_settings.cache_clear()` and `refresh_engine()`.
