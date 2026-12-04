-- All open and waiting tasks, P1 first (uses the view).
SELECT id, prio, label, area, status, text, due
FROM active_tasks;
