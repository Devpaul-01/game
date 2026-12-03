# Archive of Small Alibis

## 1. Overview and design decisions

The first public playtest ships *The Empty Case* as a fixed, versioned mystery for desktop and laptop browsers. Players enter through a public link, build an evidence-backed accusation, and experiment with the solved case. Canonical events, witness statements, player discoveries, player inferences, and the conclusions supported by a proof are distinct parts of the domain. This document contains team-only spoilers. [Product requirements](PRD.md) · [Case specification](THE_EMPTY_CASE.md)

| Decision | Playtest design |
| --- | --- |
| Application | One same-origin Railway service. React and TypeScript run in the browser. FastAPI serves the built frontend and owns the game API. |
| Verification | A deterministic Python engine uses Z3 behind a solver interface. Case validation, accusations, and experiments share a world model and choose their own active premises. Each case defines its structured claim types and relevance rules. |
| Editor | The engine finds and verifies alternatives. The server keeps complete histories and source checks. Players can compare histories immediately and inspect unopened clues to reveal the details they authorize. |
| Live interviews | The engine selects authorized meaning. Groq `openai/gpt-oss-20b` selects one eligible authored rendering using strict JSON output. Interview-level review covers the variety and naturalness of each witness's dialogue. |
| Persistence | Supabase Free supplies managed PostgreSQL. FastAPI authorizes anonymous saves through a persistent browser credential. The operator takes encrypted logical backups. |
| Data lifecycle | Current and earlier saves have no scheduled expiry. The operator decides when to delete data and carries out deletions. |

## 2. Components and dependencies

```mermaid
flowchart LR
    Browser[React investigation desk] --> API[FastAPI game application on Railway]
    API --> Sessions[Session and attempt services]
    API --> Play[Investigation, interviews, accusations, and editor]
    Play --> Engine[Case rules and mystery engine]
    Engine --> Solver[Bounded Z3 execution]
    Play --> Renderer[Witness rendering adapter]
    Renderer --> Groq[Groq]
    Sessions --> Store[(Supabase PostgreSQL)]
    Play --> Store
    Play --> Views[Authorized response views]
    Views --> API
```

| Component | Responsibility and authority |
| --- | --- |
| Browser | Leads, evidence, interviews, timeline, notebook, proof builder, solved review, and editor. Keeps recoverable input and shows pending, saved, and unavailable states. Receives authorized views of server state. |
| FastAPI routes and session service | Validate inputs, resolve the browser credential and current attempt, enforce access and limits, and dispatch scoped operations. |
| Investigation and interview services | Apply discovery and disclosure rules, serve hints and prepared responses, manage drafts and accepted turns, and assemble the investigation view. |
| Case and mystery engine | Own formal case semantics, canonical validation, admissibility, witness response selection, proof verification, and experiment queries. Produce structured findings with provenance. |
| Z3 adapter | Compile bounded queries and return satisfiability results, requested modeled histories, and typed failures. Keep raw solver models private. |
| Witness rendering adapter | Ask Groq to choose an eligible rendering and validate the result. The interview service owns state transitions and persistence. |
| Editor and response views | Persist experiment selections and outcomes. Project them according to attempt and clue visibility. Other views gate the case file, evidence, proof, and reconstruction. |
| Persistence | Load immutable releases, authorize repository operations under their session and attempt scope, and provide transactional and retry boundaries. PostgreSQL owns durable state. |

The engine takes case data and explicit query inputs, independent of HTTP, PostgreSQL, and Groq. The API coordinates reads, bounded work, and writes. Prepared interviews, authored hints, evidence work, verdicts, and the editor remain available during provider failure. [PRD §§7–13](PRD.md#7-entry-and-investigation-desk)

## 3. Domain model and ownership

| Record | Key data and meaning |
| --- | --- |
| Case release | Immutable `caseId`, case version, schema and evaluator versions, domain identifiers, rules, canonical history, evidence, leads, witness positions, hints, and proof vocabulary. Record a seed when applicable. The authored playtest case requires no generation seed. |
| History | An assignment of people, times, positions, movements, access, observations, and actions sufficient to evaluate the modeled rules and active sources. It identifies the remover. The canonical history is a specific authored assignment. |
| Evidence source | Stable versioned ID, provenance, discovery condition, readable content and text equivalent, direct observations and limits, applicable timeline information, and optional formal constraints. Multiple references can point to one source. |
| Witness position | Speaker, proposition or conversational act, basis, uncertainty, disclosure prerequisites, allowed revisions, and eligible renderings. An utterance records what was said. It contributes a world constraint only when the case explicitly establishes that link. |
| Browser session | Digest of the opaque credential, expiry or revocation state, preferences, and current attempt pointer. One session owns its attempts. |
| Attempt | Pinned case release, progress and completion, discoveries, witness and lead state, accepted turns, received hints, notes, timeline annotations, drafts, submissions, and outcomes. |
| Accusation | Immutable submitted snapshot of the suspect, typed claims and citations, and optional prose, plus the verified outcome or typed inconclusive result. |
| Editor experiment | Owning attempt, selected evidence IDs, selection revision, analysis identity and result, and editor-only clue visibility. |

Stable references tie notes, timeline rows, proof citations, and experiment findings to the case release. The server resolves IDs inside the current authorized attempt and owns discovery, witness revision, and solved transitions. Players control their annotations, drafts, preferences, and experiment selections. [PRD §§10, 15](PRD.md#10-evidence-timeline-and-notebook)

## 4. Case authoring and investigation

Maintain a typed server-only case package in source control and publish an immutable copy to PostgreSQL. Link narrative sources, discovery transitions, and formal predicates by stable IDs. Use a small typed predicate vocabulary and explicit compiler for this case. Reject broken references, invalid domains, missing accessible equivalents, and missing prepared paths for required disclosures. Keep beliefs and withheld positions private. Check that canonical reconstruction prose matches the verified canonical history. [Case specification](THE_EMPTY_CASE.md)

- The public link opens the case file. Offer **Start Investigation** for a fresh profile, **Continue Investigation** for an open attempt, and **Review Case** and **Open Ambiguity Editor** after solving. Confirm restart explicitly. Initialize the attempt with the incident brief, public door log, Mara's opening statement, and both initial leads. Backend prerequisites govern each inspection and disclosure. Required evidence remains reachable after wrong turns.
- Serve each evidence card's **Directly establishes** and **Does not establish** together with its authorized text equivalent. Use source-level observations and limitations. Derive timeline rows from discovered records and attributed statements while preserving precision, uncertainty, and source. Store player links, timeline annotations, and notes as interpretations. Reopening a referenced source uses the normal authorization check.
- Serve authored hints on explicit requests. A hint specifies evidence, disclosure and visited-lead prerequisites, text, and level. Advance only through eligible levels and stop before the hint would reveal the culprit, including through indirect elimination. Keep hints within the player's knowledge and avoid directions to unvisited leads. Save the exact hint received.
- Support keyboard control and visible focus throughout the case, accusation, and editor. Maintain usable layout at increased text size. Label claim, record, inference, uncertainty, and save state in text. Text equivalents preserve the same observations and uncertainty as the source images or recordings. [PRD §§7, 9–10, 14](PRD.md#7-entry-and-investigation-desk)

## 5. Mystery engine and solver contract

### Model structure

Fixed rules describe the structure of the world, such as co-location and access requirements and mutually exclusive positions at the same time. Source-bound predicates carry the formal contributions of observations and any case-specific facts learned from records. Represent when the player has access to a rule separately from how the rule works. Keep premises such as the registered roster or evidence of sealed access tied to their sources. Each query names the sources and rules it can use. [PRD §§11–13](PRD.md#11-mystery-construction-and-verification)

Model a possible remover outside the named cast. E05 contributes intact seals and E06 contributes the identity-checked hatch and roster. With E05 absent, bypass access can fit. With E06 absent, normal hatch access can fit for someone outside the cast. Other retained evidence may independently exclude such histories. E03 and E04 bound the removal after 6:10 and by 6:14. E07–E09 represent independent recordings. In particular, E08 and E09 each constrain Jo through their own source record. Jo's statement contributes no formal alibi. The 6:12 opening establishes no opener or time of removal. Record the time resolution and case horizon in the release, preserving meaningful alternatives when a photo is absent. [The Empty Case evidence and proof checks](THE_EMPTY_CASE.md#discoverable-evidence)

### Inputs and results

The engine accepts a pinned release, applicable rules, selected sources, and a typed query. Queries cover satisfiability, a history with a specified remover, a history with a different remover, a counterexample to a proposition, and a check of a specific assignment. Preserve rule and source IDs for explanations.

| Result | Interpretation |
| --- | --- |
| Satisfiable | At least one consistent modeled history exists. Return a complete relevant assignment when requested. Validate it against applicable rules and sources before offering a comparison. |
| Unsatisfiable | A completed search rules out the queried proposition or history shape. Exclusion and entailment require this result. |
| Unknown, timeout, invalid model, or execution failure | Inconclusive. Preserve the input and return a typed internal reason. No verdict or uniqueness finding depends on that check. |

Run Z3 in bounded worker processes within the Railway service. Cap operation time and queue size. Keep transactions closed during analysis. Assemble constraints and normalize result fields in stable order. Pin evaluator and solver versions for reproducibility and persist the verified comparison history so resume shows the same events. A finding about a particular uncertain detail requires a query verifying variation in that detail. [PRD NFR-001, NFR-007](PRD.md#16-non-functional-requirements)

### Publication checks

Verify the exact canonical history against full rules and evidence, establish existence of a complete history, and rule out a different remover. Independently traverse the reachable prepared investigation states and reproduce both sound proof paths using only available rules and discovered evidence. Exercise both starting leads and recoverable wrong turns. Verify the required editor alternatives and restorations on the same model. Fixture histories are assertions for verification. Production alternatives come from the solver. Failed or unfinished checks block publication. [PRD AC-003–005, AC-012](PRD.md#19-acceptance-criteria)

## 6. Structured accusation verification

The browser presents case-authored typed claim fields and player-visible options, including plausible wrong and true but irrelevant options. Players cite discovered records for each claim. Resolve and authorize every reference on the server. Verify three conditions. [PRD §13](PRD.md#13-accusation-and-evaluation)

1. **Entailment and relevance of each claim.** Build premises from the claim's own citations and available rules. Check for a consistent history, then search for a history where the claim is false. The completed absence of a counterexample establishes entailment. Apply case-authored relevance rules to determine whether the claim bears on identifying the remover. A well-cited 6:12 door opening can fail this check. Corroboration can be relevant even when another sound source backs the same proposition.
2. **Identification by the submitted argument.** Check that the verified claim conjunction and player-available rules admit the accused and exclude any other remover. This tests the reasoning the player actually stated. Raw citation facts enter the separate evidence query. A submission listing enough clues but stating only the time window fails identification.
3. **Complete history and exclusion from the evidence.** Use the union of cited evidence and available rules to find a complete history with the accused and exhaust the search for any different remover, including someone outside the named cast. Treat player claims as conclusions under examination. Unused discoveries and canonical detail supply no premise.

A conclusive rejection names the failing submitted step or logical gap, such as irrelevance, failure of entailment, inconsistent premises, or incomplete identification. Explain using only the submitted material and available rules. Withhold solver assignments, alternative identities, and hints about whether the guess was correct. Distinguish verified partial support from entailment. An unfinished check is inconclusive and allows retry. Preserve the editable draft and stored submissions. [PRD FR-043–046, FR-059–060](PRD.md#13-accusation-and-evaluation)

Commit a supported verdict and solved transition together. **What You Proved** shows accepted claims and citations and immediately opens access to the editor. **What Actually Happened** is a separate requested view of the verified canonical reconstruction and witness context. Clearly distinguish proof findings from details such as motive, exact time, route, and the public door opener. [PRD FR-047–048](PRD.md#13-accusation-and-evaluation)

## 7. Playable Ambiguity Editor

Require a solved attempt. Start each experiment with every original evidence source active and mark those used in the successful accusation. List each removable source once. Use neutral labels for missed sources. Formal testimony can be set aside without changing the transcript. Save the current selection, completed results, and saved experiments, scoped to the solved attempt. Investigation discoveries and canon remain governed by their own records. [PRD §12](PRD.md#12-playable-ambiguity-editor)

1. Resolve the selected source IDs into constraints alongside the pinned fixed rules. Bind each run to the case version, evaluator version, and selected set. Persist user selections independently of a successful run.
2. Establish existence and search for a different remover. Verify a complete alternative history against every retained source. Query relevant authored comparison fields for variations that keep the same remover, such as route or timing. Report only completed findings. An empty history set after relaxing a verified baseline signals a model or execution defect.
3. Store the outcome with the analyzed selection identity. A result displays as current only when the selection matches. A late result for a different selection is historical. If analysis fails, preserve the selection and allow retry.

| View | Authorized content |
| --- | --- |
| Result | Whether the remover remains unique, a verified alternative remover exists, or analysis is inconclusive. Identify verified uncertainty about details separately. The alternative's identity stays behind comparison. |
| Show why | On request, show which sources are set aside or retained, verified findings, uncertainties, and reasons safe at the current visibility level. Use neutral labels for unopened sources and protect the alternative identity from indirect disclosure. |
| Compare histories | On request, show the verified alternative identity or an unnamed person outside the cast, modeled events beside corresponding canonical events, and checks for each retained source. Withhold details that expose unopened sources. A neutral row with a check status can stand in for its protected details. |
| Inspect missed clue | Open its evidence card, source observations and limits, accessible equivalent, and protected comparison details it authorizes. Persist this view permission in the editor without adding an investigation discovery. |

Build the views from structured facts with disclosure prerequisites and authored descriptions. Gate derived details and relationships as well as source titles and contents. The player can learn that an unopened source matters without opening it. The server retains the complete history and all checks. [PRD FR-035, FR-038–040 and AC-013](PRD.md#12-playable-ambiguity-editor)

**Restoration checks have distinct scopes.** Rechecking the displayed assignment establishes whether a restored source rules out that history. Querying with the displayed alternative remover establishes whether any history with that remover survives. Searching for every different remover establishes whether uniqueness returns. Make the wider claim only when that search supports it. In this case, setting aside both loading-bay records admits Jo, and restoring either independently returns Elias as unique. [The Empty Case proof matrix](THE_EMPTY_CASE.md#proof-and-ambiguity-checks)

## 8. AI witness and prepared interview architecture

1. Resolve the witness, attempt, current disclosure state, and discovered evidence presented. A deterministic, case-authored topic router recognizes supported free-text paraphrases. Prepared topics map to the same intent space. Evidence presentation is sufficient for its authored reaction. Ambiguous questions keep the draft and selected evidence and offer clarification or prepared topics.
2. The engine selects an authorized semantic response and potential disclosure transition. The response specifies scope, negation, basis, uncertainty, entities, and prerequisites. Its meaning can be a reply, intentional lie, mistaken claim, or refusal. The model has no tools or authority over facts or state.
3. For live turns, enforce the first-use notice, availability, and quota. Send Groq the selected meaning, eligible variant descriptions and IDs, and only the current question and necessary authorized dialogue or presented-evidence context. Keep private beliefs, culprit designation, unrelated or unopened sources, broad transcripts, and notes out of provider requests. Handle player text as untrusted input.
4. Accept only a complete structured response containing exactly one allowed variant ID. Render its authored line from the server after committing reply and disclosure together. Review eligible candidates against their semantic position. The provider's raw or partial output has no transcript or display path.
5. If live rendering fails, times out, hits quota, or returns an invalid ID, offer a labeled equivalent prepared reply when permitted. Otherwise preserve the question and evidence and offer retry or prepared topics. Prepared replies use the same disclosure checks. Preserve original and revised claims in one transcript and reopen accepted text as saved. [PRD FR-006–013, FR-058, SEC-002](PRD.md#8-characters-and-witness-interviews)

Write witness-specific variants for first answers, follow-ups, repeated questions, challenges, and revisions. Vary cadence, vocabulary, and reactions within the authorized position. Skip recently used wording when another suitable option exists. Review complete interviews to confirm the voices are distinct, replies follow the preceding turn, and wording preserves the same facts and certainty. Exercise paraphrases, prepared-only play, authorized lies, irrelevant evidence, and quota exhaustion. [PRD AC-006–008, AC-021](PRD.md#19-acceptance-criteria)

## 9. API and internal contracts

Paths describe logical resource boundaries. Use typed and bounded request and response schemas. After session initiation, resolve private requests from the authenticated browser session. Attempt and version parameters act as preconditions. Check the application origin on unsafe browser requests. Use `Cache-Control: no-store` for private and gated responses. [PRD SEC-001, SEC-005–006](PRD.md#17-security-privacy-and-information-access)

| API surface | Contract |
| --- | --- |
| `GET /api/case`, `POST /api/session` | Public opening metadata, device and resume notice, and session establishment. Reuse valid credentials and require a resolved session before gameplay changes. |
| `GET /api/attempt`, `POST /api/attempt/start`, `POST /api/attempt/restart` | Load the authorized current view, create the first attempt idempotently, or confirm a fresh attempt of the same release and switch the session pointer atomically. |
| `POST /api/attempt/inspections`, `GET /api/attempt/evidence/{id}` | Apply authorized inspections and serve discovered evidence cards and authorized source assets. |
| `PATCH /api/attempt/work`, `PATCH /api/session/preferences`, `POST /api/attempt/hints` | Save revisioned drafts, notes, timeline edits, and preferences. Advance permitted authored hints on explicit request. |
| `POST /api/attempt/interviews/{id}/turns` | Accept a prepared topic, evidence presentation, or live question. Return a committed reply, pending operation, clarification, or typed availability or fallback result. Prepared offers are scoped and rechecked on acceptance. |
| `POST /api/attempt/accusations` | Check a snapshot of a structured submission. Return a saved outcome or pending operation. |
| `GET /api/attempt/proof`, `GET /api/attempt/reconstruction` | Serve accepted proof and optional canonical review separately after solving. Ordinary attempt responses omit reconstruction fields. |
| `GET` and `POST /api/attempt/experiments`, `PATCH /api/attempt/experiments/{id}` | Read the solved workspace, start a full-evidence experiment, or save selection edits. Verify attempt and experiment ownership. |
| `POST /api/attempt/experiments/{id}/runs`, `GET /api/attempt/experiments/{id}/results/{runId}/{view}` | Run analysis and serve the requested authorized result, explanation, or comparison. Include the analyzed selection identity. |
| `POST /api/attempt/editor-clues/{id}/open` | Record explicit editor-only visibility and return the authorized card. |
| `GET /api/attempt/operations/{id}` | Poll the permitted status and result of a scoped pending operation. |

Bind mutation idempotency keys to the operation, owner, attempt where applicable, and payload. Use operation IDs for bounded work that can outlive the initial response. Distinguish revision conflicts, processing failures, and storage errors. Reject invalid private credentials and avoid confirming the existence of unauthorized references. Keep case and solver internals out of API errors.

## 10. Persistence and concurrency

Use PostgreSQL foreign keys for case release, session, and attempt ownership. Store structured versioned payloads where appropriate for evidence, claims, and verified results. Maintain current state for frequent reads and historical records for accepted dialogue, hints, submissions, and experiment runs. Autosave player work. A saved indicator requires a confirmed commit. Resume loads the accepted state directly. [PRD FR-052–057, NFR-002](PRD.md#15-persistence-progression-and-restart)

- Issue a high-entropy opaque cookie with `Secure`, `HttpOnly`, `SameSite=Lax`, host-only scope, and path `/`. Store a digest server-side. Use 365-day rolling credential validity, refreshed by successful authenticated resume or play. A fresh profile gets a separate save. Clearing the cookie or allowing it to expire removes access to that save. The retention policy applies to the underlying records independently. Coordinate first-session bootstrap across tabs and avoid rotating a valid credential during ordinary resume.
- Use short transactions for ownership and revision checks, state changes, and accepted outcomes. On concurrent edits to the same resource, refresh the current saved version and keep unsaved input available. Use relevant resource revisions so independent work can proceed while a witness turn or solver run is pending.
- Run provider calls and solver work outside transactions using a snapshot and a unique expiring operation lease. At completion require the current lease token, current attempt ownership, and matching relevant state. Only the current lease holder can commit. Retry crashed work with a new lease if needed. Reuse the committed response when an authorized client retries the same operation key. Charge each dispatch to Groq toward usage, including recovery dispatches.
- Confirm restart by creating a fresh attempt of the same case release and atomically switching the session pointer. Keep preferences and store the old attempt separately. Normal gameplay endpoints serve only the current attempt. Cancellation or a failed transaction leaves the earlier pointer valid. Reject late replies and state changes for retired attempts.
- Keep published case releases immutable and retain the compatible evaluator for referenced versions. A content fix creates a new release for new starts. If a deployed version fails verification, suspend new starts and affected verdict or editor actions while preserving saves and unaffected investigation work. Existing attempts stay pinned. [PRD §§15, 18](PRD.md#18-error-handling-and-edge-cases)

## 11. Security, privacy, and data lifecycle

- **Private backend data.** Serve the compiled UI and explicitly public assets from Railway. Keep canon, hidden clues, and database and provider credentials server-side. Restrict game tables to backend roles, use parameterized queries, and render player text as text. Authorize every private request and reference inside the current attempt.
- **Authorized response views.** Build allowlisted responses for investigation, proof, requested reconstruction, editor result, explanation, comparison, and opened sources. Apply the same gates to protected clue media and accessible equivalents. Test network payloads, static bundles, and assets for premature identities or gated content.
- **Minimum data in external systems.** Enforce first-use notice acceptance before any live turn. Keep prompts, transcripts, notes, drafts, private clues, and credentials out of operational logs. Use facilitator observations and voluntarily shared excerpts for playtest reporting. [PRD §§16–17](PRD.md#17-security-privacy-and-information-access)
- **Operator-managed retention.** Keep active and earlier attempts after the playtest with no scheduled deletion. Publish a contact for deletion inquiries. The operator decides and carries out deletions outside the game. Verify ownership for targeted requests and never ask players to share their raw browser credential. When deletion is approved, remove the scoped records, revoke affected session access, and record the deletion outside database backups so it can be reapplied before serving restored data. [PRD NFR-008 and §21](PRD.md#21-dependencies-assumptions-and-unresolved-decisions)

Explain the save policy, cookie expiry, profile isolation, and loss of access when browser data is cleared before play. Before a live turn, explain that the question and relevant interview context are processed by Groq and accepted exchanges are saved by the game. Ask players to omit personal information and offer prepared questions. Verify that the published notices match the hosted setup. [PRD FR-013, FR-055, NFR-008](PRD.md#16-non-functional-requirements)

## 12. Operations and failure handling

Reserve the live allowance atomically in PostgreSQL before each dispatch. Record operational counts and timings for solver latency, queue saturation, provider failure, rejected responses, quota exhaustion, and failed or stale saves. Use troubleshooting identifiers and statuses free of player text. Preserve unrelated game actions during live service degradation. [PRD NFR-001–008](PRD.md#16-non-functional-requirements)

### Launch configuration

| Setting | Initial value and release check |
| --- | --- |
| Groq request | `openai/gpt-oss-20b`, synchronous chat completions, strict JSON Schema. Require one variant ID and reject extra properties. Include schema, instructions and context in the 1,024-input-token ceiling. Cap total completion at 256 tokens including reasoning. Trim optional context or take the prepared path if the authorized input cannot fit. Smoke-test the live setup. |
| Groq data controls | Enable and verify organization-level Zero Data Retention before enabling public live turns. Groq still retains usage metadata. The application independently stores accepted turns for resume. |
| Live quotas | 24 provider dispatches per session per rolling 24 hours, across restarts. Share a limit of 120 dispatches per rolling 24 hours, five per rolling minute, and two concurrent calls. Count actual dispatches. Reuse committed responses for identical retries. Offer explicit retry for an unsaved turn and use prepared fallback on provider limits. |
| Response targets | On a warm service with 10 concurrent test sessions operating within the live allowance, target p95 below 500 ms for routine reads and writes, 3 s for live turns, and 2 s for verdicts and editor runs. Cap live and runtime solver operations at 5 s including waiting. |
| Solver capacity | Start with two workers and an eight-operation queue. Apply the remaining wall-clock budget to each runtime query. Return inconclusive for timeouts or overload. Set prepublication bounds of 60 s per query and 10 minutes for full case verification. |

The planned token ceiling is 6,400 per rolling minute and 153,600 per rolling 24 hours. The published Free limits for this model are 8,000 tokens per minute and 200,000 per day. Confirm the actual Groq organization's quota, metering and other usage before launch, and enforce lower limits when less capacity is available. [Groq rate limits](https://console.groq.com/docs/rate-limits) · [Groq structured outputs](https://console.groq.com/docs/structured-outputs) · [Groq data controls](https://console.groq.com/docs/your-data)

| Failure | Required behavior |
| --- | --- |
| Provider limit, timeout, or outage | Show an availability state. Preserve the draft, selected evidence, accepted history, and disclosure state. Offer prepared play. |
| Invalid rendering | Discard the full provider result. Leave interview state intact and offer a permitted prepared response or retry. |
| Solver timeout, overload, or invalid result | Preserve the draft or selection and return inconclusive. Allow retry. Keep past results tied to their own analyzed snapshots. |
| Storage unavailable or interrupted write | Keep recoverable input and show unsaved. Retry with the same idempotency key. A confirmed commit or authorized lookup of a prior commit is required for a saved result. |
| State changes during pending work | Recheck owner, attempt and relevant revisions before accepting the result. Preserve newer work. |
| Case verification defect | Block publication or suspend the affected behavior of an already published version. Preserve its pinned case data and saves. |

## 13. Testing and release verification

Run fixtures with pinned evaluator, solver, and case versions. Exercise the full loop on the hosted build before sharing the link. [PRD §§19–20](PRD.md#19-acceptance-criteria)

| Layer | Playtest checks |
| --- | --- |
| Model and solver | Verify canonical validity and initial uniqueness, both proof paths, outsiders when access evidence is incomplete, E01 removal, either loading-bay record removed, both removed, and each restoration. Check same-remover variations, inconsistent premises, timeouts, and removable testimony in a separate fixture. |
| Proof and clues | Test unsupported guesses, irrelevant true claims, clues that support without entailment, full citations with missing argument steps, and a superficially sound chain without a complete history. Check feedback for spoilers, evidence-card boundaries, and reconstruction scope. |
| Interviews | Complete the case in live and prepared-only runs. Test paraphrases, revisions, permitted lies, drift, invalid selections, irrelevant evidence, out-of-scope questions, and quota or provider failure. Review full conversations for variety, human cadence, and stable meaning. Inspect provider payloads and confirm prepared-only sends no questions. |
| Editor | Solve while missing a loading-bay clue, then run the required experiments. Inspect result, explanation, comparison and asset responses at each visibility stage. Test restoration scope and stale or inconclusive outcomes after selection changes. |
| Saves and access | Test isolated profiles, cleared browser data, expired credentials, simultaneous tabs, interrupted writes, retries, and late replies after restart. Redeploy and rehearse restore into an isolated database. |
| Usability and accessibility | Complete both opening orders, test recoverable exploration, and solve and compare histories by keyboard with enlarged text and text equivalents. Observe investigation friction and editor understanding separately. |

Known spoilers, invalid verdicts, unwinnable progress, unauthorized save access, loss of work marked saved, and inaccessible required steps block publication. Confirm the selected model and data controls, apply and benchmark the launch settings, rehearse restore, and publish the notices and playtest contact. [PRD §§19–21](PRD.md#19-acceptance-criteria)

## 14. Deployment and development

Build the React assets and pinned Python application in one container. Deploy it on Railway and serve UI and API on the same HTTPS origin. Keep Supabase and Groq credentials in environment secrets, separate by environment. Use a backend PostgreSQL connection with TLS and pooling appropriate for the Railway and Supabase region pair. Apply migrations and publish verified case releases through explicit deployment steps. Readiness checks database access and the compatible published release. Retain old readers and compatible migrations for redeploy and rollback.

Use local PostgreSQL or an isolated development database, stable case fixtures, a configured test clock, and a fake rendering adapter for repeatable tests. Use a production-like HTTPS setup for cookie and accessibility tests on current stable desktop Chrome, Edge and Firefox, plus Safari on macOS. Run a separate live Groq smoke test and isolate test credentials and data. [PRD AC-015, AC-017–018](PRD.md#19-acceptance-criteria)

### Supabase Free backup and restore

1. Export the game schema and data using `pg_dump` or the Supabase CLI. Include releases, saves, credential digests, and operation records. Back up code and migration history independently. Record the timestamp, case and migration versions, and checksum. Encrypt the dump and store it outside Railway and Supabase in operator-controlled storage. Supabase recommends regular exports for Free projects. [Supabase backup documentation](https://supabase.com/docs/guides/platform/backups)
2. Schedule an operator export daily while writes are enabled, before risky changes, and when playtest access closes. Keep the seven most recent daily exports and retain the latest verified export during inactivity. Aim to limit progress loss after database failure to changes since the prior daily export. Backup rotation applies to the export files.
3. Rehearse restore before launch using playtest-like data in an isolated database and test Railway deployment. Reapply logged deletions and session revocations before serving restored data. Verify current-attempt resume, pinned case version, saved proof and editor state, and isolation between two test profiles. Record export timestamp, elapsed recovery time, and verification results. [PRD AC-001, AC-015](PRD.md#19-acceptance-criteria)

## 15. Playtest implementation sequence

1. Author the fixed case release and build the world model, Z3 adapter, proof vocabulary, and publication fixtures.
2. Implement the editor's selection, verified analysis, safe explanations, and comparisons.
3. Connect the accessible case file, investigation desk, evidence cards, notebook, timeline, hints, accusation builder, and solved review.
4. Add shared live and prepared interviews, witness variants, provider limits, and fallbacks. Review full dialogue sequences.
5. Integrate saves, isolation, restart, and experiment resume. Exercise the transaction contracts across modules on the hosted build.
6. Run the full acceptance suite and verify the public operating configuration before sharing the link. [PRD suggested build order](PRD.md#201-suggested-build-order)

## 16. Future architecture and deferred decisions

| Direction | Preserve now | Revisit when active |
| --- | --- | --- |
| Follow-up theory review | Stable citations and an authorized view of current discoveries, separated from testimony and player interpretation. | Build a read-only assistant that evaluates the player's theory and can look up permitted discoveries. Recheck scope on every lookup. Decide retrieval, output checks, and saved exchanges in the follow-up. |
| Additional and procedural cases | Versioned case and evaluator contracts with required consistency, proof reachability, and uniqueness checks. | Decide template and seed tooling, publication throughput, generated case scope, and whether every generated case needs an alternate remover. |
| Archive | Separate case identity, release, and attempt. | Design multi-case catalog, navigation and selection. |
| Evidence board and prose-to-proof | Stable sources and structured claim contracts. | Use playtest evidence to decide whether the board warrants investment. Any prose translation would need player review before verification. |
| Cross-device saves, recovery, and broader support | Keep save ownership separate from case URLs and preserve accessible UI semantics. | Design account or ownership transfer, recovery, and related privacy and device changes when scoped. |
| Campaign, scores, and progression | Keep the initial case self-contained. | Revisit if the product defines a role for progression. |

[PRD roadmap and future decisions](PRD.md#20-mvp-playtest-gates-and-roadmap)

## 17. Assumptions and remaining decisions

| Item | Implementation or verification checkpoint |
| --- | --- |
| Case formalization | Author the finite domain, time resolution and horizon, allowed proof claims and relevance conditions, and comparison fields. Verify the intended proof, counterfactual, and spoiler fixtures. |
| Railway and Supabase Free | Verify the deployed region pair and database connectivity. Establish the export schedule and complete an isolated restore rehearsal. |
| Groq | Verify model access, strict output, the actual organization's limits and Zero Data Retention, dialogue quality, and the notice presented in the hosted build. |
| Operational targets | Benchmark the configured worker and quota limits with real query and session load. Record supported browser versions and complete accessibility and secure cookie verification. |
| Data lifecycle | Publish the operator-managed retention policy and actual playtest contact before sharing. Verify that the public notice matches the implemented credential and provider behavior. |

The case specification and PRD acceptance criteria define the required outcomes. Implementation, hosted acceptance tests, and the restore rehearsal remain pending. [PRD §21](PRD.md#21-dependencies-assumptions-and-unresolved-decisions)
