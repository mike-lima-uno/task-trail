-- A main task with its subtasks, open ones first.
SELECT p.id AS main_id, p.text AS main_task, c.id, c.status, c.text
FROM tasks AS p
JOIN tasks AS c ON c.parent = p.id
WHERE p.id = '1003'
ORDER BY c.status = 'done', c.prio;
