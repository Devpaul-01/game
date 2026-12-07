# Archive of Small Alibis

The local preview serves the investigation desk, evidence, live and prepared interviews, a sourced timeline, a linked notebook, authored hints, structured accusations, accepted proof review, and the ambiguity editor from a single FastAPI origin. Progress is isolated by browser profile. Configure PostgreSQL to keep supported progress across app restarts. [Product requirements](PRD.md) · [Architecture](ARCHITECTURE.md)

## Mystery verification

The server-only model pins The Empty Case to its authored v1 release. Its timeline uses 30-second slots from 6:08 to 6:16 p.m. This captures the canonical removal time and lets a history extend beyond either photograph when that source is set aside. Adjacent locations can be crossed in one step. The case specifies connectivity and leaves travel durations open.

The engine checks complete modeled histories with Z3. Each search takes its own evidence selection. Accusation verification checks the entailment and relevance of individual claims, whether the claims identify the accused, and whether the cited evidence admits the accused and excludes other removers. The tests exercise the authored scenarios. [Case specification with spoilers](THE_EMPTY_CASE.md)

## Ambiguity editor

The server-side editor starts with all evidence active and binds each run to a case release, evaluator version, and selection revision. When the remover is unique, the explanation marks a set of sources that jointly rules out every other remover. The solver can find more than one sufficient set. An older result remains available by run number after a selection edit.

The editor's result, explanation, comparison, and clue inspection have separate response views. Clue inspection grants visibility within that experiment. Open the editor from the solved case. Resume restores the selection, opened sources, and completed runs. [Editor architecture](ARCHITECTURE.md#7-playable-ambiguity-editor)

## Accusation drafts

The Empty Case lives in `mystery/cases/empty_case` within the server package. The manual builder and prose translator share the same draft schema and explicit submission function. The translator sends the player's prose and only records named in that prose that the current attempt has discovered. It leaves unclear fields for review. Submitting an edited draft checks its claims and evidence against the player's current discoveries through the existing Z3 verifier.

To enable optional prose translation in the local preview, set `GROQ_API_KEY` for the server process. Each player must opt in before translating. The structured builder remains available without a key or if translation fails. The same credential enables optional live witness rendering. The player confirms the interview notice before sending a question. Prepared replies remain available during provider failure.

### Live Groq smoke test

Set `GROQ_API_KEY` in the shell and run the smoke tests explicitly from the repository root.

```sh
uv run --project backend --locked pytest backend/smoke/live_groq.py -q
```

If the key is in `.env`, add `--env-file .env` before `pytest`. The tests use the production adapters with synthetic input from a fresh case. They check that Groq can select an authored witness reply and return a claim with its cited record for review. The regular test suite uses fakes. Verify the Groq organization's Zero Data Retention setting before enabling live play for the public. [Groq data controls](https://console.groq.com/docs/your-data)

## Local development

Use Python 3.14 with uv and Node.js 24 with npm. Run these commands from the repository root. In Windows PowerShell, use `npm.cmd` if running the npm PowerShell script is restricted. [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/)

```sh
uv sync --project backend --locked
npm --prefix frontend ci
npm --prefix frontend run build
uv run --project backend --locked uvicorn --app-dir backend archive_of_small_alibis.preview:app --host 127.0.0.1
```

Open <http://127.0.0.1:8000/>. The same server answers <http://127.0.0.1:8000/health/live>. Build the frontend before starting FastAPI.

## PostgreSQL saves

The preview uses in-memory saves by default. To test durable saves, apply the migrations in order to an empty PostgreSQL database, set `ALIBIS_DATABASE_URL` to its connection string, and start the preview. The app pins the case release on startup. It persists discoveries, accepted replies, received hints, notebook entries, accusation drafts and verdicts, and editor state. Confirmed restart starts a new attempt and retains the previous attempt separately.

```sh
psql --set=ON_ERROR_STOP=1 --file=backend/migrations/001_browser_saves.sql
psql --set=ON_ERROR_STOP=1 --file=backend/migrations/002_provider_dispatches.sql
psql --set=ON_ERROR_STOP=1 --file=backend/migrations/003_private_game_tables.sql
```

Configure `psql` to connect to the same database as the app. On an existing database, apply each pending migration in order. Connect the app with the backend-only role that owns the game tables. The private table migration enables row-level security and removes table grants for `PUBLIC` and any Supabase API roles present. Each app process keeps a pool of two to ten PostgreSQL connections while it runs. Include that maximum per process in the database connection budget. Groq capacity is shared across app instances when PostgreSQL is configured. Use a separate test database for integration checks. Set `ALIBIS_TEST_DATABASE_URL` to its connection string, then run `pytest` through uv as below. The tests apply the migration in temporary schemas and exercise resume across fresh app instances.

### Save restore rehearsal

Prepare a partly played case and a solved case with a saved editor result in separate browser profiles. Configure PostgreSQL service entries `alibis-source` and `alibis-restore` for the source and an empty, isolated restore database. Use the role that will own the restored tables. Keep the restore database private while applying grants and reapplying any recorded deletions and credential revocations.

```sh
pg_dump --dbname=service=alibis-source --strict-names --format=custom --file=alibis.dump \
  --table=public.case_release --table=public.browser_session \
  --table=public.case_attempt --table=public.provider_dispatch
pg_restore --dbname=service=alibis-restore --single-transaction --no-owner --no-privileges alibis.dump
psql --dbname=service=alibis-restore --set=ON_ERROR_STOP=1 --file=backend/migrations/003_private_game_tables.sql
```

Restart the test app at the same origin using the restored database and reopen both browser profiles. Check the pinned case release, partial draft, accepted proof, saved editor result, and isolation between profiles. Record the export timestamp, checksum, case and migration versions, and elapsed recovery time. Run exports outside the checkout and encrypt playtest backups before storing them. [Backup and restore policy](ARCHITECTURE.md#supabase-free-backup-and-restore)

## Service readiness

`/health/live` checks whether the web process responds. `/health/ready` checks that the frontend assets were built and, when PostgreSQL is configured, that the database has the private table migration and can serve the pinned case release. For an HTTPS deployment, set `ALIBIS_PUBLIC_ORIGIN` to the browser-facing origin. The service requires PostgreSQL in this mode and checks the incoming Host and mutation Origin against that configuration. Hosted proof checks and editor runs use two solver processes started before the app accepts requests, with up to eight queued requests and a five-second budget that includes queue time.

Application logs include `operation`, `outcome`, and `elapsed_ms` for live rendering, translation, and solver work. Count those events to track outcomes and measure latency. `solver_worker` events report queue saturation and execution timeouts. Save conflicts log revision classifications, and PostgreSQL failures log only the exception class and SQLSTATE.

## Railway candidate build

The Dockerfile builds the React bundle and installs only the locked Python runtime dependencies. It serves both from one process on Railway's `PORT`, or port 8000 locally. Build from the repository root with `docker build -t archive-of-small-alibis .`. Railway reads `railway.toml` and waits for `/health/ready` before switching traffic. The Railway probe hostname has access to the health routes.

Apply the PostgreSQL migrations before starting the candidate. Set `ALIBIS_DATABASE_URL` to the backend's TLS-enabled PostgreSQL connection string and `ALIBIS_PUBLIC_ORIGIN` to the exact public HTTPS origin. Set `ALIBIS_PLAYTEST_CONTACT` to the operator's public contact for deletion inquiries before sharing the playtest. The hosted case cover shows this contact alongside the retention policy. Set `GROQ_API_KEY` only after verifying Groq's organization-level data controls for the intended environment. Configure these values as service variables. Verify readiness, browser save isolation, and resume using the deployed HTTPS origin. [Railway health checks](https://docs.railway.com/deployments/healthchecks)

## Checks

```sh
uv run --project backend --locked pytest backend/tests
uv run --project backend --locked ruff check backend
uv run --project backend --locked ruff format --check backend
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

Install Playwright's Chromium once and run the browser suite against the preview server.

```sh
npm --prefix frontend exec -- playwright install chromium
npm --prefix frontend run test:e2e
```

Run the same Chromium suite against local HTTPS by setting `ALIBIS_DATABASE_URL` to a migrated test database and `ALIBIS_E2E_TLS_CERT` and `ALIBIS_E2E_TLS_KEY` to local PEM files. Use a test certificate for `127.0.0.1`. Playwright starts the app in public-origin mode and accepts the test certificate for this run. The suite then includes the secure save-cookie and foreign-origin checks.

To use an installed desktop browser, set `ALIBIS_E2E_CHANNEL=chrome` for Chrome or `ALIBIS_E2E_CHANNEL=msedge` for Edge before running Playwright. Leave it unset to use the Playwright Chromium build. The same HTTPS and PostgreSQL settings work with either installed browser.

### GitHub Actions

CI runs on pull requests, pushes to `main`, and manual runs. The Ubuntu job runs the locked backend checks with temporary PostgreSQL schemas, checks the frontend, and builds and starts the Linux image against PostgreSQL. It verifies the packaged service's readiness, frontend bundle, and case API, then runs Playwright Chromium over local HTTPS. The live Groq smoke is run separately. [CI workflow](.github/workflows/ci.yml)
