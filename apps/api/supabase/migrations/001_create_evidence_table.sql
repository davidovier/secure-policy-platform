-- Create evidence table for policy decisions
CREATE TABLE IF NOT EXISTS evidence (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    team_id TEXT NOT NULL,
    repo TEXT NOT NULL,
    branch TEXT,
    stage TEXT,
    decision TEXT NOT NULL CHECK (decision IN ('allow', 'deny')),
    reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    recommendations JSONB NOT NULL DEFAULT '[]'::jsonb,
    payload_hash TEXT NOT NULL,
    raw_payload JSONB
);

-- Create indexes for common queries
CREATE INDEX idx_evidence_team_id ON evidence(team_id);
CREATE INDEX idx_evidence_repo ON evidence(repo);
CREATE INDEX idx_evidence_created_at ON evidence(created_at DESC);
CREATE INDEX idx_evidence_decision ON evidence(decision);

-- Enable Row Level Security
ALTER TABLE evidence ENABLE ROW LEVEL SECURITY;

-- Policy: Teams can only SELECT their own evidence (admin bypass)
CREATE POLICY "team_select_own_evidence" ON evidence
    FOR SELECT
    USING (
        team_id = (current_setting('request.jwt.claims', true)::json->>'team_id')
        OR (current_setting('request.jwt.claims', true)::json->>'role') = 'admin'
    );

-- Policy: Teams can only INSERT their own evidence
CREATE POLICY "team_insert_own_evidence" ON evidence
    FOR INSERT
    WITH CHECK (
        team_id = (current_setting('request.jwt.claims', true)::json->>'team_id')
    );

-- Policy: Service role can do anything (for API backend)
CREATE POLICY "service_role_full_access" ON evidence
    FOR ALL
    USING (auth.role() = 'service_role');
