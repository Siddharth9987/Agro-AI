-- AgroAI Module 4: Customer Complaints & Incident Management Schema

ALTER TABLE incident_cases
    ADD COLUMN IF NOT EXISTS customer_name VARCHAR(150),
    ADD COLUMN IF NOT EXISTS customer_contact VARCHAR(150),
    ADD COLUMN IF NOT EXISTS product_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS batch_lot_number VARCHAR(100),
    ADD COLUMN IF NOT EXISTS crop VARCHAR(100),
    ADD COLUMN IF NOT EXISTS region VARCHAR(100),
    ADD COLUMN IF NOT EXISTS incident_date VARCHAR(10),
    ADD COLUMN IF NOT EXISTS description TEXT,
    ADD COLUMN IF NOT EXISTS ai_classification JSONB DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS safety_flags JSONB DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS urgent_review_required BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS escalated BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS ai_reasoning TEXT,
    ADD COLUMN IF NOT EXISTS assigned_to VARCHAR(150),
    ADD COLUMN IF NOT EXISTS root_cause TEXT,
    ADD COLUMN IF NOT EXISTS capa_actions TEXT,
    ADD COLUMN IF NOT EXISTS resolution_details TEXT,
    ADD COLUMN IF NOT EXISTS customer_communication TEXT,
    ADD COLUMN IF NOT EXISTS tenant_id VARCHAR(64) NOT NULL DEFAULT 'enterprise_default',
    ADD COLUMN IF NOT EXISTS is_demo_data BOOLEAN NOT NULL DEFAULT TRUE,
    ADD COLUMN IF NOT EXISTS created_by VARCHAR(255),
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();

CREATE INDEX IF NOT EXISTS idx_incident_severity ON incident_cases(severity);
CREATE INDEX IF NOT EXISTS idx_incident_status ON incident_cases(status);
CREATE INDEX IF NOT EXISTS idx_incident_category ON incident_cases(category);

CREATE TABLE IF NOT EXISTS incident_events (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    case_id VARCHAR(36) NOT NULL REFERENCES incident_cases(id) ON DELETE CASCADE,
    event_type VARCHAR(40) NOT NULL, -- intake | ai_classified | investigation_note | status_change | escalation | resolution
    note TEXT NOT NULL,
    actor_email VARCHAR(255),
    attachment_path VARCHAR(500),
    attachment_name VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_incident_events_case_id ON incident_events(case_id);
