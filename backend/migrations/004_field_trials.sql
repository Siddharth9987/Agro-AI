-- AgroAI Module 3: Field-Trial Evidence Preparation Schema

ALTER TABLE field_trials
    ADD COLUMN IF NOT EXISTS title VARCHAR(255),
    ADD COLUMN IF NOT EXISTS location VARCHAR(150),
    ADD COLUMN IF NOT EXISTS product_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS active_ingredient VARCHAR(200),
    ADD COLUMN IF NOT EXISTS methodology TEXT,
    ADD COLUMN IF NOT EXISTS start_date VARCHAR(10),
    ADD COLUMN IF NOT EXISTS end_date VARCHAR(10),
    ADD COLUMN IF NOT EXISTS responsible_researcher VARCHAR(150),
    ADD COLUMN IF NOT EXISTS report_status VARCHAR(32) NOT NULL DEFAULT 'draft',
    ADD COLUMN IF NOT EXISTS tenant_id VARCHAR(64) NOT NULL DEFAULT 'enterprise_default',
    ADD COLUMN IF NOT EXISTS is_demo_data BOOLEAN NOT NULL DEFAULT TRUE,
    ADD COLUMN IF NOT EXISTS created_by VARCHAR(255),
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();

CREATE TABLE IF NOT EXISTS field_trial_plots (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    trial_id VARCHAR(36) NOT NULL REFERENCES field_trials(id) ON DELETE CASCADE,
    plot_code VARCHAR(64) NOT NULL,
    group_type VARCHAR(32) NOT NULL, -- control | treatment
    treatment_name VARCHAR(200) NOT NULL,
    dosage VARCHAR(120),
    replicate_number INTEGER NOT NULL DEFAULT 1,
    plot_area_sqm NUMERIC(10, 2),
    soil_type VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ft_plots_trial_id ON field_trial_plots(trial_id);

CREATE TABLE IF NOT EXISTS field_trial_observations (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    trial_id VARCHAR(36) NOT NULL REFERENCES field_trials(id) ON DELETE CASCADE,
    plot_id VARCHAR(36) REFERENCES field_trial_plots(id) ON DELETE SET NULL,
    observation_date VARCHAR(10) NOT NULL,
    crop_growth_stage VARCHAR(120),
    pest_incidence_pct NUMERIC(5, 2),
    disease_severity_pct NUMERIC(5, 2),
    yield_kg_ha NUMERIC(10, 2),
    weather_summary VARCHAR(255),
    researcher_notes TEXT,
    attachment_path VARCHAR(500),
    attachment_name VARCHAR(255),
    recorded_by VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ft_obs_trial_id ON field_trial_observations(trial_id);
CREATE INDEX IF NOT EXISTS idx_ft_obs_date ON field_trial_observations(observation_date);
