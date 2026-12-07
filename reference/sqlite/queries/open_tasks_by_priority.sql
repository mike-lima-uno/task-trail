-- All open and in-progress tasks, most urgent first (uses the view).
SELECT id, prio, area, status, text, due, parent
FROM active_tasks;
