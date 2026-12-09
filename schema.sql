-- Wiremit transfers service - database schema (Task 1)
-- Target: PostgreSQL 14+
--
-- Three tables: customers, recipients (each belongs to one customer),
-- and transfers. Money is stored as NUMERIC(10,2) so we never lose cents to
-- floating point. Status is constrained to the four allowed values.

-- Clean slate so the script is safe to re-run (and to load in tests).
DROP TABLE IF EXISTS transfers CASCADE;
DROP TABLE IF EXISTS recipients CASCADE;
DROP TABLE IF EXISTS customers CASCADE;

-- Customers who send money.
CREATE TABLE customers (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name        TEXT        NOT NULL CHECK (length(trim(name)) > 0),
    email       TEXT        NOT NULL UNIQUE CHECK (position('@' IN email) > 1),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Saved recipients. Each recipient belongs to exactly one customer.
-- The UNIQUE (id, customer_id) pair lets transfers reference it with a
-- composite foreign key, so the database itself guarantees a transfer's
-- recipient belongs to the transfer's customer.
CREATE TABLE recipients (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id BIGINT      NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    name        TEXT        NOT NULL CHECK (length(trim(name)) > 0),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (id, customer_id)
);

-- Transfers. amount/fee/total are money; total must equal amount + fee.
-- Business rule: amount is between USD 10 and USD 1,000 (enforced here too,
-- not only in the API).
CREATE TABLE transfers (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  BIGINT        NOT NULL,
    recipient_id BIGINT        NOT NULL,
    amount       NUMERIC(10,2) NOT NULL CHECK (amount >= 10 AND amount <= 1000),
    fee          NUMERIC(10,2) NOT NULL CHECK (fee >= 0),
    total        NUMERIC(10,2) NOT NULL CHECK (total = amount + fee),
    status       TEXT          NOT NULL DEFAULT 'PENDING'
                 CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at   TIMESTAMPTZ   NOT NULL DEFAULT now(),
    -- Recipient must belong to this customer (composite FK into recipients).
    FOREIGN KEY (recipient_id, customer_id)
        REFERENCES recipients (id, customer_id)
);

-- Indexes that match how the API and reporting queries read the table.
CREATE INDEX idx_transfers_customer_created ON transfers (customer_id, created_at DESC);
CREATE INDEX idx_transfers_status_created   ON transfers (status, created_at);
