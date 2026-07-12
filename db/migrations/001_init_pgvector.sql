CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS recall_records (
    record_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    title TEXT NOT NULL,
    organization TEXT,
    product_names JSONB NOT NULL DEFAULT '[]'::jsonb,
    categories JSONB NOT NULL DEFAULT '[]'::jsonb,
    hazards JSONB NOT NULL DEFAULT '[]'::jsonb,
    recall_class TEXT,
    event_date DATE,
    url TEXT,
    description TEXT,
    remedy TEXT,
    distribution TEXT,
    images JSONB NOT NULL DEFAULT '[]'::jsonb,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source, source_id)
);

CREATE INDEX IF NOT EXISTS idx_recall_records_source_date
ON recall_records(source, event_date DESC);

CREATE INDEX IF NOT EXISTS idx_recall_records_hazards
ON recall_records USING gin(hazards);

CREATE TABLE IF NOT EXISTS source_payloads (
    payload_id BIGSERIAL PRIMARY KEY,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    normalized_record_id TEXT REFERENCES recall_records(record_id) ON DELETE SET NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    payload_hash TEXT NOT NULL,
    UNIQUE(source, source_id, payload_hash)
);

CREATE INDEX IF NOT EXISTS idx_source_payloads_source_id
ON source_payloads(source, source_id);

CREATE TABLE IF NOT EXISTS evidence_chunks (
    chunk_id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL REFERENCES recall_records(record_id) ON DELETE CASCADE,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    title TEXT NOT NULL,
    text TEXT NOT NULL,
    url TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    text_search TSVECTOR GENERATED ALWAYS AS (to_tsvector('english', coalesce(title, '') || ' ' || coalesce(text, ''))) STORED,
    embedding VECTOR(1536),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_evidence_chunks_record_id
ON evidence_chunks(record_id);

CREATE INDEX IF NOT EXISTS idx_evidence_chunks_source
ON evidence_chunks(source);

CREATE INDEX IF NOT EXISTS idx_evidence_chunks_text_search
ON evidence_chunks USING gin(text_search);

-- Build this after enough rows exist; ivfflat is most useful after bulk load.
CREATE INDEX IF NOT EXISTS idx_evidence_chunks_embedding
ON evidence_chunks USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

CREATE TABLE IF NOT EXISTS agent_runs (
    run_id TEXT PRIMARY KEY,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    severity TEXT NOT NULL,
    confidence NUMERIC(4, 3) NOT NULL,
    response JSONB NOT NULL,
    trace JSONB NOT NULL DEFAULT '[]'::jsonb,
    latency_ms INTEGER,
    model_cost_usd NUMERIC(12, 6),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS eval_runs (
    eval_run_id TEXT PRIMARY KEY,
    suite TEXT NOT NULL,
    summary JSONB NOT NULL,
    passed INTEGER NOT NULL,
    failed INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    status TEXT NOT NULL,
    summary JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS source_states (
    source TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    last_success_at TIMESTAMPTZ,
    last_error_at TIMESTAMPTZ,
    last_error TEXT,
    records_indexed BIGINT NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
