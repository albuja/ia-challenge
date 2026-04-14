from __future__ import annotations

from datetime import datetime

from pandas import read_parquet
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
)

from ia_challenge.ingestion import (
    ingest_customers,
    ingest_products,
    ingest_sales,
    ingest_shops,
)
from ia_challenge.settings import Settings, StorageSettings


def _prepare_schema(engine) -> None:
    metadata = MetaData()

    customers = Table(
        "customers",
        metadata,
        Column("id_cliente", Integer, primary_key=True, nullable=False),
        Column("identificacion", String(45), nullable=True),
        Column("nombre", Text, nullable=True),
        Column("email", Text, nullable=True),
        Column("telefono", Text, nullable=True),
        Column("direccion", Text, nullable=True),
        Column("estado", Text, nullable=True),
        Column("_loadtime", DateTime, nullable=True),
    )

    products = Table(
        "products",
        metadata,
        Column("id_producto", Integer, primary_key=True, nullable=False),
        Column("nombre_producto", Text, nullable=True),
        Column("descripcion", Text, nullable=True),
        Column("precio_unitario", Float, nullable=True),
        Column("stock", Integer, nullable=True),
        Column("marca", Text, nullable=True),
        Column("_loadtime", DateTime, nullable=True),
    )

    shops = Table(
        "shops",
        metadata,
        Column("id_sucursal", Integer, primary_key=True, nullable=False),
        Column("nombre_sucursal", Text, nullable=True),
        Column("ciudad", Text, nullable=True),
        Column("latitud", Float, nullable=True),
        Column("longitud", Float, nullable=True),
        Column("_loadtime", DateTime, nullable=True),
    )

    sales = Table(
        "sales",
        metadata,
        Column("cod_factura", Integer, primary_key=True, nullable=False),
        Column("cod_sucursal", Integer, nullable=True),
        Column("cod_cliente", Integer, nullable=True),
        Column("cod_producto", Integer, nullable=True),
        Column("fecha_venta", Date, nullable=True),
        Column("cantidad", Integer, nullable=True),
        Column("precio_unitario", Numeric, nullable=True),
        Column("_loadtime", DateTime, nullable=True),
    )

    metadata.create_all(engine)

    with engine.begin() as conn:
        conn.execute(
            customers.insert(),
            [
                {
                    "id_cliente": 1,
                    "identificacion": "C-001",
                    "nombre": "Alice",
                    "email": "alice@example.com",
                    "telefono": "+1-555-1000",
                    "direccion": "123 Main St",
                    "estado": "activo",
                    "_loadtime": datetime(2024, 1, 1, 8, 30),
                },
                {
                    "id_cliente": 2,
                    "identificacion": "C-002",
                    "nombre": "Bob",
                    "email": None,
                    "telefono": None,
                    "direccion": None,
                    "estado": "inactivo",
                    "_loadtime": datetime(2024, 2, 5, 9, 45),
                },
            ],
        )
        conn.execute(
            products.insert(),
            [
                {
                    "id_producto": 101,
                    "nombre_producto": "Widget",
                    "descripcion": "Gadget básico",
                    "precio_unitario": 19.99,
                    "stock": 100,
                    "marca": "Acme",
                    "_loadtime": datetime(2024, 1, 15, 9, 0),
                },
                {
                    "id_producto": 102,
                    "nombre_producto": "Gizmo",
                    "descripcion": "Gadget avanzado",
                    "precio_unitario": 29.99,
                    "stock": 50,
                    "marca": "Acme",
                    "_loadtime": datetime(2024, 1, 16, 10, 30),
                },
            ],
        )
        conn.execute(
            shops.insert(),
            [
                {
                    "id_sucursal": 10,
                    "nombre_sucursal": "Downtown",
                    "ciudad": "NYC",
                    "latitud": 40.7128,
                    "longitud": -74.006,
                    "_loadtime": datetime(2024, 1, 20, 12, 0),
                }
            ],
        )
        conn.execute(
            sales.insert(),
            [
                {
                    "cod_factura": 1001,
                    "cod_cliente": 1,
                    "cod_producto": 101,
                    "cod_sucursal": 10,
                    "fecha_venta": datetime(2024, 3, 3, 12, 15).date(),
                    "cantidad": 2,
                    "precio_unitario": 39.98,
                    "_loadtime": datetime(2024, 3, 3, 12, 20),
                },
                {
                    "cod_factura": 1002,
                    "cod_cliente": 2,
                    "cod_producto": 102,
                    "cod_sucursal": 10,
                    "fecha_venta": datetime(2024, 3, 4, 16, 0).date(),
                    "cantidad": 1,
                    "precio_unitario": 29.99,
                    "_loadtime": datetime(2024, 3, 4, 16, 5),
                },
            ],
        )


def test_entity_ingestors_write_parquet_files(sqlite_engine, tmp_path) -> None:
    _prepare_schema(sqlite_engine)

    storage = StorageSettings(
        raw_dir=tmp_path / "raw",
        intermediate_dir=tmp_path / "intermediate",
        curated_dir=tmp_path / "curated",
    )
    settings = Settings(storage=storage)

    df_customers = ingest_customers(settings=settings, engine=sqlite_engine)
    df_products = ingest_products(settings=settings, engine=sqlite_engine)
    df_sales = ingest_sales(settings=settings, engine=sqlite_engine)
    df_shops = ingest_shops(settings=settings, engine=sqlite_engine)

    customers_path = settings.storage.raw_dir / "customers.parquet"
    products_path = settings.storage.raw_dir / "products.parquet"
    sales_path = settings.storage.raw_dir / "sales.parquet"
    shops_path = settings.storage.raw_dir / "shops.parquet"

    assert customers_path.exists()
    assert products_path.exists()
    assert sales_path.exists()
    assert shops_path.exists()

    assert len(df_customers) == 2
    assert len(df_products) == 2
    assert len(df_sales) == 2
    assert len(df_shops) == 1

    persisted_sales = read_parquet(sales_path)
    assert set(persisted_sales["cod_factura"]) == {1001, 1002}
