-- Every solution written on a task, newest first.
SELECT l.date, t.id, t.text AS task, l.text AS solution
FROM task_log AS l
JOIN tasks AS t ON t.id = l.task_id
WHERE l.kind = 'solution'
ORDER BY l.date DESC, t.id;
