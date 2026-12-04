CREATE TABLE master_skill_learning (
    id TEXT PRIMARY KEY NOT NULL,
    owner_id TEXT NOT NULL,
    personality TEXT NOT NULL CHECK(personality IN ('male','female')),
    skill_id TEXT NOT NULL CHECK(skill_id='AI-1000' OR (skill_id GLOB 'AI-[0-9][0-9][0-9]' AND skill_id!='AI-000')),
    learning_day TEXT NOT NULL CHECK(length(learning_day)=10),
    outcome TEXT NOT NULL CHECK(outcome IN ('studied','assessment_passed','assessment_failed')),
    evidence_sha256 TEXT NOT NULL CHECK(length(evidence_sha256)=64 AND evidence_sha256 NOT GLOB '*[^0-9a-f]*'),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(owner_id,evidence_sha256)
);
CREATE INDEX master_skill_learning_scope ON master_skill_learning(owner_id,personality,skill_id,learning_day,id);
