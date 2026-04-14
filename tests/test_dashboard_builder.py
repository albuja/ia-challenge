from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd

from ia_challenge.reporting.dashboard_builder import build_commercial_dashboard
from ia_challenge.settings import Settings, StorageSettings


def test_build_commercial_dashboard_generates_html(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    intermediate_dir = tmp_path / "intermediate"
    curated_dir = tmp_path / "curated"
    raw_dir.mkdir()
    intermediate_dir.mkdir()
    curated_dir.mkdir()

    now = datetime(2024, 4, 30, 12, 0, 0)
    data = pd.DataFrame(
        [
            {
                "sale_id": 1,
                "sale_datetime": now - timedelta(days=2),
                "sale_total": 150.0,
                "shop_name": "Quito Centro",
                "product_name": "Widget",
            },
            {
                "sale_id": 2,
                "sale_datetime": now - timedelta(days=1),
                "sale_total": 200.0,
                "shop_name": "Guayaquil Norte",
                "product_name": "Gizmo",
            },
            {
                "sale_id": 3,
                "sale_datetime": now,
                "sale_total": 50.0,
                "shop_name": "Quito Centro",
                "product_name": "Widget",
            },
        ]
    )
    data.to_parquet(curated_dir / "commercial_sales.parquet", index=False)

    settings = Settings(
        storage=StorageSettings(
            raw_dir=raw_dir,
            intermediate_dir=intermediate_dir,
            curated_dir=curated_dir,
        )
    )

    output_path = tmp_path / "dashboards" / "comercial.html"
    artefact = build_commercial_dashboard(settings=settings, output_path=output_path)

    assert artefact.output_path.exists()

    html = artefact.output_path.read_text(encoding="utf-8")
    assert "Dashboard Comercial" in html
    assert "Total vendido" in html
    assert "Participacion por tienda" in html
    assert "Ventas por producto" in html
