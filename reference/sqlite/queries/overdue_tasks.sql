-- Active tasks whose date has passed.
SELECT id, due, text
FROM tasks
WHERE status IN ('open', 'in_progress')
  AND due < date('now', 'localtime')
ORDER BY due;
