-- Untick a task: back to open, closed date removed.
UPDATE tasks
SET status = 'open', closed = NULL
WHERE id = '1005';
