-- AgroAI Initial PostgreSQL Schema (Supabase Compatible)
-- Run in Supabase SQL Editor or via migration runner.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'analyst',
    department VARCHAR(100),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

CREATE TABLE IF NOT EXISTS audit_logs (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    user_id VARCHAR(36),
    user_email VARCHAR(255),
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(64) NOT NULL,
    resource_id VARCHAR(64),
    details JSONB,
    ip_address VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at DESC);

CREATE TABLE IF NOT EXISTS product_records (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    sku_code VARCHAR(64) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    category VARCHAR(80) NOT NULL,
    active_ingredient VARCHAR(200) NOT NULL,
    registration_status VARCHAR(40) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS regulatory_documents (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    title VARCHAR(255) NOT NULL,
    doc_type VARCHAR(64) NOT NULL,
    jurisdiction VARCHAR(64) NOT NULL,
    storage_path VARCHAR(500),
    status VARCHAR(40) NOT NULL DEFAULT 'processed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS demand_forecasts (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    product_sku VARCHAR(64) NOT NULL,
    region VARCHAR(80) NOT NULL,
    season VARCHAR(40) NOT NULL,
    predicted_volume_mt NUMERIC(12, 2) NOT NULL,
    confidence_score NUMERIC(5, 2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS field_trials (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    trial_code VARCHAR(64) UNIQUE NOT NULL,
    crop VARCHAR(100) NOT NULL,
    region VARCHAR(100) NOT NULL,
    efficacy_pct NUMERIC(5, 2),
    status VARCHAR(40) NOT NULL DEFAULT 'analyzed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS incident_cases (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    case_number VARCHAR(64) UNIQUE NOT NULL,
    severity VARCHAR(32) NOT NULL DEFAULT 'medium',
    category VARCHAR(80) NOT NULL,
    summary TEXT NOT NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'open',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
