-- What got done in the last 30 days, newest first.
SELECT closed, id, label, text
FROM tasks
WHERE status = 'done'
  AND closed >= date('now', 'localtime', '-30 days')
ORDER BY closed DESC;
