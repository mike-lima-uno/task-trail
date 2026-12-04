-- Tick a task off. The closed date is required for status 'done'.
UPDATE tasks
SET status = 'done', closed = date('now', 'localtime')
WHERE id = '1005';
