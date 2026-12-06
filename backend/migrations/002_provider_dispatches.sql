BEGIN;

CREATE TABLE provider_dispatch (
    id uuid PRIMARY KEY,
    dispatched_at timestamptz NOT NULL DEFAULT now(),
    lease_until timestamptz
);

CREATE INDEX provider_dispatch_time ON provider_dispatch (dispatched_at);

COMMIT;
