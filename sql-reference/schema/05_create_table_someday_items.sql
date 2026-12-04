-- Items of a "someday / maybe" group.
CREATE TABLE IF NOT EXISTS someday_items (
    id       INTEGER PRIMARY KEY,
    group_id INTEGER NOT NULL REFERENCES someday_groups (id)
             ON DELETE CASCADE,
    text     TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0
);
