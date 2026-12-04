-- Open and waiting tasks in the order the app shows them.
CREATE VIEW IF NOT EXISTS active_tasks AS
SELECT t.id, t.prio, t.label, a.name AS area, t.status, t.text,
       t.due, t.due_note, t.link
FROM tasks AS t
JOIN areas AS a ON a.key = t.area
WHERE t.status IN ('open', 'waiting')
ORDER BY CASE t.prio WHEN 0 THEN 9 ELSE t.prio END,
         t.due IS NULL, t.due, t.label;
