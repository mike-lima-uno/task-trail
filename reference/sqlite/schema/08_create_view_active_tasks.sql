-- Open and in-progress tasks in the order the app shows them.
CREATE VIEW IF NOT EXISTS active_tasks AS
SELECT t.id, t.prio, a.name AS area, t.status, t.text, t.due, t.parent
FROM tasks AS t
LEFT JOIN areas AS a ON a.key = t.area
WHERE t.status IN ('open', 'in_progress')
ORDER BY CASE t.prio WHEN 0 THEN 1000 ELSE t.prio END,
         t.due IS NULL, t.due, t.id;
