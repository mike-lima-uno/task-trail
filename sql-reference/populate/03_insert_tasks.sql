-- Generated from sample-data by build_db.py.
INSERT INTO tasks (id, prio, label, area, status, text, due, due_note, ref, link, link_text, note, created, closed, position)
VALUES
    ('1001', 1, 'TAXES', 'fin', 'open', 'File the 2025 tax return (gather payslips, insurance and donation receipts).', '2026-12-15', 'tax office deadline', NULL, NULL, NULL, NULL, '2026-11-20', NULL, 1),
    ('1002', 1, 'HOUSING', 'home', 'waiting', 'Landlord asked for the heating meter reading – sent photo, waiting for confirmation.', NULL, NULL, NULL, NULL, NULL, NULL, '2026-11-25', NULL, 2),
    ('1003', 1, 'JOBS', 'work', 'open', 'Update the CV with the new certificates and send it to the recruiter.', '2026-12-07', NULL, NULL, 'https://example.com/job-posting', 'Job posting', NULL, '2026-12-01', NULL, 3),
    ('1004', 2, 'JOBS', 'work', 'open', 'Prepare a 5-minute project walkthrough for the technical interview.', NULL, NULL, '1003', NULL, NULL, NULL, '2026-12-01', NULL, 4),
    ('1005', 2, 'SCHOOL', 'family', 'open', 'Read the school letter about the winter party and reply.', NULL, NULL, NULL, NULL, NULL, NULL, '2026-12-01', NULL, 5),
    ('1006', 2, 'HEALTH', 'family', 'waiting', 'Asked the clinic for an appointment – no answer yet, call on Monday.', NULL, NULL, NULL, NULL, NULL, NULL, '2026-11-28', NULL, 6),
    ('1007', 2, 'BANK', 'fin', 'open', 'Compare account fees and switch to a cheaper account.', NULL, NULL, NULL, NULL, NULL, NULL, '2026-11-10', NULL, 7),
    ('1008', 3, 'STUDY', 'study', 'open', 'Finish the networking course module 3 (subnetting).', '2027-01-10', NULL, NULL, NULL, NULL, NULL, '2026-11-05', NULL, 8),
    ('1009', 3, 'GITHUB', 'tech', 'open', 'Add a README and screenshots to the subnetting calculator repository.', NULL, NULL, NULL, NULL, NULL, NULL, '2026-11-12', NULL, 9),
    ('1010', 3, 'HOUSING', 'home', 'open', 'Fix the garden fence before the winter storms.', NULL, NULL, NULL, NULL, NULL, NULL, '2026-10-30', NULL, 10),
    ('1011', 4, 'STUDY', 'study', 'open', 'Look into the CompTIA Network+ exam dates.', NULL, NULL, NULL, NULL, NULL, NULL, '2026-10-02', NULL, 11),
    ('1012', 0, 'IDEAS', 'tech', 'open', 'Small app that shuffles the keys of an on-screen keyboard.', NULL, NULL, NULL, NULL, NULL, NULL, '2026-09-15', NULL, 12),
    ('1013', 2, 'BANK', 'fin', 'review', 'Cancel the old phone contract that still charges 4.95 EUR.', NULL, NULL, NULL, NULL, NULL, 'Cancellation confirmation arrived by e-mail on 28/11.', '2026-10-01', NULL, 13),
    ('1014', 1, 'SCHOOL', 'family', 'done', 'Submit the tablet subsidy application.', NULL, NULL, NULL, NULL, NULL, 'Application sent.', '2026-11-21', '2026-12-03', 14),
    ('1015', 2, 'TAXES', 'fin', 'done', 'Pay the car tax notice.', NULL, NULL, NULL, NULL, NULL, NULL, '2026-11-01', '2026-11-18', 15);
