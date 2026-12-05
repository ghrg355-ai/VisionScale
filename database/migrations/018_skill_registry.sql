CREATE TABLE skill_registry_versions (
    skill_id TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK(revision > 0),
    concept TEXT NOT NULL,
    digest TEXT NOT NULL CHECK(length(digest)=64 AND digest NOT GLOB '*[^0-9a-f]*'),
    manifest TEXT NOT NULL CHECK(length(manifest) BETWEEN 1 AND 4096),
    PRIMARY KEY(skill_id, revision)
);
CREATE INDEX skill_registry_concept ON skill_registry_versions(concept);
CREATE TRIGGER skill_registry_identity BEFORE INSERT ON skill_registry_versions
BEGIN
    SELECT RAISE(ABORT,'Registry concept or ID collision')
    WHERE EXISTS (SELECT 1 FROM skill_registry_versions WHERE
        (concept=NEW.concept AND skill_id<>NEW.skill_id) OR
        (skill_id=NEW.skill_id AND concept<>NEW.concept));
    SELECT RAISE(ABORT,'Registry revisions must be contiguous')
    WHERE NEW.revision <> 1+COALESCE((SELECT MAX(revision) FROM skill_registry_versions WHERE skill_id=NEW.skill_id),0);
END;
CREATE TRIGGER skill_registry_no_update BEFORE UPDATE ON skill_registry_versions
BEGIN
    SELECT RAISE(ABORT,'Registry versions are immutable');
END;
CREATE TRIGGER skill_registry_no_delete BEFORE DELETE ON skill_registry_versions
BEGIN
    SELECT RAISE(ABORT,'Registry versions are immutable');
END;
