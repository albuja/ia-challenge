# Dashboard Guide

## Overview
The dashboard turns curated sales data into an interactive HTML experience for commercial stakeholders. It highlights total revenue, recent trends, shop contribution, and product performance using Plotly visualisations. The generator lives in `ia_challenge.reporting.dashboard_builder` and is exposed through `scripts/generate_dashboard.py` and the `make dashboard` target.

## Prerequisites
- Run the commercial pipeline first so `storage.curated_dir/commercial_sales.parquet` exists and contains data.
- Install runtime dependencies (`make install-dev`) and ensure Plotly is available (included in `pyproject.toml`).
- Confirm the destination directory is writable; the default is `dashboards/comercial.html` under the project root.

## Building the Dashboard
### Using Make
```bash
make dashboard
```

Customise the run with variables:
```bash
make dashboard CONFIG=config/dev.yaml LOG_LEVEL=INFO
make dashboard DASHBOARD_FLAGS="--output dashboards/latest.html"
```

### Direct CLI
```bash
python scripts/generate_dashboard.py --help
```

Supported flags:
- `--config PATH`: override the YAML settings file location.
- `--environment NAME`: set the logical environment before loading settings.
- `--log-level LEVEL`: tune logging for the generation run.
- `--output PATH`: specify a custom HTML destination.

## Visual Components
- **Total vendido KPI**: Plotly indicator summarising aggregated revenue with currency formatting.
- **Tendencia diaria**: 30-day rolling revenue line chart showing daily totals and markers for each point.
- **Participacion por tienda**: Pie chart displaying shop share of total sales.
- **Ventas por producto**: Horizontal bar chart ranking products by revenue with auto-formatted labels.

The generated HTML embeds Plotly assets via CDN for lightweight distribution. Styling uses custom CSS for cards, grids, and typography with a bright, neutral palette.

## Customisation Tips
- Modify or add figures in `dashboard_builder.py` to introduce new KPIs or change chart types.
- Adjust the HTML template within `_render_dashboard_html` to update branding or layout elements.
- Supply an alternate output path when generating previews for stakeholders to avoid overwriting published versions.
- For automated publishing, integrate the CLI into a CI job and attach the HTML artefact to the build pipeline.

## Validation
- Automated coverage exists in `tests/test_dashboard_builder.py`, ensuring the HTML file is created and contains expected copy.
- After manual changes, regenerate the dashboard and open the resulting HTML in a browser to verify interactivity.
