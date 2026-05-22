-- FakeProof AI — PostgreSQL Database Initialization
-- Run this script to create all tables, indexes, and initial data.
-- Note: SQLAlchemy also auto-creates tables on startup, but this script
-- provides explicit DDL with performance-tuned indexes.

-- ── Extensions ────────────────────────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For fuzzy text search

-- ── Enum Types ────────────────────────────────────────────────────────────────
DO $$ BEGIN
    CREATE TYPE user_role AS ENUM ('user', 'analyst', 'admin', 'superadmin');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE claim_type AS ENUM ('refund_claim', 'merchant_upload', 'delivery_proof');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE claim_status AS ENUM ('pending', 'analyzing', 'analyzed', 'approved', 'rejected', 'under_review', 'escalated');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TYPE risk_level AS ENUM ('low', 'medium', 'high', 'critical');
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- ── Users Table ───────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email           VARCHAR(255) UNIQUE NOT NULL,
    full_name       VARCHAR(255) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role            user_role DEFAULT 'user' NOT NULL,
    is_active       BOOLEAN DEFAULT TRUE NOT NULL,
    is_verified     BOOLEAN DEFAULT FALSE NOT NULL,
    department      VARCHAR(100),
    created_at      TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at      TIMESTAMPTZ,
    last_login      TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_users_created ON users(created_at DESC);

-- ── Claims Table ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS claims (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    claim_type        claim_type NOT NULL,
    status            claim_status DEFAULT 'pending' NOT NULL,
    title             VARCHAR(500) NOT NULL,
    description       TEXT,
    order_id          VARCHAR(100),
    original_filename VARCHAR(500) NOT NULL,
    stored_filename   VARCHAR(500) NOT NULL,
    file_path         VARCHAR(1000) NOT NULL,
    file_size_bytes   BIGINT,
    mime_type         VARCHAR(100),
    image_hash        VARCHAR(64),
    image_width       INTEGER,
    image_height      INTEGER,
    has_exif          VARCHAR(10),
    reviewed_by       UUID REFERENCES users(id),
    review_notes      TEXT,
    reviewed_at       TIMESTAMPTZ,
    created_at        TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at        TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_claims_user_id ON claims(user_id);
CREATE INDEX IF NOT EXISTS idx_claims_type ON claims(claim_type);
CREATE INDEX IF NOT EXISTS idx_claims_status ON claims(status);
CREATE INDEX IF NOT EXISTS idx_claims_created ON claims(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_claims_image_hash ON claims(image_hash);
CREATE INDEX IF NOT EXISTS idx_claims_order_id ON claims(order_id);
CREATE INDEX IF NOT EXISTS idx_claims_title_trgm ON claims USING GIN(title gin_trgm_ops);

-- ── Analysis Results Table ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS analysis_results (
    id                         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    claim_id                   UUID UNIQUE NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
    trust_score                FLOAT NOT NULL,
    fraud_probability          FLOAT NOT NULL,
    ai_generated_probability   FLOAT NOT NULL,
    duplicate_probability      FLOAT NOT NULL,
    manipulation_probability   FLOAT NOT NULL,
    confidence                 FLOAT NOT NULL,
    risk_level                 risk_level NOT NULL,
    is_flagged                 BOOLEAN DEFAULT FALSE NOT NULL,
    detector_scores            JSONB DEFAULT '{}' NOT NULL,
    metadata_findings          JSONB,
    compression_findings       JSONB,
    ai_detector_findings       JSONB,
    duplicate_findings         JSONB,
    ocr_findings               JSONB,
    spatial_findings           JSONB,
    explanation_text           TEXT,
    heatmap_path               VARCHAR(1000),
    anomaly_regions            JSONB,
    duplicate_of_claim_id      UUID REFERENCES claims(id),
    similarity_score           FLOAT,
    extracted_text             TEXT,
    ocr_confidence             FLOAT,
    processing_time_ms         FLOAT,
    model_version              VARCHAR(50),
    created_at                 TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at                 TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_analysis_claim_id ON analysis_results(claim_id);
CREATE INDEX IF NOT EXISTS idx_analysis_risk_level ON analysis_results(risk_level);
CREATE INDEX IF NOT EXISTS idx_analysis_is_flagged ON analysis_results(is_flagged);
CREATE INDEX IF NOT EXISTS idx_analysis_created ON analysis_results(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_analysis_trust_score ON analysis_results(trust_score);

-- ── Image Embeddings Table ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS image_embeddings (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    claim_id        UUID UNIQUE NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
    image_hash      VARCHAR(64) NOT NULL,
    embedding_bytes BYTEA NOT NULL,
    embedding_dim   VARCHAR(10) DEFAULT '512' NOT NULL,
    faiss_index_id  VARCHAR(50),
    phash           VARCHAR(64),
    dhash           VARCHAR(64),
    created_at      TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_embeddings_claim_id ON image_embeddings(claim_id);
CREATE INDEX IF NOT EXISTS idx_embeddings_image_hash ON image_embeddings(image_hash);
CREATE INDEX IF NOT EXISTS idx_embeddings_phash ON image_embeddings(phash);
CREATE INDEX IF NOT EXISTS idx_embeddings_faiss_id ON image_embeddings(faiss_index_id);

-- ── Audit Logs Table ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS audit_logs (
    id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id       UUID REFERENCES users(id) ON DELETE SET NULL,
    action        VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50),
    resource_id   VARCHAR(100),
    claim_id      UUID REFERENCES claims(id) ON DELETE SET NULL,
    details       JSONB,
    notes         TEXT,
    ip_address    VARCHAR(50),
    user_agent    VARCHAR(500),
    endpoint      VARCHAR(200),
    http_method   VARCHAR(10),
    success       VARCHAR(10) DEFAULT 'true' NOT NULL,
    error_message TEXT,
    created_at    TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_audit_user_id ON audit_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_claim_id ON audit_logs(claim_id);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_resource ON audit_logs(resource_type, resource_id);

-- ── Notifications Table ───────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS notifications (
    id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id           UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title             VARCHAR(255) NOT NULL,
    message           TEXT NOT NULL,
    notification_type VARCHAR(50) DEFAULT 'info' NOT NULL,
    is_read           VARCHAR(10) DEFAULT 'false' NOT NULL,
    claim_id          UUID,
    action_url        VARCHAR(500),
    created_at        TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_created ON notifications(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_unread ON notifications(user_id, is_read);

-- ── Seed Data: Default Admin User ─────────────────────────────────────────────
-- Password: Admin123  (bcrypt hash — change immediately in production)
INSERT INTO users (email, full_name, hashed_password, role, is_active, is_verified)
VALUES (
    'admin@fakeproof.ai',
    'FakeProof Admin',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J4YmU4.nW',
    'admin',
    TRUE,
    TRUE
) ON CONFLICT (email) DO NOTHING;

-- ── Useful Views ──────────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW fraud_summary AS
SELECT
    c.id AS claim_id,
    c.claim_type,
    c.status,
    c.title,
    u.email AS user_email,
    ar.trust_score,
    ar.fraud_probability,
    ar.risk_level,
    ar.is_flagged,
    ar.ai_generated_probability,
    ar.duplicate_probability,
    c.created_at
FROM claims c
JOIN users u ON c.user_id = u.id
LEFT JOIN analysis_results ar ON ar.claim_id = c.id
ORDER BY c.created_at DESC;

COMMENT ON TABLE users IS 'FakeProof AI user accounts with role-based access control';
COMMENT ON TABLE claims IS 'Image submissions for fraud analysis (refund, merchant, delivery)';
COMMENT ON TABLE analysis_results IS 'ML fraud detection results per claim';
COMMENT ON TABLE image_embeddings IS 'CLIP embeddings for FAISS duplicate detection';
COMMENT ON TABLE audit_logs IS 'Immutable system audit trail for compliance';
COMMENT ON TABLE notifications IS 'In-app notifications for high-risk detections';
