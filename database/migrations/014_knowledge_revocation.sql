ALTER TABLE research_knowledge_versions ADD COLUMN revocation_reason TEXT CHECK(revocation_reason IS NULL OR (revoked_at IS NOT NULL AND length(trim(revocation_reason)) BETWEEN 1 AND 2000));
