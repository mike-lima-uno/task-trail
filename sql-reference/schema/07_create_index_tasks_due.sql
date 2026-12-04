-- Speeds up the deadline rail; only tasks with a date are indexed.
CREATE INDEX IF NOT EXISTS idx_tasks_due ON tasks (due) WHERE due IS NOT NULL;
