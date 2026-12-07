-- The deadline rail: dated active tasks with the days left.
SELECT id,
       due,
       CAST(julianday(due)
            - julianday('now', 'localtime', 'start of day') AS INTEGER)
           AS days_left,
       text
FROM tasks
WHERE status IN ('open', 'in_progress') AND due IS NOT NULL
ORDER BY due;
