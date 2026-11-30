CREATE TABLE research_skill_policy_history (
    owner_id TEXT NOT NULL,
    skill_name TEXT NOT NULL CHECK(length(skill_name) BETWEEN 1 AND 80),
    revision INTEGER NOT NULL CHECK(revision>=0),
    policy_json TEXT NOT NULL CHECK(length(policy_json) BETWEEN 2 AND 2000),
    event TEXT NOT NULL CHECK(event IN ('baseline','created','updated')),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(owner_id,skill_name,revision)
);
INSERT INTO research_skill_policy_history(owner_id,skill_name,revision,policy_json,event)
SELECT owner_id,skill_name,revision,policy_json,'baseline' FROM research_skill_policies;
