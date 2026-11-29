CREATE TABLE private_research_schedules (
    id TEXT PRIMARY KEY NOT NULL,
    owner_id TEXT NOT NULL,
    command TEXT NOT NULL CHECK(command IN ('research','skill-research')),
    topic TEXT NOT NULL CHECK(length(topic) BETWEEN 1 AND 4000),
    cadence TEXT NOT NULL CHECK(cadence IN ('daily','weekly','monthly','custom','continuous')),
    interval_seconds INTEGER NOT NULL CHECK(interval_seconds BETWEEN 900 AND 31536000),
    status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused','cancelled')),
    next_run INTEGER NOT NULL,
    last_run INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
ALTER TABLE private_research_jobs ADD COLUMN schedule_id TEXT REFERENCES private_research_schedules(id);
CREATE INDEX private_research_schedules_due ON private_research_schedules(status,next_run);
CREATE INDEX private_research_jobs_schedule ON private_research_jobs(schedule_id,status);
