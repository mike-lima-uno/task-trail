-- One row per task (one line of tasks.jsonl or done/<year>.jsonl).
-- The CHECK constraints repeat the rules of task_trail/model.py.
CREATE TABLE IF NOT EXISTS tasks (
    id       TEXT PRIMARY KEY,
    prio     INTEGER NOT NULL DEFAULT 0 CHECK (prio BETWEEN 0 AND 999),
    area     TEXT REFERENCES areas (key),
    status   TEXT NOT NULL DEFAULT 'open'
             CHECK (status IN ('open', 'in_progress', 'done')),
    text     TEXT NOT NULL CHECK (text <> '' AND length(text) <= 2000),
    due      TEXT CHECK (due IS NULL OR date(due) IS due),
    parent   TEXT REFERENCES tasks (id),  -- the main task of a subtask
    created  TEXT CHECK (created IS NULL OR date(created) IS created),
    closed   TEXT CHECK (closed IS NULL OR date(closed) IS closed),
    position INTEGER NOT NULL DEFAULT 0,
    CHECK (status <> 'done' OR closed IS NOT NULL)
);
