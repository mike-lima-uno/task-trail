-- Tasks blocked on someone else's answer.
SELECT id, prio, label, text
FROM tasks
WHERE status = 'waiting'
ORDER BY prio, label;
