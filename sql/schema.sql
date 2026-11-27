-- Esquema Dimensional (Esquema Estrella) para Analítica MarTech

CREATE TABLE IF NOT EXISTS dim_campaigns (
    campaign_id VARCHAR(20) PRIMARY KEY,
    campaign_name VARCHAR(100) NOT NULL,
    channel VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_ad_performance (
    report_date DATE NOT NULL,
    campaign_id VARCHAR(20) NOT NULL,
    impressions INTEGER NOT NULL CHECK (impressions >= 0),
    clicks INTEGER NOT NULL CHECK (clicks >= 0),
    ad_spend_mxn NUMERIC(10, 2) NOT NULL CHECK (ad_spend_mxn >= 0),
    ctr_pct NUMERIC(5, 2) NOT NULL,
    cpc_mxn NUMERIC(10, 2) NOT NULL,
    PRIMARY KEY (report_date, campaign_id),
    CONSTRAINT fk_ad_campaign
        FOREIGN KEY (campaign_id)
        REFERENCES dim_campaigns (campaign_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS fact_orders (
    order_id VARCHAR(20) PRIMARY KEY,
    order_date DATE NOT NULL,
    customer_email VARCHAR(150) NOT NULL,
    campaign_id VARCHAR(20) NOT NULL,
    product_category VARCHAR(80) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    total_amount_mxn NUMERIC(10, 2) NOT NULL CHECK (total_amount_mxn > 0),
    order_status VARCHAR(30) NOT NULL,
    CONSTRAINT fk_order_campaign
        FOREIGN KEY (campaign_id)
        REFERENCES dim_campaigns (campaign_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_ad_perf_date ON fact_ad_performance (report_date);
CREATE INDEX IF NOT EXISTS idx_orders_date ON fact_orders (order_date);
CREATE INDEX IF NOT EXISTS idx_orders_campaign ON fact_orders (campaign_id);