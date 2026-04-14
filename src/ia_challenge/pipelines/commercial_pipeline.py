"""Commercial data pipeline assembling enriched sales outputs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd

from ..logging import get_logger
from ..settings import Settings, get_settings


logger = get_logger(__name__)


@dataclass(frozen=True)
class CommercialPipelineResult:
    """Container for the main pipeline artefacts."""

    sales: pd.DataFrame
    shop_metrics: pd.DataFrame


def _load_parquet(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing required input: {path}")
    return pd.read_parquet(path)


def _write_parquet(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path, index=False)


def _clean_customers(frame: pd.DataFrame) -> pd.DataFrame:
    mapped = frame.rename(
        columns={
            "id_cliente": "customer_id",
            "identificacion": "customer_document",
            "nombre": "customer_name",
            "email": "customer_email",
            "telefono": "customer_phone",
            "direccion": "customer_address",
            "estado": "customer_status",
            "_loadtime": "customer_ingest_time",
        }
    )

    if "customer_id" not in mapped.columns:
        raise ValueError("customers dataset is missing 'id_cliente'")

    mapped = mapped.drop_duplicates(subset="customer_id", keep="last")

    text_columns = [
        "customer_document",
        "customer_name",
        "customer_email",
        "customer_phone",
        "customer_address",
        "customer_status",
    ]
    for column in text_columns:
        if column in mapped.columns:
            mapped[column] = mapped[column].astype("string").str.strip()

    mapped["customer_status"] = mapped["customer_status"].str.lower()
    mapped["customer_phone"] = mapped["customer_phone"].str.replace(r"[^0-9+]", "", regex=True)
    mapped["customer_ingest_time"] = pd.to_datetime(mapped["customer_ingest_time"], errors="coerce")
    mapped["customer_is_active"] = mapped["customer_status"] == "activo"

    ordered_cols = [
        "customer_id",
        "customer_document",
        "customer_name",
        "customer_email",
        "customer_phone",
        "customer_address",
        "customer_status",
        "customer_is_active",
        "customer_ingest_time",
    ]

    remaining = [col for col in mapped.columns if col not in ordered_cols]
    mapped = mapped[ordered_cols + remaining]

    return mapped.reset_index(drop=True)


def _clean_products(frame: pd.DataFrame) -> pd.DataFrame:
    mapped = frame.rename(
        columns={
            "id_producto": "product_id",
            "nombre_producto": "product_name",
            "descripcion": "product_description",
            "precio_unitario": "unit_price",
            "stock": "stock_units",
            "marca": "brand",
            "_loadtime": "product_ingest_time",
        }
    )

    if "product_id" not in mapped.columns:
        raise ValueError("products dataset is missing 'id_producto'")

    mapped = mapped.drop_duplicates(subset="product_id", keep="last")

    mapped["unit_price"] = pd.to_numeric(mapped["unit_price"], errors="coerce").fillna(0.0)
    mapped["stock_units"] = (
        pd.to_numeric(mapped["stock_units"], errors="coerce").fillna(0).astype(int)
    )
    mapped["product_ingest_time"] = pd.to_datetime(mapped["product_ingest_time"], errors="coerce")

    def price_band(value: float) -> str:
        if pd.isna(value):
            return "unknown"
        if value >= 100:
            return "premium"
        if value >= 40:
            return "mid"
        return "budget"

    mapped["price_band"] = mapped["unit_price"].apply(price_band)
    mapped["inventory_value"] = mapped["unit_price"] * mapped["stock_units"]

    return mapped.reset_index(drop=True)


def _clean_shops(frame: pd.DataFrame) -> pd.DataFrame:
    mapped = frame.rename(
        columns={
            "id_sucursal": "shop_id",
            "nombre_sucursal": "shop_name",
            "ciudad": "shop_city",
            "latitud": "shop_latitude",
            "longitud": "shop_longitude",
            "_loadtime": "shop_ingest_time",
        }
    )

    if "shop_id" not in mapped.columns:
        raise ValueError("shops dataset is missing 'id_sucursal'")

    mapped = mapped.drop_duplicates(subset="shop_id", keep="last")

    mapped["shop_latitude"] = pd.to_numeric(mapped["shop_latitude"], errors="coerce")
    mapped["shop_longitude"] = pd.to_numeric(mapped["shop_longitude"], errors="coerce")
    mapped["shop_ingest_time"] = pd.to_datetime(mapped["shop_ingest_time"], errors="coerce")

    for column in ["shop_name", "shop_city"]:
        if column in mapped.columns:
            mapped[column] = mapped[column].astype("string").str.strip()

    return mapped.reset_index(drop=True)


def _clean_sales(frame: pd.DataFrame) -> pd.DataFrame:
    mapped = frame.rename(
        columns={
            "cod_factura": "sale_id",
            "cod_sucursal": "shop_id",
            "cod_cliente": "customer_id",
            "cod_producto": "product_id",
            "fecha_venta": "sale_datetime",
            "cantidad": "quantity",
            "precio_unitario": "transaction_price",
            "_loadtime": "sale_ingest_time",
        }
    )

    required_columns = {"sale_id", "shop_id", "customer_id", "product_id"}
    missing = required_columns - set(mapped.columns)
    if missing:
        raise ValueError(f"sales dataset is missing required columns: {sorted(missing)}")

    mapped = mapped.drop_duplicates(subset="sale_id", keep="last")

    mapped["sale_datetime"] = pd.to_datetime(mapped["sale_datetime"], errors="coerce")
    mapped["sale_ingest_time"] = pd.to_datetime(mapped["sale_ingest_time"], errors="coerce")
    mapped["quantity"] = pd.to_numeric(mapped["quantity"], errors="coerce").fillna(0).astype(int)
    mapped["transaction_price"] = pd.to_numeric(
        mapped["transaction_price"], errors="coerce"
    ).fillna(0.0)

    mapped = mapped.dropna(subset=["sale_id", "shop_id", "customer_id", "product_id"])

    mapped["sale_total"] = (mapped["quantity"] * mapped["transaction_price"]).round(2)

    return mapped.reset_index(drop=True)


def _enrich_sales(
    sales: pd.DataFrame,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    shops: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    enriched = sales.merge(products, on="product_id", how="left")
    enriched = enriched.merge(customers, on="customer_id", how="left")
    enriched = enriched.merge(shops, on="shop_id", how="left")

    enriched["sale_month"] = enriched["sale_datetime"].dt.to_period("M").astype("string")
    enriched["customer_total_spent"] = (
        enriched.groupby("customer_id")["sale_total"].transform("sum").round(2)
    )
    enriched["days_since_customer_ingest"] = (
        enriched["sale_datetime"] - enriched["customer_ingest_time"]
    ).dt.days

    columns_order = [
        "sale_id",
        "sale_datetime",
        "sale_month",
        "shop_id",
        "shop_name",
        "shop_city",
        "product_id",
        "product_name",
        "price_band",
        "unit_price",
        "transaction_price",
        "quantity",
        "sale_total",
        "customer_id",
        "customer_name",
        "customer_is_active",
        "customer_total_spent",
        "days_since_customer_ingest",
    ]

    remaining = [col for col in enriched.columns if col not in columns_order]
    enriched = enriched[columns_order + remaining]

    shop_metrics = (
        enriched.groupby(["shop_id", "shop_name", "shop_city"], dropna=False)
        .agg(
            total_sales=("sale_total", "sum"),
            avg_ticket=("sale_total", "mean"),
            transactions=("sale_id", "nunique"),
            unique_customers=("customer_id", "nunique"),
        )
        .reset_index()
    )
    shop_metrics["total_sales"] = shop_metrics["total_sales"].round(2)
    shop_metrics["avg_ticket"] = shop_metrics["avg_ticket"].round(2)

    enriched = enriched.sort_values(["sale_datetime", "sale_id"]).reset_index(drop=True)

    return enriched, shop_metrics


def _save_intermediate_assets(frames: Iterable[tuple[pd.DataFrame, Path]]) -> None:
    for frame, path in frames:
        _write_parquet(frame, path)


def run_commercial_pipeline(
    settings: Settings | None = None,
    *,
    save_intermediate: bool = True,
) -> CommercialPipelineResult:
    """Execute the commercial pipeline end-to-end."""

    settings = settings or get_settings()
    storage = settings.storage

    logger.info("Loading raw datasets from %s", storage.raw_dir)
    customers_raw = _load_parquet(storage.raw_dir / "customers.parquet")
    products_raw = _load_parquet(storage.raw_dir / "products.parquet")
    sales_raw = _load_parquet(storage.raw_dir / "sales.parquet")
    shops_raw = _load_parquet(storage.raw_dir / "shops.parquet")

    logger.info("Cleaning source tables")
    customers_clean = _clean_customers(customers_raw)
    products_clean = _clean_products(products_raw)
    sales_clean = _clean_sales(sales_raw)
    shops_clean = _clean_shops(shops_raw)

    if save_intermediate:
        logger.info("Persisting intermediate artefacts to %s", storage.intermediate_dir)
        _save_intermediate_assets(
            [
                (customers_clean, storage.intermediate_dir / "customers_clean.parquet"),
                (products_clean, storage.intermediate_dir / "products_clean.parquet"),
                (sales_clean, storage.intermediate_dir / "sales_clean.parquet"),
                (shops_clean, storage.intermediate_dir / "shops_clean.parquet"),
            ]
        )

    logger.info("Building enriched commercial views")
    enriched_sales, shop_metrics = _enrich_sales(
        sales_clean, customers_clean, products_clean, shops_clean
    )

    logger.info("Writing curated datasets to %s", storage.curated_dir)
    _write_parquet(enriched_sales, storage.curated_dir / "commercial_sales.parquet")

    logger.info(
        "Commercial pipeline completed: %d sales rows",
        len(enriched_sales),
    )

    return CommercialPipelineResult(enriched_sales, shop_metrics)


__all__ = ["run_commercial_pipeline", "CommercialPipelineResult"]
