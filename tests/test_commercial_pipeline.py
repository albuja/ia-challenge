from __future__ import annotations

from datetime import datetime

import pandas as pd

from ia_challenge.pipelines.commercial_pipeline import run_commercial_pipeline
from ia_challenge.settings import Settings, StorageSettings


def test_commercial_pipeline_builds_enriched_views(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    intermediate_dir = tmp_path / "intermediate"
    curated_dir = tmp_path / "curated"

    raw_dir.mkdir()

    customers_df = pd.DataFrame(
        [
            {
                "id_cliente": 1,
                "identificacion": "  ABC123  ",
                "nombre": " Alice Smith ",
                "email": "ALICE@example.com",
                "telefono": "+1 (555) 0100",
                "direccion": "  1 Main St ",
                "estado": "Activo",
                "_loadtime": datetime(2024, 1, 1, 9, 0, 0),
            },
            {
                "id_cliente": 2,
                "identificacion": "XYZ789",
                "nombre": "Bob Jones",
                "email": "bob@example.com",
                "telefono": None,
                "direccion": None,
                "estado": "INACTIVO",
                "_loadtime": datetime(2024, 1, 2, 8, 30, 0),
            },
        ]
    )
    customers_df.to_parquet(raw_dir / "customers.parquet", index=False)

    products_df = pd.DataFrame(
        [
            {
                "id_producto": 10,
                "nombre_producto": "Widget Deluxe",
                "descripcion": "Premium gadget",
                "precio_unitario": 120.0,
                "stock": 5,
                "marca": "Acme",
                "_loadtime": datetime(2024, 1, 1, 7, 0, 0),
            },
            {
                "id_producto": 11,
                "nombre_producto": "Widget Basic",
                "descripcion": "Budget gadget",
                "precio_unitario": 20.0,
                "stock": 50,
                "marca": "Acme",
                "_loadtime": datetime(2024, 1, 1, 7, 5, 0),
            },
        ]
    )
    products_df.to_parquet(raw_dir / "products.parquet", index=False)

    shops_df = pd.DataFrame(
        [
            {
                "id_sucursal": 900,
                "nombre_sucursal": "Quito Centro",
                "ciudad": "Quito",
                "latitud": -0.1807,
                "longitud": -78.4678,
                "_loadtime": datetime(2024, 1, 1, 6, 0, 0),
            },
            {
                "id_sucursal": 901,
                "nombre_sucursal": "Guayaquil Norte",
                "ciudad": "Guayaquil",
                "latitud": -2.1461,
                "longitud": -79.9667,
                "_loadtime": datetime(2024, 1, 1, 6, 15, 0),
            },
        ]
    )
    shops_df.to_parquet(raw_dir / "shops.parquet", index=False)

    sales_df = pd.DataFrame(
        [
            {
                "cod_factura": 1001,
                "cod_sucursal": 900,
                "cod_cliente": 1,
                "cod_producto": 10,
                "fecha_venta": datetime(2024, 3, 1, 10, 0, 0),
                "cantidad": 2,
                "precio_unitario": 110.0,
                "_loadtime": datetime(2024, 3, 1, 18, 0, 0),
            },
            {
                "cod_factura": 1002,
                "cod_sucursal": 900,
                "cod_cliente": 1,
                "cod_producto": 11,
                "fecha_venta": datetime(2024, 3, 5, 11, 30, 0),
                "cantidad": 1,
                "precio_unitario": 25.0,
                "_loadtime": datetime(2024, 3, 5, 19, 0, 0),
            },
            {
                "cod_factura": 1003,
                "cod_sucursal": 901,
                "cod_cliente": 2,
                "cod_producto": 11,
                "fecha_venta": datetime(2024, 3, 6, 9, 15, 0),
                "cantidad": 3,
                "precio_unitario": 20.0,
                "_loadtime": datetime(2024, 3, 6, 20, 0, 0),
            },
        ]
    )
    sales_df.to_parquet(raw_dir / "sales.parquet", index=False)

    settings = Settings(
        storage=StorageSettings(
            raw_dir=raw_dir,
            intermediate_dir=intermediate_dir,
            curated_dir=curated_dir,
        )
    )

    result = run_commercial_pipeline(settings=settings)

    # Intermediate artefacts exist
    assert (intermediate_dir / "customers_clean.parquet").exists()
    assert (intermediate_dir / "sales_clean.parquet").exists()

    enriched_sales = result.sales
    assert len(enriched_sales) == 3
    expected_columns = {
        "sale_id",
        "sale_total",
        "sale_month",
        "price_band",
        "customer_total_spent",
        "customer_is_active",
        "shop_id",
    }
    assert expected_columns.issubset(enriched_sales.columns)

    first_sale = enriched_sales.loc[enriched_sales["sale_id"] == 1001].iloc[0]
    assert first_sale["sale_total"] == 220.0
    assert first_sale["price_band"] == "premium"
    assert bool(first_sale["customer_is_active"]) is True
    assert first_sale["sale_month"] == "2024-03"

    second_sale = enriched_sales.loc[enriched_sales["sale_id"] == 1002].iloc[0]
    assert second_sale["customer_total_spent"] == 245.0

    inactive_customer_sale = enriched_sales.loc[enriched_sales["sale_id"] == 1003].iloc[0]
    assert bool(inactive_customer_sale["customer_is_active"]) is False

    shop_metrics = result.shop_metrics
    assert set(shop_metrics.columns) == {
        "shop_id",
        "shop_name",
        "shop_city",
        "total_sales",
        "avg_ticket",
        "transactions",
        "unique_customers",
    }

    quito_metrics = shop_metrics.loc[shop_metrics["shop_id"] == 900].iloc[0]
    assert quito_metrics["total_sales"] == 245.0
    assert quito_metrics["transactions"] == 2
    assert quito_metrics["unique_customers"] == 1

    # Only sales parquet is persisted
    sales_from_disk = pd.read_parquet(curated_dir / "commercial_sales.parquet")
    pd.testing.assert_frame_equal(sales_from_disk, enriched_sales)
    assert not (curated_dir / "commercial_shop_metrics.parquet").exists()
