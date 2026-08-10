-- ============================================================
-- EduCode AI Tutor — Supabase PostgreSQL Schema
-- Run this in Supabase SQL Editor (one time setup)
-- ============================================================

-- -------------------------
-- TABLE: code_analysis_history
-- -------------------------
CREATE TABLE IF NOT EXISTS code_analysis_history (
    id              BIGSERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    code            TEXT NOT NULL,
    language        TEXT NOT NULL DEFAULT 'python',
    error_type      TEXT,
    error_message   TEXT,
    error_line      INTEGER,
    explanation     TEXT,
    suggested_fix   TEXT,       -- corrected_code
    learning_topic  TEXT,       -- concept_tag
    solved          BOOLEAN DEFAULT FALSE,
    attempts        INTEGER DEFAULT 1
);

-- -------------------------
-- TABLE: users
-- (Supabase Auth auto-manages auth.users; this mirrors public profile data)
-- -------------------------
CREATE TABLE IF NOT EXISTS users (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email       TEXT UNIQUE NOT NULL,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- -------------------------
-- TABLE: learning_progress
-- Tracks per-topic error & solve counts per user
-- -------------------------
CREATE TABLE IF NOT EXISTS learning_progress (
    id           BIGSERIAL PRIMARY KEY,
    user_id      UUID REFERENCES users(id) ON DELETE CASCADE,
    topic        TEXT NOT NULL,
    error_count  INTEGER DEFAULT 0,
    solved_count INTEGER DEFAULT 0,
    last_attempt TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, topic)
);

-- -------------------------
-- TABLE: chat_history
-- Stores follow-up Q&A messages per submission
-- -------------------------
CREATE TABLE IF NOT EXISTS chat_history (
    id              BIGSERIAL PRIMARY KEY,
    submission_id   BIGINT REFERENCES code_analysis_history(id) ON DELETE CASCADE,
    role            TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    message         TEXT NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- -------------------------
-- Row Level Security (RLS) — enable for production
-- For now, allow all access (suitable for backend-only API key usage)
-- -------------------------
ALTER TABLE code_analysis_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE learning_progress ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;

-- Grant full access via service_role (used by backend server key)
CREATE POLICY "service_role_all_code_analysis_history"
    ON code_analysis_history FOR ALL
    USING (true)
    WITH CHECK (true);

CREATE POLICY "service_role_all_chat_history"
    ON chat_history FOR ALL
    USING (true)
    WITH CHECK (true);

CREATE POLICY "service_role_all_learning_progress"
    ON learning_progress FOR ALL
    USING (true)
    WITH CHECK (true);

CREATE POLICY "service_role_all_users"
    ON users FOR ALL
    USING (true)
    WITH CHECK (true);
