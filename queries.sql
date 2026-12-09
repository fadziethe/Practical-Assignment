-- Wiremit transfers service - reporting queries (Task 1)
-- Target: PostgreSQL 14+

-- (a) PENDING transfers older than 1 hour, with customer and recipient names.
--     These are the transfers that have been sitting unpaid and may need a nudge.
SELECT
    t.id,
    c.name        AS customer_name,
    r.name        AS recipient_name,
    t.amount,
    t.fee,
    t.total,
    t.created_at
FROM transfers t
JOIN customers  c ON c.id = t.customer_id
JOIN recipients r ON r.id = t.recipient_id
WHERE t.status = 'PENDING'
  AND t.created_at < now() - interval '1 hour'
ORDER BY t.created_at;

-- (b) Total amount and total fees per customer for the current calendar month,
--     highest spenders first.
--     Note: this counts every transfer created this month regardless of status.
--     If "money actually moved" is wanted, add e.g. AND t.status = 'PAID'.
SELECT
    c.id,
    c.name,
    COUNT(*)      AS transfer_count,
    SUM(t.amount) AS total_amount,
    SUM(t.fee)    AS total_fees
FROM customers  c
JOIN transfers  t ON t.customer_id = c.id
WHERE t.created_at >= date_trunc('month', now())
  AND t.created_at <  date_trunc('month', now()) + interval '1 month'
GROUP BY c.id, c.name
ORDER BY total_amount DESC;

-- (c) Customers who have never sent a transfer.
SELECT
    c.id,
    c.name,
    c.email
FROM customers c
WHERE NOT EXISTS (
    SELECT 1
    FROM transfers t
    WHERE t.customer_id = c.id
)
ORDER BY c.id;
