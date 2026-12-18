-- AgroAI Module 2: Seasonal Demand & Inventory Forecasting Schema

CREATE TABLE IF NOT EXISTS historical_sales_records (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    product_sku VARCHAR(64) NOT NULL,
    product_name VARCHAR(200) NOT NULL,
    crop VARCHAR(100) NOT NULL,
    region VARCHAR(80) NOT NULL,
    season VARCHAR(40) NOT NULL,
    period_month VARCHAR(7) NOT NULL, -- YYYY-MM
    actual_volume_mt NUMERIC(12, 2) NOT NULL,
    current_inventory_mt NUMERIC(12, 2) NOT NULL DEFAULT 0,
    lead_time_days INTEGER NOT NULL DEFAULT 21,
    is_demo_data BOOLEAN NOT NULL DEFAULT TRUE,
    uploaded_by VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_hist_sales_sku ON historical_sales_records(product_sku);
CREATE INDEX IF NOT EXISTS idx_hist_sales_region ON historical_sales_records(region);
CREATE INDEX IF NOT EXISTS idx_hist_sales_period ON historical_sales_records(period_month);

ALTER TABLE demand_forecasts
    ADD COLUMN IF NOT EXISTS product_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS crop VARCHAR(100),
    ADD COLUMN IF NOT EXISTS forecast_month VARCHAR(7),
    ADD COLUMN IF NOT EXISTS lower_bound_mt NUMERIC(12, 2),
    ADD COLUMN IF NOT EXISTS upper_bound_mt NUMERIC(12, 2),
    ADD COLUMN IF NOT EXISTS recommended_stock_mt NUMERIC(12, 2),
    ADD COLUMN IF NOT EXISTS current_inventory_mt NUMERIC(12, 2) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS risk_status VARCHAR(32) DEFAULT 'optimal',
    ADD COLUMN IF NOT EXISTS method VARCHAR(64) DEFAULT 'seasonal_holt_winters',
    ADD COLUMN IF NOT EXISTS is_demo_data BOOLEAN NOT NULL DEFAULT TRUE;

CREATE INDEX IF NOT EXISTS idx_demand_forecasts_month ON demand_forecasts(forecast_month);
