import os
import subprocess
import sys
import time
from pathlib import Path
from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine, text

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def get_db_engine():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        user = os.getenv("DB_USER", "postgres")
        password = os.getenv("DB_PASSWORD", "")
        host = os.getenv("DB_HOST", "localhost")
        port = os.getenv("DB_PORT", "5432")
        name = os.getenv("DB_NAME", "martech_db")
        db_url = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}"
    return create_engine(db_url)


def run_step(script_rel_path: str, step_name: str):
    script_path = BASE_DIR / script_rel_path
    print(f"\n[ETL] Ejecutando {step_name} ({script_rel_path})...")
    subprocess.run([sys.executable, str(script_path)], check=True)


def refresh_sql_views(engine):
    sql_path = BASE_DIR / "sql" / "kpis_marketing.sql"
    if sql_path.exists():
        print("\n[SQL] Actualizando vistas analíticas en PostgreSQL...")
        query_sql = sql_path.read_text(encoding="utf-8")
        with engine.begin() as conn:
            conn.execute(text(query_sql))


def print_kpi_summary(engine):
    print("\n[BI] Resumen de rentabilidad actualizado (vw_campaign_kpis):")
    query = """
        SELECT channel, campaign_name, completed_orders, roas, cac_mxn
        FROM vw_campaign_kpis
        ORDER BY roas DESC;
    """
    df_kpis = pd.read_sql(query, engine)
    print(df_kpis.to_string(index=False))


def main():
    start_time = time.time()
    print("=== INICIANDO PIPELINE MARTECH ETL ===")

    run_step("src/extract.py", "Extracción de datos crudos")
    run_step("src/transform.py", "Limpieza y validación")
    run_step("src/load.py", "Carga relacional en PostgreSQL")

    engine = get_db_engine()
    refresh_sql_views(engine)
    print_kpi_summary(engine)

    elapsed = time.time() - start_time
    print(f"\n=== PIPELINE COMPLETADO EN {elapsed:.2f}s ===")


if __name__ == "__main__":
    main()