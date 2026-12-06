BEGIN;

ALTER TABLE case_release ENABLE ROW LEVEL SECURITY;
ALTER TABLE browser_session ENABLE ROW LEVEL SECURITY;
ALTER TABLE case_attempt ENABLE ROW LEVEL SECURITY;
ALTER TABLE provider_dispatch ENABLE ROW LEVEL SECURITY;

REVOKE ALL PRIVILEGES ON TABLE
    case_release, browser_session, case_attempt, provider_dispatch FROM PUBLIC;

-- Supabase may grant public-schema table permissions to its API roles by default.
DO $$
DECLARE
    api_role text;
BEGIN
    FOR api_role IN
        SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated', 'service_role')
    LOOP
        EXECUTE format(
            'REVOKE ALL PRIVILEGES ON TABLE case_release, browser_session, case_attempt, provider_dispatch FROM %I',
            api_role
        );
    END LOOP;
END;
$$;

COMMIT;
