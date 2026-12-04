-- One row per task (mirrors one line of tasks.jsonl).
-- The CHECK constraints repeat the rules of task_trail/store.py.
CREATE TABLE IF NOT EXISTS tasks (
    id        TEXT PRIMARY KEY,
    prio      INTEGER NOT NULL DEFAULT 0 CHECK (prio BETWEEN 0 AND 4),
    label     TEXT NOT NULL CHECK (label <> ''),
    area      TEXT NOT NULL REFERENCES areas (key),
    status    TEXT NOT NULL DEFAULT 'open'
              CHECK (status IN ('open', 'waiting', 'review', 'done')),
    text      TEXT NOT NULL CHECK (text <> '' AND length(text) <= 2000),
    due       TEXT CHECK (due IS NULL OR date(due) IS due),
    due_note  TEXT,
    ref       TEXT,  -- no foreign key: may point to a task kept elsewhere
    link      TEXT CHECK (link IS NULL OR link LIKE 'http://%'
                          OR link LIKE 'https://%'),
    link_text TEXT,
    note      TEXT,
    created   TEXT CHECK (created IS NULL OR date(created) IS created),
    closed    TEXT CHECK (closed IS NULL OR date(closed) IS closed),
    position  INTEGER NOT NULL DEFAULT 0,  -- line number in tasks.jsonl
    CHECK (status <> 'done' OR closed IS NOT NULL)
);
