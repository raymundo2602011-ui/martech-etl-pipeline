import logging
import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

# 1. Configuración de logs profesionales (estándar en ingeniería de datos)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# 2. Semillas fijas para garantizar reproducibilidad
SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker("es_MX")
Faker.seed(SEED)

# 3. Rutas dinámicas independientes del sistema operativo
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"

# 4. Catálogo maestro de campañas (puente entre Marketing y Ventas)
CAMPAIGNS_CATALOG = [
    {
        "campaign_id": "CMP-101",
        "campaign_name": "Lanzamiento_Coleccion_Verano",
        "channel": "Meta Ads",
        "daily_budget": 950.0,
        "conversion_weight": 0.28,  # Alta conversión (campaña ganadora)
    },
    {
        "campaign_id": "CMP-102",
        "campaign_name": "Search_Intencion_Compra",
        "channel": "Google Ads",
        "daily_budget": 1100.0,
        "conversion_weight": 0.32,  # Muy alta conversión (tráfico de búsqueda)
    },
    {
        "campaign_id": "CMP-103",
        "campaign_name": "Retargeting_Carrito_Abandonado",
        "channel": "Meta Ads",
        "daily_budget": 500.0,
        "conversion_weight": 0.22,  # Excelente retorno con bajo presupuesto
    },
    {
        "campaign_id": "CMP-104",
        "campaign_name": "Awareness_Video_Viral",
        "channel": "TikTok Ads",
        "daily_budget": 850.0,
        "conversion_weight": 0.05,  # Muchos clics pero baja venta (fuga de presupuesto)
    },
    {
        "campaign_id": "CMP-105",
        "campaign_name": "Shopping_Catalogo_Productos",
        "channel": "Google Ads",
        "daily_budget": 750.0,
        "conversion_weight": 0.13,  # Rendimiento intermedio
    },
]


def _dirty_text(text: str) -> str:
    """Introduce inconsistencias típicas de captura manual o exportaciones."""
    noise_options = [
        text,
        text.upper(),
        text.lower(),
        f"  {text} ",
        text.replace("_", " "),
    ]
    return random.choice(noise_options)


def _dirty_date(date_obj: datetime) -> str:
    """Mezcla formatos de fecha ISO y regionales."""
    if random.random() < 0.15:
        return date_obj.strftime("%d/%m/%Y")  # Formato inconsistente intencional
    return date_obj.strftime("%Y-%m-%d")


def extract_ad_campaigns(num_days: int = 90) -> pd.DataFrame:
    """Simula la extracción diaria de métricas desde plataformas de anuncios."""
    logging.info("Extrayendo métricas crudas de plataformas publicitarias...")
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=num_days)

    records = []
    for day_offset in range(num_days):
        current_date = start_date + timedelta(days=day_offset)

        for camp in CAMPAIGNS_CATALOG:
            # Variación diaria realista del gasto (+/- 20%)
            spend = round(camp["daily_budget"] * np.random.uniform(0.80, 1.20), 2)

            # TikTok suele tener más impresiones baratas; Google menos pero más caras
            if camp["channel"] == "TikTok Ads":
                impressions = int(spend * np.random.uniform(45, 70))
                ctr = np.random.uniform(0.015, 0.035)
            elif camp["channel"] == "Google Ads":
                impressions = int(spend * np.random.uniform(12, 22))
                ctr = np.random.uniform(0.030, 0.065)
            else:  # Meta Ads
                impressions = int(spend * np.random.uniform(25, 40))
                ctr = np.random.uniform(0.012, 0.028)

            clicks = int(impressions * ctr)

            # Inyección de anomalías reales (nulos y errores de sensor/API)
            if random.random() < 0.04:
                clicks = np.nan  # Dato faltante
            if random.random() < 0.02:
                spend = -spend  # Error de registro negativo

            records.append(
                {
                    "report_date": _dirty_date(current_date),
                    "campaign_id": camp["campaign_id"],
                    "campaign_name": _dirty_text(camp["campaign_name"]),
                    "channel": _dirty_text(camp["channel"]),
                    "impressions": impressions,
                    "clicks": clicks,
                    "ad_spend_mxn": spend,
                }
            )

    df_ads = pd.DataFrame(records)

    # Añadir 12 filas duplicadas intencionales para probar deduplicación en Fase 3
    duplicates = df_ads.sample(n=12, random_state=SEED)
    df_ads = pd.concat([df_ads, duplicates], ignore_index=True)

    return df_ads


def extract_ecommerce_orders(num_orders: int = 1600, num_days: int = 90) -> pd.DataFrame:
    """Simula la extracción de ventas desde la base de datos del e-commerce."""
    logging.info("Extrayendo registros crudos de órdenes del e-commerce...")
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=num_days)

    campaign_ids = [c["campaign_id"] for c in CAMPAIGNS_CATALOG]
    weights = [c["conversion_weight"] for c in CAMPAIGNS_CATALOG]

    categories = ["Electrónica", "Accesorios", "Hogar Inteligente", "Audio"]
    statuses = ["completed", "completed", "completed", "cancelled", "refunded"]

    orders = []
    for i in range(1, num_orders + 1):
        random_day = start_date + timedelta(days=random.randint(0, num_days - 1))

        # 82% de ventas vienen de anuncios; 18% son tráfico orgánico (sin campaign_id)
        if random.random() < 0.82:
            attributed_campaign = random.choices(campaign_ids, weights=weights, k=1)[0]
        else:
            attributed_campaign = None

        quantity = random.choices([1, 2, 3], weights=[0.70, 0.22, 0.08], k=1)[0]
        unit_price = round(np.random.uniform(450.0, 2400.0), 2)
        total_amount = round(quantity * unit_price, 2)

        # Inyección de precios nulos esporádicos
        if random.random() < 0.02:
            total_amount = np.nan

        orders.append(
            {
                "order_id": f"ORD-{10000 + i}",
                "order_date": _dirty_date(random_day),
                "customer_email": fake.email() if random.random() > 0.03 else None,
                "campaign_id": attributed_campaign,
                "product_category": _dirty_text(random.choice(categories)),
                "quantity": quantity,
                "total_amount_mxn": total_amount,
                "order_status": random.choice(statuses),
            }
        )

    df_orders = pd.DataFrame(orders)

    # Añadir 15 órdenes duplicadas intencionales
    duplicates = df_orders.sample(n=15, random_state=SEED)
    df_orders = pd.concat([df_orders, duplicates], ignore_index=True)

    return df_orders


def run_extraction() -> None:
    """Orquesta la extracción completa y guarda los archivos crudos en data/raw."""
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    df_ads = extract_ad_campaigns(num_days=90)
    df_orders = extract_ecommerce_orders(num_orders=1600, num_days=90)

    ads_path = RAW_DATA_DIR / "raw_ad_campaigns.csv"
    orders_path = RAW_DATA_DIR / "raw_ecommerce_orders.csv"

    df_ads.to_csv(ads_path, index=False, encoding="utf-8")
    df_orders.to_csv(orders_path, index=False, encoding="utf-8")

    logging.info(f"Archivo guardado: {ads_path} ({len(df_ads)} filas)")
    logging.info(f"Archivo guardado: {orders_path} ({len(df_orders)} filas)")
    logging.info("Extracción finalizada con éxito.")


if __name__ == "__main__":
    run_extraction()