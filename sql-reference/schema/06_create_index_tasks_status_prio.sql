-- Speeds up the main list: active tasks by priority.
CREATE INDEX IF NOT EXISTS idx_tasks_status_prio ON tasks (status, prio);
