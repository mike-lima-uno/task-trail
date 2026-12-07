-- Tasks per area and status ("(no area)" for tasks without one).
SELECT coalesce(a.name, '(no area)') AS area, t.status, count(*) AS tasks
FROM tasks AS t
LEFT JOIN areas AS a ON a.key = t.area
GROUP BY a.name, t.status
ORDER BY a.position, t.status;
