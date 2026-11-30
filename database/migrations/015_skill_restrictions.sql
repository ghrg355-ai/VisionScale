CREATE TABLE research_skill_policies (
    owner_id TEXT NOT NULL,
    skill_name TEXT NOT NULL CHECK(length(skill_name) BETWEEN 1 AND 80),
    policy_json TEXT NOT NULL CHECK(length(policy_json) BETWEEN 2 AND 2000),
    revision INTEGER NOT NULL DEFAULT 0 CHECK(revision>=0),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(owner_id,skill_name)
);
INSERT INTO research_skill_policies(owner_id,skill_name,policy_json)
SELECT DISTINCT owner_id,skill_name,'{"max_input":4096,"max_output":16384,"operations":["casefold","collapse_whitespace","normalize_nfc","strip"]}'
FROM research_skill_installations;
