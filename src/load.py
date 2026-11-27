import logging
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"


def get_db_engine():
    """Construye el motor de SQLAlchemy leyendo credenciales seguras desde .env."""
    load_dotenv(BASE_DIR / ".env")

    db_password = os.getenv("DB_PASSWORD")
    if not db_password:
        raise ValueError("No se encontró DB_PASSWORD en el archivo .env")

    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER", "postgres"),
        password=db_password,
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "martech_db"),
    )
    return create_engine(connection_url)


def run_load() -> None:
    """Crea las tablas en PostgreSQL y carga los CSV limpios de forma transaccional."""
    logging.info("Iniciando conexión con PostgreSQL...")
    engine = get_db_engine()

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    df_dim_campaigns = pd.read_csv(PROCESSED_DIR / "dim_campaigns.csv")
    df_fact_ads = pd.read_csv(PROCESSED_DIR / "fact_ad_performance.csv")
    df_fact_orders = pd.read_csv(PROCESSED_DIR / "fact_orders.csv")

    with engine.begin() as conn:
        logging.info("Ejecutando definición de esquema (sql/schema.sql)...")
        conn.execute(text(schema_sql))

        logging.info("Vaciando tablas previas para mantener idempotencia...")
        conn.execute(
            text("TRUNCATE TABLE fact_ad_performance, fact_orders, dim_campaigns CASCADE;")
        )

        df_dim_campaigns.to_sql(
            "dim_campaigns", con=conn, if_exists="append", index=False, method="multi"
        )
        df_fact_ads.to_sql(
            "fact_ad_performance",
            con=conn,
            if_exists="append",
            index=False,
            method="multi",
        )
        df_fact_orders.to_sql(
            "fact_orders", con=conn, if_exists="append", index=False, method="multi"
        )

        for table in ["dim_campaigns", "fact_ad_performance", "fact_orders"]:
            row_count = conn.execute(text(f"SELECT COUNT(*) FROM {table};")).scalar()
            logging.info(f"Tabla '{table}' verificada en PostgreSQL: {row_count} filas.")

    logging.info("Carga en PostgreSQL completada con éxito.")


if __name__ == "__main__":
    run_load()