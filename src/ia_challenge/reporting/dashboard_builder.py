"""Dashboard generation utilities for commercial analytics."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio

from ..settings import PROJECT_ROOT, Settings, get_settings


DEFAULT_DASHBOARD_PATH = PROJECT_ROOT / "dashboards" / "comercial.html"


@dataclass(frozen=True)
class DashboardArtifacts:
    """Paths and data references returned after building the dashboard."""

    output_path: Path


def _load_sales(settings: Settings) -> pd.DataFrame:
    sales_path = settings.storage.curated_dir / "commercial_sales.parquet"
    if not sales_path.exists():
        raise FileNotFoundError(
            "Curated sales dataset not found. Run the commercial pipeline before building the dashboard."
        )

    sales = pd.read_parquet(sales_path)
    if sales.empty:
        raise ValueError("Curated sales dataset is empty; cannot build dashboard.")
    return sales


def _prepare_sales(frame: pd.DataFrame) -> pd.DataFrame:
    sales = frame.copy()
    sales["sale_datetime"] = pd.to_datetime(sales["sale_datetime"], errors="coerce")
    sales = sales.dropna(subset=["sale_datetime"])

    sales["sale_total"] = pd.to_numeric(sales["sale_total"], errors="coerce").fillna(0.0)
    sales["shop_name"] = sales.get("shop_name", pd.Series([None] * len(sales))).fillna("Sin tienda")
    sales["product_name"] = sales.get("product_name", pd.Series([None] * len(sales))).fillna(
        "Sin producto"
    )

    return sales


def _build_kpi(total_sales: float) -> go.Figure:
    indicator = go.Figure(
        go.Indicator(
            mode="number",
            value=float(total_sales),
            number={"prefix": "$", "valueformat": ",.2f"},
            title={"text": "Total vendido"},
        )
    )
    indicator.update_layout(height=240, margin=dict(l=20, r=20, t=60, b=20))
    return indicator


def _build_daily_trend(sales: pd.DataFrame) -> px.line:
    daily = sales.copy()
    daily["sale_date"] = daily["sale_datetime"].dt.date

    max_day = daily["sale_date"].max()
    window_start = max_day - timedelta(days=29) if pd.notna(max_day) else None
    if window_start:
        daily = daily[daily["sale_date"] >= window_start]

    aggregated = (
        daily.groupby("sale_date", as_index=False)["sale_total"].sum().sort_values("sale_date")
    )

    fig = px.line(
        aggregated,
        x="sale_date",
        y="sale_total",
        title="Tendencia diaria (ultimos 30 dias)",
    )
    fig.update_traces(mode="lines+markers")
    fig.update_layout(yaxis_title="Ventas", xaxis_title="Fecha", height=360)
    return fig


def _build_shop_share(sales: pd.DataFrame) -> px.pie:
    share = (
        sales.assign(shop_name=sales["shop_name"].fillna("Sin tienda"))
        .groupby("shop_name", as_index=False)["sale_total"]
        .sum()
    )
    fig = px.pie(share, names="shop_name", values="sale_total", title="Participacion por tienda")
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(height=360)
    return fig


def _build_product_bar(sales: pd.DataFrame) -> px.bar:
    product_sales = (
        sales.assign(product_name=sales["product_name"].fillna("Sin producto"))
        .groupby("product_name", as_index=False)["sale_total"]
        .sum()
        .sort_values("sale_total", ascending=False)
    )
    fig = px.bar(
        product_sales,
        x="product_name",
        y="sale_total",
        title="Ventas por producto",
        text_auto=".2s",
    )
    fig.update_layout(xaxis_title="Producto", yaxis_title="Ventas", height=360)
    return fig


def _render_dashboard_html(
    kpi_fig: go.Figure,
    trend_fig: px.line,
    shop_fig: px.pie,
    product_fig: px.bar,
) -> str:
    kpi_html = pio.to_html(kpi_fig, include_plotlyjs="cdn", full_html=False)
    trend_html = pio.to_html(trend_fig, include_plotlyjs=False, full_html=False)
    shop_html = pio.to_html(shop_fig, include_plotlyjs=False, full_html=False)
    product_html = pio.to_html(product_fig, include_plotlyjs=False, full_html=False)

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    return f"""<!DOCTYPE html>
<html lang=\"es\">
<head>
  <meta charset=\"utf-8\" />
  <title>Dashboard Comercial</title>
  <style>
    body {{
      margin: 0;
      padding: 0 24px 48px;
      font-family: 'Segoe UI', Arial, sans-serif;
      background: #f6f7fb;
      color: #1f2933;
    }}
    header {{
      padding: 32px 0 16px;
      text-align: center;
    }}
    h1 {{
      margin: 0;
      font-size: 28px;
      letter-spacing: 0.5px;
    }}
    .subtitle {{
      color: #52606d;
      margin-top: 4px;
    }}
    .kpi {{
      max-width: 520px;
      margin: 0 auto 32px;
      background: white;
      border-radius: 16px;
      box-shadow: 0 12px 30px rgba(15, 23, 42, 0.08);
      padding: 16px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 24px;
      align-items: stretch;
    }}
    .card {{
      background: white;
      border-radius: 16px;
      box-shadow: 0 12px 30px rgba(15, 23, 42, 0.08);
      padding: 16px;
    }}
    footer {{
      margin-top: 40px;
      text-align: center;
      color: #7b8794;
      font-size: 14px;
    }}
  </style>
</head>
<body>
  <header>
    <h1>Dashboard Comercial</h1>
    <div class=\"subtitle\">Actualizado {generated_at}</div>
  </header>
  <section class=\"kpi\">
    {kpi_html}
  </section>
  <section class=\"grid\">
    <div class=\"card\">
      {trend_html}
    </div>
    <div class=\"card\">
      {shop_html}
    </div>
    <div class=\"card\">
      {product_html}
    </div>
  </section>
  <footer>
    Generado automaticamente por ia_challenge
  </footer>
</body>
</html>
"""


def build_commercial_dashboard(
    settings: Settings | None = None,
    *,
    output_path: Path | None = None,
) -> DashboardArtifacts:
    """Build the commercial HTML dashboard and return the generated artefact info."""

    settings = settings or get_settings()
    sales = _prepare_sales(_load_sales(settings))

    total_sales = sales["sale_total"].sum()
    kpi_fig = _build_kpi(total_sales)
    trend_fig = _build_daily_trend(sales)
    shop_fig = _build_shop_share(sales)
    product_fig = _build_product_bar(sales)

    html = _render_dashboard_html(kpi_fig, trend_fig, shop_fig, product_fig)

    destination = output_path or DEFAULT_DASHBOARD_PATH
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(html, encoding="utf-8")

    return DashboardArtifacts(destination)


__all__ = ["build_commercial_dashboard", "DashboardArtifacts"]
