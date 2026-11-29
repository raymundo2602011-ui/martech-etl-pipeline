# MarTech ETL Pipeline & Marketing Performance BI

Pipeline de ingeniería de datos de extremo a extremo (*End-to-End*) diseñado para extraer, limpiar, modelar y visualizar el rendimiento multicanal de campañas de marketing digital y comercio electrónico. El sistema automatiza la ingesta hacia **PostgreSQL** bajo un **Esquema Estrella** y alimenta un tablero ejecutivo interactivo en **Power BI**.

![Dashboard Preview](dashboard/dashboard_preview.png)

---

## Problema de Negocio y Hallazgos Clave

Los equipos de crecimiento (*Growth Marketing*) suelen analizar la inversión publicitaria y las ventas en plataformas aisladas, dificultando la asignación eficiente del presupuesto. Tras consolidar 90 días de actividad multicanal (**$371.63 mil MXN** invertidos y **$1.91 millones MXN** en ingresos brutos, con un **ROAS Global de 5.13** y **CAC Promedio de $397.04 MXN**), el modelo reveló:

| Canal | Campaña | Órdenes Completadas | ROAS | CAC (MXN) | Diagnóstico Ejecutivo |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Meta Ads** | Retargeting Carrito Abandonado | 159 | **6.82x** | **$282.10** | Mayor retorno y menor costo de adquisición; candidato principal para escalar presupuesto. |
| **Meta Ads** | Lanzamiento Colección Verano | 235 | **5.71x** | **$361.75** | Alto volumen de conversión con excelente eficiencia de pauta. |
| **Google Ads** | Search Intención Compra | 243 | **4.94x** | **$411.03** | Líder en volumen total de órdenes generadas con retorno sólido. |
| **Google Ads** | Shopping Catálogo Productos | 100 | **2.99x** | **$659.40** | Rentabilidad positiva moderada; oportunidad de optimización en pujas de catálogo. |
| **TikTok Ads** | Awareness Video Viral | 42 | **1.19x** | **$1,842.24** | Retorno cercano al punto de equilibrio y CAC elevado; requiere ajuste de segmentación o creatividades. |
| **Organic** | Tráfico Orgánico Directo | 157 | N/A | $0.00 | Base orgánica constante que aporta ventas sin gasto directo en medios. |

---

## Arquitectura del Proyecto

```text
martech-etl-pipeline/
├── dashboard/
│   ├── dashboard_preview.png      # Captura ejecutiva del reporte
│   └── martech_performance.pbix   # Archivo fuente de Power BI Desktop
├── data/
│   ├── raw/                       # Fuentes crudas de pauta y órdenes
│   └── processed/                 # Datasets limpios y normalizados (.csv)
├── sql/
│   ├── schema.sql                 # DDL del Esquema Estrella (dim_campaigns, fact_ad_performance, fact_orders)
│   └── kpis_marketing.sql         # Vistas analíticas (vw_campaign_kpis, vw_daily_channel_trends)
├── src/
│   ├── extract.py                 # Extracción y validación inicial de fuentes
│   ├── transform.py               # Limpieza, estandarización y reglas de negocio con Pandas
│   └── load.py                    # Carga relacional transaccional en PostgreSQL con SQLAlchemy
├── main.py                        # Orquestador maestro del flujo ETL y refresco de vistas SQL
├── requirements.txt               # Dependencias del entorno virtual
└── README.md                      # Documentación técnica y de negocio