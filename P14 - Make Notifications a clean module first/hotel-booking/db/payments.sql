-- P12b: the payments database - a second PostgreSQL, standing in for the system that holds the
-- guests' money. PostgreSQL runs this file once, when the payments database is first created.
-- P12c: it is the card company now - another company's system, with its own record of every request.

-- What each guest has on their card. Nobody may spend money they do not have.
CREATE TABLE accounts (
    guest_email text          PRIMARY KEY,
    balance     numeric(10,2) NOT NULL CHECK (balance >= 0),
    -- P12c Step 4: a closed card can neither be charged nor take a refund.
    closed      boolean       NOT NULL DEFAULT false
);

-- P12c Step 3: one row per request id the card company has decided: a charge, a decline, a refund, or the
-- void that stops a charge which never arrived from ever being taken. Asked again, it answers from here.
CREATE TABLE charges (
    request_id     text          PRIMARY KEY,
    reservation_id text          NOT NULL,
    guest_email    text          NOT NULL,
    kind           text          NOT NULL CHECK (kind IN ('charge', 'declined', 'refund', 'void')),
    amount         numeric(10,2) NOT NULL CHECK (amount >= 0)
);

INSERT INTO accounts (guest_email, balance) VALUES
    ('maya@example.com', 500),
    ('omar@example.com', 500),
    ('nora@example.com', 500),
    ('ali@example.com', 100);

-- P10's tools/burst books as guest1R7@example.com ... guest15R8@example.com. They get accounts too,
-- so it still books.
INSERT INTO accounts (guest_email, balance)
SELECT format('guest%s%s@example.com', night, room), 500
FROM generate_series(1, 15) AS night, unnest(ARRAY['R7', 'R8']) AS room;
