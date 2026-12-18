-- AgroAI Module 1: Regulatory & Product Document Intelligence Schema
-- Extends regulatory_documents and adds per-page text storage for citation-backed Q&A.

ALTER TABLE regulatory_documents
    ADD COLUMN IF NOT EXISTS file_name VARCHAR(255),
    ADD COLUMN IF NOT EXISTS file_size_bytes INTEGER,
    ADD COLUMN IF NOT EXISTS page_count INTEGER DEFAULT 0,
    ADD COLUMN IF NOT EXISTS product_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS active_ingredients JSONB DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS formulation VARCHAR(120),
    ADD COLUMN IF NOT EXISTS mrl VARCHAR(200),
    ADD COLUMN IF NOT EXISTS phi VARCHAR(120),
    ADD COLUMN IF NOT EXISTS hazard_statements JSONB DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS safety_precautions JSONB DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS regulatory_refs JSONB DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS extraction_mode VARCHAR(32) NOT NULL DEFAULT 'demo_mode',
    ADD COLUMN IF NOT EXISTS error_message TEXT,
    ADD COLUMN IF NOT EXISTS uploaded_by VARCHAR(255),
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();

CREATE INDEX IF NOT EXISTS idx_reg_docs_product_name ON regulatory_documents(product_name);
CREATE INDEX IF NOT EXISTS idx_reg_docs_jurisdiction ON regulatory_documents(jurisdiction);
CREATE INDEX IF NOT EXISTS idx_reg_docs_status ON regulatory_documents(status);

CREATE TABLE IF NOT EXISTS regulatory_document_pages (
    id VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    document_id VARCHAR(36) NOT NULL REFERENCES regulatory_documents(id) ON DELETE CASCADE,
    page_number INTEGER NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_reg_doc_pages_doc_id ON regulatory_document_pages(document_id);
