-- Tick a task off. Done is final: the app never changes a done task again.
UPDATE tasks
SET status = 'done', closed = date('now', 'localtime')
WHERE id = '1005' AND status <> 'done';
