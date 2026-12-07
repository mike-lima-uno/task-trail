-- Tasks someone is working on, or that wait for an answer.
SELECT id, prio, text
FROM tasks
WHERE status = 'in_progress'
ORDER BY prio, id;
