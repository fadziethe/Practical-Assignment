-- Wiremit transfers service - sample data (Task 1)
--
-- Loaded after schema.sql. IDs are generated sequentially on a fresh load,
-- so customers get 1..4, recipients 1..5. We rely on that here for clarity.
-- created_at values are relative to now() so the "older than 1 hour" and
-- "this month" queries always have something sensible to show.

-- Customers (customer 4 never sends a transfer - used by query (c)).
INSERT INTO customers (name, email) VALUES
    ('Tatenda Moyo',   'tatenda.moyo@example.com'),
    ('Rudo Chikafu',   'rudo.chikafu@example.com'),
    ('Blessing Ncube', 'blessing.ncube@example.com'),
    ('Farai Dube',     'farai.dube@example.com');

-- Recipients, each owned by one customer.
INSERT INTO recipients (customer_id, name) VALUES
    (1, 'Anesu Moyo (UK)'),
    (1, 'Kuda Moyo (SA)'),
    (2, 'Chiedza Chikafu (UK)'),
    (3, 'Simbarashe Ncube (US)'),
    (3, 'Nyasha Ncube (UK)');

-- Transfers: a mix of statuses and dates.
-- Fee = 3% of amount, minimum USD 2.00; total = amount + fee.
INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    (1, 1,  100.00,  3.00,  103.00, 'PAID',      now() - interval '3 days'),
    (1, 2,   50.00,  2.00,   52.00, 'PENDING',   now() - interval '2 hours'),
    (1, 1,  250.00,  7.50,  257.50, 'PENDING',   now() - interval '20 minutes'),
    (2, 3, 1000.00, 30.00, 1030.00, 'PAID',      now() - interval '10 days'),
    (2, 3,   10.00,  2.00,   12.00, 'FAILED',    now() - interval '5 days'),
    (2, 3,  500.00, 15.00,  515.00, 'PENDING',   now() - interval '90 minutes'),
    (3, 4,   66.67,  2.00,   68.67, 'PAID',      now() - interval '1 day'),
    (3, 5,   75.00,  2.25,   77.25, 'CANCELLED', now() - interval '4 days'),
    (3, 4,  300.00,  9.00,  309.00, 'PAID',      now() - interval '12 hours'),
    (1, 1,   20.00,  2.00,   22.00, 'PAID',      now() - interval '40 days'),
    (2, 3,  150.00,  4.50,  154.50, 'PENDING',   now() - interval '3 hours'),
    (3, 5,   40.00,  2.00,   42.00, 'PAID',      now() - interval '45 days');
