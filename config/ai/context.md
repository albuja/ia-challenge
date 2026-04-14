# IA Context Overview

## Business Goal
Deliver a reproducible commercial analytics stack that ingests transactional data, cleans and enriches it, and publishes interactive insights for business stakeholders. The solution must be automatable, observable, and easy for AI agents to operate without manual intervention.

## Data Domains
- **Customers**: identification, contact information, and status flags.
- **Products**: catalogue metadata, pricing, inventory, and brand.
- **Sales**: invoice-level transactions linking customers, products, and shops.
- **Shops**: physical location attributes for retail branches.

## Core Workflow
1. Ingest relational tables into parquet files via SQLAlchemy using `TableIngestor` utilities.
2. Execute the commercial pipeline to standardise and enrich data, persisting curated outputs.
3. Generate a Plotly HTML dashboard for commercial reporting.

The workflow is orchestrated through the CLIs located in `scripts/run_pipeline.py` and `scripts/generate_dashboard.py`, both accessible via the `Makefile`.

## Key Artefacts
- Raw snapshots: `data/raw/*.parquet`
- Intermediate cleansed data: `data/intermediate/*.parquet`
- Curated sales facts: `data/curated/commercial_sales.parquet`
- Dashboard deliverable: `dashboards/comercial.html`

## Observability Signals
- Structured logging configured via `config/logging.yaml` or overridden with `--log-level`.
- CLI return codes: `0` success, `1` ingestion/database failure, `2` pipeline/dashboard failure.
- Tests in `tests/` validate expected behaviour; run `make test` for regression checks.

## Automation Hooks
- `make install-dev` prepares the environment for both humans and AI agents.
- `make pipeline` and `make dashboard` encapsulate end-to-end jobs with parameter passthrough.
- Configuration overrides use environment variables or CLI flags documented in `docs/configuration.md`.

## Related Documentation
- `README.md`: high-level orientation and quickstart.
- `docs/pipeline.md`: detailed pipeline operations.
- `docs/dashboard.md`: dashboard generation and customisation guidance.
- `docs/configuration.md`: settings model and overrides.
