-- Add a task. Replace the values; get the id from next_task_id.sql.
INSERT INTO tasks (id, prio, label, area, status, text, due, created, position)
VALUES ('1016', 3, 'HOUSING', 'home', 'open', 'Book the chimney sweep.',
        '2027-01-20', date('now', 'localtime'),
        (SELECT coalesce(max(position), 0) + 1 FROM tasks));
