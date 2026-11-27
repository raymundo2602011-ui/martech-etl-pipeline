-- Capa Analítica de Negocio: Vistas de KPIs para Power BI

-- 1. Vista ejecutiva por campaña (ROAS, CAC, CTR y Ticket Promedio)
CREATE OR REPLACE VIEW vw_campaign_kpis AS
WITH ad_metrics AS (
    SELECT
        campaign_id,
        SUM(impressions) AS total_impressions,
        SUM(clicks) AS total_clicks,
        SUM(ad_spend_mxn) AS total_spend_mxn,
        ROUND(
            CASE WHEN SUM(impressions) > 0
                 THEN (SUM(clicks)::NUMERIC / SUM(impressions)) * 100
                 ELSE 0
            END, 2
        ) AS ctr_pct,
        ROUND(
            CASE WHEN SUM(clicks) > 0
                 THEN SUM(ad_spend_mxn) / SUM(clicks)
                 ELSE 0
            END, 2
        ) AS avg_cpc_mxn
    FROM fact_ad_performance
    GROUP BY campaign_id
),
sales_metrics AS (
    SELECT
        campaign_id,
        COUNT(order_id) AS completed_orders,
        SUM(quantity) AS units_sold,
        SUM(total_amount_mxn) AS gross_revenue_mxn,
        ROUND(AVG(total_amount_mxn), 2) AS avg_ticket_mxn
    FROM fact_orders
    WHERE order_status = 'completed'
    GROUP BY campaign_id
)
SELECT
    c.campaign_id,
    c.campaign_name,
    c.channel,
    COALESCE(a.total_impressions, 0) AS total_impressions,
    COALESCE(a.total_clicks, 0) AS total_clicks,
    COALESCE(a.total_spend_mxn, 0.00) AS total_spend_mxn,
    COALESCE(a.ctr_pct, 0.00) AS ctr_pct,
    COALESCE(a.avg_cpc_mxn, 0.00) AS avg_cpc_mxn,
    COALESCE(s.completed_orders, 0) AS completed_orders,
    COALESCE(s.units_sold, 0) AS units_sold,
    COALESCE(s.gross_revenue_mxn, 0.00) AS gross_revenue_mxn,
    COALESCE(s.avg_ticket_mxn, 0.00) AS avg_ticket_mxn,
    -- ROAS: Retorno sobre inversión publicitaria (Ingresos / Gasto)
    ROUND(
        CASE WHEN COALESCE(a.total_spend_mxn, 0) > 0
             THEN COALESCE(s.gross_revenue_mxn, 0) / a.total_spend_mxn
             ELSE 0
        END, 2
    ) AS roas,
    -- CAC: Costo de Adquisición por Orden completada (Gasto / Órdenes)
    ROUND(
        CASE WHEN COALESCE(s.completed_orders, 0) > 0
             THEN COALESCE(a.total_spend_mxn, 0) / s.completed_orders
             ELSE 0
        END, 2
    ) AS cac_mxn
FROM dim_campaigns c
LEFT JOIN ad_metrics a ON c.campaign_id = a.campaign_id
LEFT JOIN sales_metrics s ON c.campaign_id = s.campaign_id
ORDER BY gross_revenue_mxn DESC;

-- 2. Vista de serie temporal diaria por campaña y canal
CREATE OR REPLACE VIEW vw_daily_channel_trends AS
WITH daily_ads AS (
    SELECT
        report_date AS activity_date,
        campaign_id,
        SUM(impressions) AS impressions,
        SUM(clicks) AS clicks,
        SUM(ad_spend_mxn) AS ad_spend_mxn
    FROM fact_ad_performance
    GROUP BY report_date, campaign_id
),
daily_sales AS (
    SELECT
        order_date AS activity_date,
        campaign_id,
        COUNT(order_id) AS completed_orders,
        SUM(total_amount_mxn) AS revenue_mxn
    FROM fact_orders
    WHERE order_status = 'completed'
    GROUP BY order_date, campaign_id
)
SELECT
    COALESCE(a.activity_date, s.activity_date) AS activity_date,
    c.campaign_id,
    c.campaign_name,
    c.channel,
    COALESCE(a.impressions, 0) AS impressions,
    COALESCE(a.clicks, 0) AS clicks,
    COALESCE(a.ad_spend_mxn, 0.00) AS ad_spend_mxn,
    COALESCE(s.completed_orders, 0) AS completed_orders,
    COALESCE(s.revenue_mxn, 0.00) AS revenue_mxn
FROM daily_ads a
FULL OUTER JOIN daily_sales s
    ON a.activity_date = s.activity_date
    AND a.campaign_id = s.campaign_id
JOIN dim_campaigns c
    ON COALESCE(a.campaign_id, s.campaign_id) = c.campaign_id
ORDER BY activity_date, c.campaign_id;