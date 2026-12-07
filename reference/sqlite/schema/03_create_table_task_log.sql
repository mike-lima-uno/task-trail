-- Comments and solutions written on a task (mirrors the "log" list).
CREATE TABLE IF NOT EXISTS task_log (
    task_id  TEXT NOT NULL REFERENCES tasks (id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    date     TEXT NOT NULL CHECK (date(date) IS date),
    kind     TEXT NOT NULL CHECK (kind IN ('comment', 'solution')),
    text     TEXT NOT NULL CHECK (text <> ''),
    PRIMARY KEY (task_id, position)
);
