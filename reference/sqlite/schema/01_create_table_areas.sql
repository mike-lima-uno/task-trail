-- Areas group tasks (mirrors areas.json).
CREATE TABLE IF NOT EXISTS areas (
    key      TEXT PRIMARY KEY,
    name     TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0
);
