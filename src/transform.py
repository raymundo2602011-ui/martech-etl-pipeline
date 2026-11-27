import logging
from pathlib import Path

import numpy as np
import pandas as pd

# Configuración de logs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# Rutas de entrada (raw) y salida (processed)
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"


def _standardize_text(series: pd.Series) -> pd.Series:
    """Elimina espacios extra, reemplaza guiones bajos y aplica Formato Título."""
    return (
        series.astype(str)
        .str.strip()
        .str.replace("_", " ", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.title()
    )


def clean_ad_campaigns(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Limpia, estandariza y enriquece las métricas diarias de anuncios."""
    logging.info(f"Iniciando limpieza de campañas ({len(df_raw)} filas crudas)...")
    df = df_raw.copy()

    # 1. Estandarizar textos y códigos
    df["campaign_id"] = df["campaign_id"].astype(str).str.strip().str.upper()
    df["campaign_name"] = _standardize_text(df["campaign_name"])
    df["channel"] = _standardize_text(df["channel"])

    # 2. Unificar formatos de fecha mezclados (YYYY-MM-DD y DD/MM/YYYY)
    df["report_date"] = pd.to_datetime(
        df["report_date"], format="mixed", dayfirst=True
    ).dt.date

    # 3. Eliminar duplicados reales (después de normalizar fecha e ID)
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["report_date", "campaign_id"], keep="first")
    logging.info(f"Duplicados eliminados en campañas: {before_dedup - len(df)}")

    # 4. Corregir gastos negativos (error de signo en origen)
    df["ad_spend_mxn"] = df["ad_spend_mxn"].abs().round(2)

    # 5. Imputar clics nulos usando la tasa CTR mediana de cada campaña
    valid_ctr = df["clicks"] / df["impressions"]
    df["temp_ctr"] = valid_ctr
    median_ctr_by_campaign = df.groupby("campaign_id")["temp_ctr"].transform("median")

    missing_clicks = df["clicks"].isna()
    df.loc[missing_clicks, "clicks"] = (
        df.loc[missing_clicks, "impressions"] * median_ctr_by_campaign[missing_clicks]
    ).round()

    df["clicks"] = df["clicks"].astype(int)
    df["impressions"] = df["impressions"].astype(int)
    df = df.drop(columns=["temp_ctr"])

    # 6. Calcular métricas derivadas de rendimiento (Feature Engineering)
    df["ctr_pct"] = np.where(
        df["impressions"] > 0, (df["clicks"] / df["impressions"]) * 100, 0
    ).round(2)

    df["cpc_mxn"] = np.where(
        df["clicks"] > 0, df["ad_spend_mxn"] / df["clicks"], 0
    ).round(2)

    return df.sort_values(["report_date", "campaign_id"]).reset_index(drop=True)


def clean_ecommerce_orders(df_raw: pd.DataFrame) -> pd.DataFrame:
    """Limpia órdenes del e-commerce y asegura integridad referencial."""
    logging.info(f"Iniciando limpieza de órdenes ({len(df_raw)} filas crudas)...")
    df = df_raw.copy()

    # 1. Normalizar IDs y eliminar órdenes duplicadas
    df["order_id"] = df["order_id"].astype(str).str.strip().str.upper()
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["order_id"], keep="first")
    logging.info(f"Duplicados eliminados en órdenes: {before_dedup - len(df)}")

    # 2. Unificar fechas y textos
    df["order_date"] = pd.to_datetime(
        df["order_date"], format="mixed", dayfirst=True
    ).dt.date
    df["product_category"] = _standardize_text(df["product_category"])
    df["order_status"] = df["order_status"].astype(str).str.strip().str.lower()

    # 3. Descartar registros sin monto monetario válido (regla financiera estricta)
    before_nulls = len(df)
    df = df.dropna(subset=["total_amount_mxn"])
    df = df[df["total_amount_mxn"] > 0]
    logging.info(f"Órdenes descartadas por monto nulo/inválido: {before_nulls - len(df)}")

    # 4. Tratar valores faltantes no críticos
    df["customer_email"] = (
        df["customer_email"].fillna("guest_checkout@tienda.local").str.strip().str.lower()
    )
    df["campaign_id"] = (
        df["campaign_id"].fillna("ORGANIC").astype(str).str.strip().str.upper()
    )

    df["quantity"] = df["quantity"].astype(int)
    df["total_amount_mxn"] = df["total_amount_mxn"].round(2)

    return df.sort_values(["order_date", "order_id"]).reset_index(drop=True)


def build_dimension_campaigns(df_ads: pd.DataFrame) -> pd.DataFrame:
    """Extrae el catálogo maestro de campañas e incluye el canal orgánico."""
    dim_campaigns = (
        df_ads[["campaign_id", "campaign_name", "channel"]]
        .drop_duplicates(subset=["campaign_id"])
        .copy()
    )

    # Agregar registro para ventas orgánicas (evita errores de Foreign Key en SQL)
    organic_row = pd.DataFrame(
        [
            {
                "campaign_id": "ORGANIC",
                "campaign_name": "Trafico Organico Directo",
                "channel": "Organic",
            }
        ]
    )

    dim_campaigns = pd.concat([dim_campaigns, organic_row], ignore_index=True)
    return dim_campaigns.sort_values("campaign_id").reset_index(drop=True)


def run_transformation() -> None:
    """Ejecuta el flujo completo de transformación y guarda los CSV procesados."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    raw_ads = pd.read_csv(RAW_DIR / "raw_ad_campaigns.csv")
    raw_orders = pd.read_csv(RAW_DIR / "raw_ecommerce_orders.csv")

    clean_ads = clean_ad_campaigns(raw_ads)
    clean_orders = clean_ecommerce_orders(raw_orders)
    dim_campaigns = build_dimension_campaigns(clean_ads)

    # Separar tabla de hechos de anuncios (sin repetir nombre/canal en cada fila)
    fact_ad_performance = clean_ads[
        [
            "report_date",
            "campaign_id",
            "impressions",
            "clicks",
            "ad_spend_mxn",
            "ctr_pct",
            "cpc_mxn",
        ]
    ]

    dim_campaigns.to_csv(PROCESSED_DIR / "dim_campaigns.csv", index=False, encoding="utf-8")
    fact_ad_performance.to_csv(
        PROCESSED_DIR / "fact_ad_performance.csv", index=False, encoding="utf-8"
    )
    clean_orders.to_csv(PROCESSED_DIR / "fact_orders.csv", index=False, encoding="utf-8")

    logging.info(f"Tabla dim_campaigns guardada: {len(dim_campaigns)} filas")
    logging.info(f"Tabla fact_ad_performance guardada: {len(fact_ad_performance)} filas")
    logging.info(f"Tabla fact_orders guardada: {len(clean_orders)} filas")
    logging.info("Transformación finalizada con éxito.")


if __name__ == "__main__":
    run_transformation()