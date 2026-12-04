-- How many tasks per area and status.
SELECT a.name AS area, t.status, count(*) AS tasks
FROM tasks AS t
JOIN areas AS a ON a.key = t.area
GROUP BY a.name, t.status
ORDER BY a.position, t.status;
