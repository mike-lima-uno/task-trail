-- Groups of the "someday / maybe" list (mirrors someday.json).
CREATE TABLE IF NOT EXISTS someday_groups (
    id       INTEGER PRIMARY KEY,
    name     TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0
);
