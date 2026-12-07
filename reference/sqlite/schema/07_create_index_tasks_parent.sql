-- Speeds up finding the subtasks of a task.
CREATE INDEX IF NOT EXISTS idx_tasks_parent ON tasks (parent)
WHERE parent IS NOT NULL;
