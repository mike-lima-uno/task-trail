-- The id the app would give the next new task (highest number + 1).
SELECT CAST(coalesce(max(CAST(id AS INTEGER)), 1000) + 1 AS TEXT) AS next_id
FROM tasks
WHERE id NOT GLOB '*[^0-9]*';
