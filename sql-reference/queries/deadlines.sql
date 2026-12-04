-- The deadline rail: dated active tasks with the days left.
SELECT id,
       due,
       CAST(julianday(due)
            - julianday('now', 'localtime', 'start of day') AS INTEGER)
           AS days_left,
       coalesce(due_note, '') AS due_note,
       text
FROM tasks
WHERE status IN ('open', 'waiting') AND due IS NOT NULL
ORDER BY due;
