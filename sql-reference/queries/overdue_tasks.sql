-- Active tasks whose date has passed.
SELECT id, due, label, text
FROM tasks
WHERE status IN ('open', 'waiting')
  AND due < date('now', 'localtime')
ORDER BY due;
