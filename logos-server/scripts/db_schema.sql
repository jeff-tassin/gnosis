-- Logos schema. Assumes the database and the `logos` schema already exist:
--   CREATE DATABASE logos;
--   \c logos
--   CREATE SCHEMA logos;

CREATE OR REPLACE FUNCTION logos.update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Users table
CREATE TABLE logos.users (
    id INT4 GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username VARCHAR(64) NOT NULL,
    email VARCHAR(256),
    first_name VARCHAR(64),
    last_name VARCHAR(64),
    password VARCHAR(128) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ
);

CREATE TRIGGER users_updated_at
    BEFORE UPDATE ON logos.users
    FOR EACH ROW
    EXECUTE FUNCTION logos.update_updated_at();

CREATE UNIQUE INDEX idx_users_lower_username ON logos.users(LOWER(username));
CREATE UNIQUE INDEX idx_users_email ON logos.users(email);

-- Login sessions. The browser cookie carries a random token; only its
-- SHA-256 digest is stored, so a database leak does not expose live sessions.
CREATE TABLE logos.sessions (
    id INT4 GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    token_hash CHAR(64) NOT NULL,
    user_id INT4 NOT NULL REFERENCES logos.users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ
);

CREATE UNIQUE INDEX idx_sessions_token_hash ON logos.sessions(token_hash);
CREATE INDEX idx_sessions_user_id ON logos.sessions(user_id);

CREATE TRIGGER sessions_updated_at
    BEFORE UPDATE ON logos.sessions
    FOR EACH ROW
    EXECUTE FUNCTION logos.update_updated_at();

-- Projects group a user's notes. Names are unique per user, case-insensitively.
CREATE TABLE logos.projects (
    id INT4 GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    user_id INT4 NOT NULL REFERENCES logos.users(id),
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ
);

CREATE UNIQUE INDEX idx_projects_user_lower_name ON logos.projects(user_id, LOWER(name));

CREATE TRIGGER projects_updated_at
    BEFORE UPDATE ON logos.projects
    FOR EACH ROW
    EXECUTE FUNCTION logos.update_updated_at();

-- Titles are unique per user (case-insensitive), across all of the user's
-- projects, because wikilinks ([[Title]] in note text) resolve to notes by
-- title. A project that still has notes cannot be deleted (no cascade).
CREATE TABLE logos.notes (
    id INT4 GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title VARCHAR(256) NOT NULL,
    note TEXT NOT NULL,
    project_id INT4 NOT NULL REFERENCES logos.projects(id),
    user_id INT4 NOT NULL REFERENCES logos.users(id),
    last_viewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ
);

CREATE INDEX idx_notes_project_id ON logos.notes(project_id);
CREATE UNIQUE INDEX idx_notes_user_lower_title ON logos.notes(user_id, LOWER(title));

-- updated_at tracks edits only: recording a view (last_viewed_at) must not
-- make the note look modified, hence the WHEN clause.
CREATE TRIGGER notes_updated_at
    BEFORE UPDATE ON logos.notes
    FOR EACH ROW
    WHEN ((OLD.title, OLD.note, OLD.project_id)
          IS DISTINCT FROM (NEW.title, NEW.note, NEW.project_id))
    EXECUTE FUNCTION logos.update_updated_at();

-- Tags are derived from note text (#tag, #nested/tag) on every save. They
-- are case-insensitive; the first-seen casing is kept for display.
CREATE TABLE logos.tags (
    id INT4 GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tag VARCHAR(128) NOT NULL,
    user_id INT4 NOT NULL REFERENCES logos.users(id),
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ
);

CREATE UNIQUE INDEX idx_tags_user_lower_tag ON logos.tags(user_id, LOWER(tag));

CREATE TRIGGER tags_updated_at
    BEFORE UPDATE ON logos.tags
    FOR EACH ROW
    EXECUTE FUNCTION logos.update_updated_at();

CREATE TABLE logos.note_tags (
    id INT4 GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    note_id INT4 NOT NULL REFERENCES logos.notes(id) ON DELETE CASCADE,
    tag_id INT4 NOT NULL REFERENCES logos.tags(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ,
    UNIQUE (note_id, tag_id)
);

CREATE INDEX idx_note_tags_tag_id ON logos.note_tags(tag_id);

CREATE TRIGGER note_tags_updated_at
    BEFORE UPDATE ON logos.note_tags
    FOR EACH ROW
    EXECUTE FUNCTION logos.update_updated_at();
