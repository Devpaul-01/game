# Archive of Small Alibis

The local preview serves the investigation desk, evidence, prepared interviews, structured accusations, accepted proof review, and the ambiguity editor from a single FastAPI origin. Progress is isolated by browser profile and lasts while the preview server runs. [Product requirements](PRD.md) · [Architecture](ARCHITECTURE.md)

## Mystery verification

The server-only model pins The Empty Case to its authored v1 release. Its timeline uses 30-second slots from 6:08 to 6:16 p.m. This captures the canonical removal time and lets a history extend beyond either photograph when that source is set aside. Adjacent locations can be crossed in one step. The case specifies connectivity and leaves travel durations open.

The engine checks complete modeled histories with Z3. Each search takes its own evidence selection. Accusation verification checks the entailment and relevance of individual claims, whether the claims identify the accused, and whether the cited evidence admits the accused and excludes other removers. The tests exercise the authored scenarios. [Case specification with spoilers](THE_EMPTY_CASE.md)

## Ambiguity editor

The server-side editor starts with all evidence active and binds each run to a case release, evaluator version, and selection revision. When the remover is unique, the explanation marks a set of sources that jointly rules out every other remover. The solver can find more than one sufficient set. An older result remains available by run number after a selection edit.

The editor's result, explanation, comparison, and clue inspection have separate response views. Clue inspection grants visibility within that experiment. Open the editor from the solved case. The local preview resumes the selection, opened sources, and completed runs while the server is running. [Editor architecture](ARCHITECTURE.md#7-playable-ambiguity-editor)

## Accusation drafts

The Empty Case lives in `mystery/cases/empty_case` within the server package. The manual builder and prose translator share the same draft schema and explicit submission function. The translator sends the player's prose and only records named in that prose that the current attempt has discovered. It leaves unclear fields for review. Submitting an edited draft checks its claims and evidence against the player's current discoveries through the existing Z3 verifier.

To enable optional prose translation in the local preview, set `GROQ_API_KEY` for the server process. Each player must opt in before translating. The structured builder remains available without a key or if translation fails. Preview rate limits reset when the server restarts.

## Local development

Use Python 3.14 with uv and Node.js 24 with npm. Run these commands from the repository root. In Windows PowerShell, use `npm.cmd` if running the npm PowerShell script is restricted. [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/)

```sh
uv sync --project backend --locked
npm --prefix frontend ci
npm --prefix frontend run build
uv run --project backend --locked uvicorn --app-dir backend archive_of_small_alibis.preview:app --host 127.0.0.1
```

Open <http://127.0.0.1:8000/>. The same server answers <http://127.0.0.1:8000/health/live>. Build the frontend before starting FastAPI.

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
