-- Sample data (fake people only). Dates are relative to "now" so the queries always have something to show.

INSERT INTO customers (id, full_name, email) VALUES
  (1, 'Tendai Moyo',     'tendai.moyo@example.com'),
  (2, 'Rudo Chikwanha',  'rudo.chikwanha@example.com'),
  (3, 'Farai Ncube',     'farai.ncube@example.com'),
  (4, 'Chipo Dube',      'chipo.dube@example.com');   -- never sends a transfer

INSERT INTO recipients (id, customer_id, full_name, account_number) VALUES
  (1, 1, 'Mary Moyo',          'ZW-000111'),
  (2, 1, 'Tafara Moyo',        'ZW-000112'),
  (3, 2, 'Blessing Chikwanha', 'ZW-000221'),
  (4, 3, 'Nyasha Ncube',       'ZW-000331'),
  (5, 2, 'Kudzai Sibanda',     'ZW-000222');

INSERT INTO transfers (id, customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
  ( 1, 1, 1,  100.00,  3.00,  103.00, 'PAID',      now() - interval '2 days'),
  ( 2, 1, 1,   50.00,  2.00,   52.00, 'PENDING',   now() - interval '3 hours'),
  ( 3, 1, 2,  500.00, 15.00,  515.00, 'PAID',      now() - interval '5 days'),
  ( 4, 1, 2,   20.00,  2.00,   22.00, 'CANCELLED', now() - interval '1 day'),
  ( 5, 2, 3, 1000.00, 30.00, 1030.00, 'PAID',      now() - interval '4 days'),
  ( 6, 2, 3,   75.00,  2.25,   77.25, 'PENDING',   now() - interval '30 minutes'),
  ( 7, 2, 5,  250.00,  7.50,  257.50, 'FAILED',    now() - interval '6 days'),
  ( 8, 3, 4,   10.00,  2.00,   12.00, 'PENDING',   now() - interval '2 days'),
  ( 9, 3, 4,  300.00,  9.00,  309.00, 'PAID',      now() - interval '40 days'),
  (10, 3, 4,   66.67,  2.00,   68.67, 'PAID',      now() - interval '45 days'),
  (11, 1, 1,  150.00,  4.50,  154.50, 'PENDING',   now() - interval '90 minutes'),
  (12, 2, 3,  400.00, 12.00,  412.00, 'PAID',      now() - interval '35 days');

-- Explicit ids were used above, so move the identity counters past them.
SELECT setval(pg_get_serial_sequence('customers',  'id'), (SELECT max(id) FROM customers));
SELECT setval(pg_get_serial_sequence('recipients', 'id'), (SELECT max(id) FROM recipients));
SELECT setval(pg_get_serial_sequence('transfers',  'id'), (SELECT max(id) FROM transfers));
