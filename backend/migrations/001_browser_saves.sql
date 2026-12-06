BEGIN;

CREATE TABLE case_release (
    case_id text NOT NULL,
    version integer NOT NULL,
    definition jsonb NOT NULL,
    PRIMARY KEY (case_id, version)
);

CREATE TABLE browser_session (
    credential_digest bytea PRIMARY KEY,
    expires_at timestamptz NOT NULL,
    current_attempt_id uuid,
    translation_dispatches double precision[] NOT NULL DEFAULT '{}'
);

CREATE TABLE case_attempt (
    id uuid PRIMARY KEY,
    credential_digest bytea NOT NULL REFERENCES browser_session ON DELETE CASCADE,
    case_id text NOT NULL,
    case_version integer NOT NULL,
    state jsonb NOT NULL,
    experiment jsonb,
    experiment_lease_until timestamptz,
    FOREIGN KEY (case_id, case_version) REFERENCES case_release (case_id, version),
    UNIQUE (credential_digest, id)
);

ALTER TABLE browser_session
    ADD FOREIGN KEY (credential_digest, current_attempt_id)
    REFERENCES case_attempt (credential_digest, id)
    DEFERRABLE INITIALLY DEFERRED;

COMMIT;
