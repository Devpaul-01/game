# Archive of Small Alibis: Product Requirements Document

**First milestone:** One-case public playtest for desktop and laptop browsers.

**Sources:** [Confirmed discovery decisions](PRODUCT_DISCOVERY.md) and [The Empty Case construction spec](THE_EMPTY_CASE.md). This is the product handoff, not a technical architecture or a claim that the game has been implemented or verified. The acceptance criteria contain case spoilers and are for the team, not for players.

**Scope labels:** **Playtest** requirements apply before sharing the first public link. **Follow-up** requirements apply to the theory-review assistant round. **Roadmap** items describe the product direction without committing delivery. Unresolved decisions are listed in section 21.

## 1. Product Overview

*Archive of Small Alibis* is a single-player 2D detective game. Players examine evidence, question witnesses, build a timeline, and submit an accusation they can support. After solving a case, they can set aside evidence in the **Playable Ambiguity Editor** to see what can still be proved.

The deterministic engine owns what happened and what the evidence establishes. AI makes authorized witness dialogue feel natural. It does not establish facts, judge accusations, or invent alternative histories. The player does the detective work.

The first playtest is **The Empty Case**: a loaned miniature disappears at a small museum. Three staff members are plausible suspects. Players can reason from what the records actually show, who could reach the display, and when, without specialist knowledge.

## 2. Vision and Objectives

- **Reward proof, not guessing.** A player who names the correct suspect still has to show why another culprit does not fit. More than one sound evidence path can succeed.
- **Make witnesses worth questioning.** A witness may lie, misremember, hedge, or revise an account when challenged. The player can distinguish what was said from what the evidence proves.
- **Make evidence removal a second playable question.** Solving establishes who did it. The editor lets the player discover which evidence made that conclusion possible and which sources independently support it.
- **Test the whole loop in a small case.** Target 20 to 30 minutes for a first supported accusation, excluding the optional editor. Use observed play to learn where the reasoning or interface breaks down, not to impose a timer.

The playtest is not a public launch of a case library. It does not need a campaign, procedural case browsing, multiplayer, 3D traversal, or a general-purpose chatbot.

## 3. Target Players and Use Cases

The target audience is a **hypothesis to validate**: people who enjoy short mysteries, logic puzzles, or evidence-based narrative games. A public LinkedIn link is the first distribution channel, not a requirement that players have a LinkedIn account or that LinkedIn users represent the eventual audience.

| Player or facilitator | Use case |
| --- | --- |
| First-time detective | Start without an account, follow either initial lead, and learn the difference between a record and a witness's interpretation. |
| Returning player | Resume an unfinished investigation in the same browser profile, with their evidence, interview state, notes, and draft intact. |
| Player who prefers not to type or use live AI | Complete the same case and test the same evidence using prepared questions and text equivalents. |
| Player who has solved the case | Inspect what they proved, optionally read the reconstruction, and change the active evidence to test an alternative. |
| Facilitator | Observe where someone gets stuck and assess their understanding without default session recording or access to a copied transcript feed. |

## 4. Core Gameplay Loop

**Follow a lead → inspect a source or question a witness → compare what the sources establish → decide what to investigate next → submit evidence-backed claims.** Players can revisit leads, keep optional notes, request a hint, and revise a draft without losing progress. After a supported accusation, a separate loop begins: **set evidence aside → run the experiment → compare results → restore or remove other clues**. The experiment never rewrites the solved case.

## 5. Player Journey

| Stage | What happens |
| --- | --- |
| Arrive | One shared public URL opens the case file. A fresh browser profile can start; a returning profile can resume or review its own attempt. The file explains desktop/laptop focus and the same-browser save limit. |
| Open the file | The player gets the incident brief, the 6:12 public door log, and the attendant's claim. The game does not flag the discrepancy. Interviewing the attendant and inspecting the entrance are both immediately available. |
| Investigate | Evidence, earlier statements, notes, and sourced timeline entries stay within reach. The player chooses what to inspect, whom to question, and which evidence to show. Live and prepared questions share one interview. |
| Ask for help | Hints are optional and escalate only on request. They use information already available to the player. The separate theory-review assistant is not in this round. |
| Accuse | Select a suspect and connect discovered evidence to structured claims. A rejected or inconclusive submission leaves the investigation and draft open. |
| Solve | **What You Proved** shows the successful claims and supporting clues. **What Actually Happened** is an optional reconstruction. The editor is available immediately without reading it. |
| Experiment or return | Begin with the full evidence set, run comparisons, and resume saved work later. A confirmed restart creates a clean attempt of the same case; it does not overwrite the earlier attempt or carry its progress forward. |

## 6. Feature Catalogue

| Feature | Milestone | Requirements |
| --- | --- | --- |
| Public case file and investigation desk | Playtest | FR-001 through FR-005 |
| Free-text and prepared witness interviews | Playtest | FR-006 through FR-013 |
| Authored progressive hints | Playtest | FR-014 through FR-016 |
| AI theory-review assistant | Follow-up | FR-017 through FR-019 |
| Evidence, timeline, and linked notebook | Playtest | FR-020 through FR-026 |
| Fixed case and deterministic mystery verification | Playtest; procedural variety is roadmap | FR-027 through FR-033 |
| Playable Ambiguity Editor | Playtest | FR-034 through FR-041 |
| Structured accusation and solved-case review | Playtest | FR-042 through FR-048 |
| 2D experience and accessibility | Playtest | FR-049 through FR-051 and NFR-004 |
| Persistence, resume, and restart | Playtest | FR-052 through FR-057 and NFR-002 |

## 7. Entry and Investigation Desk

- **FR-001 — Public access.** Anyone with the shared playtest link can play on a supported desktop or laptop browser, including people who receive a reshared link. Do not require individual invites, accounts, or LinkedIn sign-in. The link opens the game, not a specific save.
- **FR-002 — One case file.** Show **Start Investigation** for a new player, **Continue Investigation** for an active attempt, and **Review Case** plus **Open Ambiguity Editor** for a solved attempt. Reopening must not reset the current case. A multi-case archive is not needed.
- **FR-003 — Opening choice.** Start *The Empty Case* with the incident brief, the 6:12 public door entry, and the attendant's claim. Make the attendant interview and the entrance inspection available in either order. Do not announce the conflict or imply the attendant is guilty.
- **FR-004 — Lead-first workspace.** Players can follow an available lead, inspect a source, pull up a prior statement, and present discovered evidence without losing their place in the interview. The notebook and timeline stay easy to reach. A freeform canvas is not required.
- **FR-005 — Recoverable investigation.** A wrong turn, unsuccessful challenge, or earlier failed accusation cannot permanently remove access to evidence needed for a sound proof. The case is solvable without facilitator help, hints, a specific phrase, or live AI. Individual discoveries can still have case-defined prerequisites.

## 8. Characters and Witness Interviews

- **FR-006 — Distinct witnesses.** Mara Vale, Elias Reed, and Jo Bell are interviewable. Each has a case-authored persona, knowledge, beliefs, motives, and permitted positions. The engine determines what each witness may disclose in the current attempt. Neither the player nor Groq can invent a new suspect, clue, or event.
- **FR-007 — Natural live replies.** Use Groq to express authorized positions in character, including hesitations, irritation, uncertainty, or evasiveness where appropriate. The AI may vary wording, not the factual position or its degree of certainty. An intentional lie, honest mistake, and refusal are distinct case states or permitted responses; do not label an allowed lie as such during play.
- **FR-008 — Stable and catchable claims.** An authorized factual position stays stable until a case-defined condition permits a revision. Every false factual position can be disproved by reachable evidence or an admission. Players are not required to prove the witness intended to mislead or to catch every lie. Difficulty comes from finding and combining evidence, not from arbitrary new falsehoods.
- **FR-009 — Evidence challenges.** Presenting discovered evidence is sufficient to get a permitted reaction; follow-up discussion is optional. A relevant clue can unlock a revision, but a reaction does not establish guilt or confirm the player's interpretation. Unrelated evidence does not unlock a disclosure.
- **FR-010 — Shared transcript.** Live and prepared modes use the same disclosure rules, interview history, and notebook. Preserve the original and revised claims with speaker and interview order. Switching mode or revisiting an interview does not reset disclosures or give extra access.
- **FR-011 — Prepared path.** Offer prepared questions by choice before any live message and as a fallback. Use broad topics, allow discovered evidence to be shown, and do not highlight which choice unlocks a fact. Cover all essential disclosures without replicating every live exchange.
- **FR-012 — Verify before display.** Do not display, save to the interview, or apply a disclosure change based on an unverified live reply. Offer a labeled prepared reply when it answers the same question under the same rules. Otherwise keep the question and selected evidence, and offer **Retry** or **Continue with prepared questions** where applicable. An authorized lie is not a validation failure.
- **FR-013 — First-use notice and live availability.** Before the first live message, explain that live questions are processed by AI and accepted exchanges are saved for resume. Ask the player to omit personal information and offer prepared questions. If live replies are unavailable or at their usage limit, keep the same interview and draft usable through prepared questions; do not portray the limit or outage as a witness refusing to answer.

## 9. Hints and AI Investigation Assistant

### Playtest: authored hints

- **FR-014 — Opt-in and evidence-gated.** Hints are case-authored and available on request. They may use only already collected evidence, disclosed statements, and visible case facts. They cannot point to an unvisited lead, even if it appears in the case file. Hints work with live AI disabled.
- **FR-015 — Progressive help.** Draw attention to a detail first, suggest a comparison next, and explain a supported intermediate deduction only on a further explicit request. No hint may name the culprit or identify them indirectly, such as by eliminating the last viable alternative. Stop if no stronger permitted hint remains.
- **FR-016 — Preserve agency and history.** Never show a stronger hint automatically, penalize its use, or require it for completion. Save which hints the player received and the content they saw.

### Follow-up: theory-review assistant

- **FR-017 — Review, not invention.** The player supplies a theory. The assistant identifies support, conflicts, and unsupported assumptions. It does not propose a new theory, nominate a different suspect, decide the verdict, or write the accusation on the player's behalf.
- **FR-018 — Cite the discovered case file.** The assistant may check other evidence the player has already found, not just the clues attached to the theory. It names the sources it uses, distinguishes them from the player's citations, and treats a witness claim or player note as such. It does not change the player's argument or reveal an undiscovered fact.
- **FR-019 — Scoped retrieval.** Supply the player's theory and relevant discovered material upfront. If more is needed, allow narrow read-only lookup of evidence already discovered in that player's current attempt. The backend enforces this boundary on every lookup. There is no access to unrestricted case records, the solution, a general database query, or a tool that performs an accusation or changes state.

## 10. Evidence, Timeline, and Notebook

- **FR-020 — Traceable records.** Evidence in a case version has a stable ID, source, player-readable content, discovery condition, and any applicable time, uncertainty, or formal meaning. Notes, repeated references, and assistant commentary are not additional corroborating sources.
- **FR-021 — Discover and inspect.** During investigation, show only permitted information. Players can reopen discovered evidence, link it to a note, show it to a witness, and cite it in an accusation. Information presented before discovery must not disclose the hidden content of the source.
- **FR-022 — Separate fact from claim.** A statement establishes that a witness said something, not necessarily that it happened. Only a claim explicitly supported and formalized by the case contributes a corresponding constraint. Show whether an item is a record, witness claim, or player inference; do not promote a revised statement to fact by default.
- **FR-023 — File sourced times automatically.** The timeline shows times from discovered records and disclosed testimony, with sources and certainty. Keep approximate times approximate and differing accounts separate. Do not infer who was there or when the removal happened merely because an event appears on the timeline.
- **FR-024 — Let the player reconstruct.** Players can add timeline annotations or connections and revisit the source. These are interpretations, not truth changes or automatically verified deductions.
- **FR-025 — Linked notebook.** Players can keep notes, theories, and unresolved questions, link discovered clues and witness statements, and reopen the original sources. Keep both versions of a revised account; the notebook does not grade a hunch or turn it into evidence.
- **FR-026 — Optional working theory.** A player who did not use the notebook can still accuse. A note or a player-authored timeline is never a prerequisite for a verdict.

## 11. Mystery Construction and Verification

- **FR-027 — Fixed, versioned first case.** Use the premise, characters, geography, evidence, and disclosure rules in [The Empty Case](THE_EMPTY_CASE.md). Preserve the case ID and version and any seed used. Every tester encounters the same authored case. An existing attempt must not silently switch to a different version or regenerate its content.
- **FR-028 — Engine-owned histories.** The engine instantiates and checks the authored case against explicit constraints on times, routes, access, positions, observations, and actions. It holds the canonical history, derives or verifies the formal evidence, and finds alternative histories. AI cannot originate or revise case truth. Critical narrative facts must match their formal meaning; templates are acceptable where variation adds little.
- **FR-029 — Keep knowledge layers separate.** Maintain the distinction between the canonical history, what a witness knows or believes, what a witness is permitted to say, what the player has discovered, and what the player infers. For example, a badge record is not proof of the badge holder's presence unless the case establishes that connection. The suspect list alone does not rule out other people.
- **FR-030 — Baseline validity.** Before opening a case to players, verify that the canonical history is consistent with the rules and full evidence, that at least one valid history exists, and that no valid history assigns a different culprit. Multiple histories with the same culprit are allowed. A failed check, timeout, or lack of a valid history is not a uniqueness result.
- **FR-031 — Visible path to proof.** Verify that a player can discover enough admissible evidence and relevant rules to close the case without knowing the canonical history, requesting a hint, or guessing an exact prompt. *The Empty Case* must support either loading-bay record as independent proof of the same alibi. The case must not force a single sequence of lead visits.
- **FR-032 — Meaningful first experiment.** Verify that removing both independent loading-bay records, while keeping the other evidence, allows a different culprit in a complete valid history. Removing only one record does not change the possible culprit. Restoring either rules out the alternative. The original history and constraints do not change.
- **FR-033 — Roadmap: verified procedural variety.** When procedural cases enter scope, build from versioned templates and reproducible inputs, verify the same consistency, culprit uniqueness, and discoverability conditions before publication, and reject unverified cases. AI may render validated material, not select the culprit or replace verification. A generator and whether every future case must offer a different-culprit experiment are not committed for the first playtest.

## 12. Playable Ambiguity Editor

- **FR-034 — Post-case access.** Unlock the editor only after a supported accusation in that attempt. Reach it directly from the solved screen or case file, without reading the canonical reconstruction or submitting another accusation.
- **FR-035 — Full evidence baseline.** Start new experiments with all original evidence active. Mark the clues used in the player's accusation. Mark evidence missed during the investigation with a neutral label that does not reveal its contents; reveal those contents only on request. Opening the editor does not turn missed clues into discoveries in the investigation.
- **FR-036 — Set aside and restore.** Let the player remove several independent evidence sources at once and restore them individually. Testimony can be set aside if it contributes a formal constraint. Its interview record remains intact. Fixed case rules, player notes, and duplicate references to the same source are not independent removable clues.
- **FR-037 — Analyze retained evidence.** Evaluate the proposed evidence set against unchanged world rules. Do not reuse a conclusion that depended on a removed source as if it were still a premise. Confirm that each offered alternative satisfies all retained evidence. Never mutate the original case, blame a new person by changing canon, or accept an alternative invented by AI.
- **FR-038 — Explain the kind of result.** Clearly distinguish a still-unique culprit from a verified additional possible culprit and from an inconclusive analysis. When different histories keep the same culprit, distinguish the uncertain details from culprit uncertainty. Do not claim all details are fixed just because the culprit is unique, or report a timeout as evidence that nothing changed.
- **FR-039 — Compare histories on demand.** The initial result can say another culprit fits but does not name them. **Compare histories** reveals a verified alternative and shows how its timeline, access, or other relevant events differ from the canonical history. Label what happened separately from what could have happened.
- **FR-040 — Explanations on demand.** Offer **Show why** after the result. Use the retained evidence to explain why the conclusion held or changed. Do not auto-open missed clues or reveal an alternative identity through the summary before the player selects **Compare histories**.
- **FR-041 — Preserve experiments.** Keep the active evidence selection and completed result on resume. A result applies only to the selection analyzed; changing the selection cannot present a previous result as current. Saved experiments remain separate from the solved case and its investigation transcript.

## 13. Accusation and Evaluation

- **FR-042 — Structured submission.** Let the player choose a suspect, then build each claim by selecting a claim type and filling its fields. For example, a location claim asks who was where and during what time window. The player links one or more discovered clues to each claim. A prose explanation is optional and does not count as proof. No prior notebook entry or exhaustive reconstruction is required.
- **FR-043 — Verify each claim.** Check whether the cited clues and case rules available to the player support each claim. Check that the submitted evidence can describe a consistent history. Claims are conclusions to test, not premises the player can add. Never rely on undiscovered evidence to rescue a submission.
- **FR-044 — Close only on proof.** A supported accusation requires at least one consistent history with the accused as culprit and no consistent history with another culprit under the same evidence and rules. Accept any sound argument the case supports, not a preset clue list. AI does not decide or revise the verdict.
- **FR-045 — Non-spoiling feedback.** When support is missing, explain a specific gap using only the submitted material and available case rules. Do not confirm or deny a guess or name an alternative suspect. Report an unfinished or failed engine check as inconclusive, not incorrect.
- **FR-046 — Revise freely.** Keep the draft and investigation open after an unsuccessful submission. Let players revise and resubmit without a penalty or attempt limit. Persist attempts and outcomes; do not reset the case or disclose the answer.
- **FR-047 — What You Proved.** Show the claims established by the successful submission and the clues that support them. Offer the Ambiguity Editor immediately from this screen.
- **FR-048 — What Actually Happened.** Offer the verified canonical reconstruction separately, as an optional review. Explain the incident, the relevant timeline and character roles, and which material statements were misleading or mistaken. Do not imply that the player's proof established every detail of the canonical sequence, precise route, or motive.

## 14. UI, UX, and Accessibility

- **FR-049 — 2D desktop-first presentation.** Make the game feel like opening and working through a case file. Prioritize legible evidence, narrative character, and comparison over decorative complexity. The layout supports consulting evidence alongside an interview and comparing histories after solving. This does not require a 3D scene, bespoke animation for every action, or a freeform board.
- **FR-050 — User-facing distinctions.** Use text labels as well as visual styling for evidence, reported claims, player notes, and uncertainty. Make the current mode and state clear: live versus prepared, unsolved versus solved, original versus alternative, and saved versus unsaved. Never rely on unusual wording or color to tell which witness is lying.
- **FR-051 — Equivalent evidence and controls.** All required flows, including attaching clues and comparing histories, work by keyboard. Enlarged text does not hide essential controls. Give case-relevant images and recordings text equivalents with the same observable facts and uncertainty, without supplying an inference. The 6:10 visitor-photo description says the miniature is visible, not what that implies about the removal window.

## 15. Persistence, Progression, and Restart

- **FR-052 — Durable case state.** Managed PostgreSQL is the definitive store for the first hosted build. Retain the exact case version, evidence, canonical history, solution, case rules, and seed if applicable. Keeping them in storage does not make them available to a player or model without authorization.
- **FR-053 — Save all supported player state.** Persist active attempt, discoveries, accepted interview replies and disclosure state, timeline edits, linked notes and working theories, received hints, drafts, accusation attempts and outcomes, completion, supported settings, and current and saved editor experiments and results. For the follow-up assistant, persist accepted exchanges as part of the same isolation rules. Do not require an AI reply to be generated again to reopen accepted content.
- **FR-054 — Save during play.** Preserve work as play progresses instead of relying only on a manual checkpoint. Do not report a change as saved until it is durable. If a write fails, keep recoverable input and allow a retry without creating duplicate replies or applying only part of a disclosure. Pending model output that has not been accepted is not an interview record.
- **FR-055 — Same-browser resume.** Reopening the public link in the original browser profile resumes that player's current attempt while access is intact. In a different profile the link does not recover or transfer that save. Explain before play that clearing browser data can leave the save inaccessible. Cross-device resume and recovery are out of scope.
- **FR-056 — Confirmed restart.** Allow restart before a case is solved. Explain that progress will not carry into a new attempt. On confirmation, start the same case version at its normal opening, with no prior discoveries, dialogue, disclosures, notes, timeline edits, hints, or accusations carried over. A canceled or failed restart leaves the current attempt intact. Late replies from an earlier attempt cannot affect the current one.
- **FR-057 — One current attempt.** Keep the prior attempt separately saved after restart, subject to the retention policy. The first playtest has no attempt picker and does not allow resuming an earlier attempt. Preserve supported player settings across restart. Progression is opening, investigating, solving, and optional experimentation; no scores, timed ranking, or campaign unlocks are needed for the playtest.

## 16. Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-001 | **Correct and bounded analysis.** Case verification, accusation checks, and editor runs have bounded execution. Distinguish a consistent verified result from invalid, failed, or timed-out analysis. Do not publish a case on an unverified uniqueness result. |
| NFR-002 | **Durability.** Saved changes survive reopening and a game redeploy. Verify a backup can be restored. Interrupted requests and retries cannot duplicate player-visible effects, partially apply a disclosure, or mix attempts. |
| NFR-003 | **Usable under AI failure.** AI-dependent actions must not block evidence, notes, timelines, verdicts, or editor use. Show pending or unavailable states rather than silently replacing a response. Completing the case with live replies disabled is a release test. |
| NFR-004 | **Accessible required paths.** Test keyboard-only operation with visible focus, readable text including enlarged text, non-color-only labels, and equivalent clue text. No use of live dialogue, vision, audio, or drag-and-drop is required to complete the case. |
| NFR-005 | **Bounded AI usage.** Limit live Groq replies without blocking public game access or prepared play. The exact budget, reset window, and performance targets must be chosen before sharing the playtest link. |
| NFR-006 | **Operational visibility without transcript reporting.** Distinguish provider failure, unverified output, timeouts, quota exhaustion, and save failures for troubleshooting. Track operational counts and timings without automatically copying raw transcripts or session recordings into playtest reporting. |
| NFR-007 | **Reproducible verification.** Before sharing the link, the team can run the expected proof and ambiguity scenarios against the same case and rules version the players receive. |
| NFR-008 | **Clear data lifecycle.** Before public access, document and communicate save retention and deletion arrangements, and verify that the AI processing notice is accurate for the selected Groq setup. Do not promise indefinite retention or unsupported save recovery. |

## 17. Security, Privacy, and Information Access

- **SEC-001 — Server-enforced boundaries.** The backend checks the attempt, player access, and case state before giving out records, changing state, or accepting an evidence reference. The browser uses the game backend, not direct access to the database or model provider. Prompts and hidden buttons are not authorization checks.
- **SEC-002 — Partial witness context, no tools.** For each live turn the backend supplies Groq with the witness persona, relevant recent dialogue, the presented evidence, and the positions and disclosures allowed on that turn. Do not send the full case, a culprit designation, undiscovered evidence unrelated to an authorized disclosure, or future gated positions. Give the playtest witness model no tools or authority to change disclosure state.
- **SEC-003 — Read-only assistant scope.** In the follow-up, the theory assistant sees relevant discovered material and can ask for other permitted discoveries under FR-019. Recheck scope on every lookup. It cannot access another attempt's records, the hidden solution, a tool that runs arbitrary solver queries, or game-state mutations.
- **SEC-004 — Verify inputs and outputs.** Treat submitted text and generated replies as untrusted. Neither can add evidence, override permissions, bypass a disclosure trigger, or amend canon. An unsupported factual reply must be withheld in full, including any unverified partial text, before it reaches the player or game save.
- **SEC-005 — Gate spoilers.** Before a supported accusation, expose only discovered material and permitted disclosures; the browser must not receive the canonical solution. After solving, honor the distinction between the proof, requested reconstruction, and requested comparison or missed evidence. Do not send unrevealed content as unused fields merely to hide it visually.
- **SEC-006 — Isolate saves.** The public link is not a save credential. Two separate browser profiles using it each start and resume their own attempt; neither can load or modify the other's save. Keep protected case and player data behind the same checks after reopen, restart, or redeploy.
- **SEC-007 — Separate playtest observations from private saves.** Facilitators may record pacing and where players struggled. Do not automatically record the session or copy raw interview transcripts into playtest reports. A tester may voluntarily share a specific excerpt. That does not change the save or the AI processing notice.

## 18. Error Handling and Edge Cases

| Situation | Expected behavior |
| --- | --- |
| A witness is asked about something they could not know | Respond in character within an authorized position, for example by stating uncertainty or lack of firsthand knowledge. Do not invent an answer or indicate that a locked fact exists. |
| A player presents irrelevant or contradictory evidence | An irrelevant clue does not change disclosure state. A relevant clue can trigger only its authorized response or revision. Keep both versions; a contradiction does not prove intent or guilt. |
| Generated dialogue contains an unauthorized claim | Withhold the response, leave the interview state intact, and use the prepared-reply or retry path in FR-012. This is different from an authorized lie. |
| Groq is unavailable or the live limit is reached | Explain that live replies are unavailable. Preserve the draft, evidence selection, and interview state and offer prepared questions. Let all unrelated actions proceed. |
| A correct guess or repeated submission lacks proof | Keep the case open and preserve the draft. Explain a specific gap without confirming a guess or exposing another suspect. No penalty or attempt limit. |
| A verdict or experiment cannot complete | Show an inconclusive result with retry available. Preserve the submission or active evidence selection. Do not accept an accusation, claim uniqueness, or show a stale result for a new selection. |
| Case verification finds no valid history or another culprit with all evidence active | Block publication. Do not silently accept or change the canonical culprit. If a defect is found after deployment, treat it as a release blocker rather than displaying a false verdict or regenerating a player's case. |
| Removing a clue does not change the culprit | Report that the culprit remains unique only if verified. **Show why** can point to retained corroboration. Different possible details are still distinguished from a different possible culprit. |
| A write fails, or a reply completes after restart | Do not say unsaved work is saved. Preserve recoverable input, permit safe retry, and prevent old replies or disclosures from affecting the new attempt. |
| Player leaves and later returns | Restore the saved attempt, including the transcript and in-progress experiment. A different browser profile or cleared browser data does not recover the old save. |

## 19. Acceptance Criteria

**Team-only: case spoilers.** Run these tests against the hosted build and its actual game engine before publishing the link. The acceptance checks in the case specification are required outcomes, not evidence that the production solver has passed them. AC-020 applies to the follow-up assistant.

| ID | Scenario | Pass condition | Requirements |
| --- | --- | --- | --- |
| AC-001 | Open one shared URL in two fresh browser profiles. | Each can start without accounts or invitation codes, and each later resumes only its own attempt. Neither receives the other's evidence, notes, or completion state. | FR-001, FR-002, FR-055, SEC-006 |
| AC-002 | Start once with the interview and once with entrance inspection. | Both leads are initially available. The 6:12 entry identifies no opener. The inspection exposes the unlogged staff route; the appropriate challenge can produce Mara's revision. No automatic accusation or contradiction highlight. | FR-003 through FR-005, FR-009 |
| AC-003 | Check the fixed case with all evidence before publication. | At least one complete history is consistent, and Elias is the only possible remover. The model does not rule out outsiders just because the opening names three staff, or equate the 6:12 opening with the removal. | FR-027 through FR-031, NFR-001 |
| AC-004 | Build and submit each supported proof independently using claim fields. | E03 and E04 establish the window; E05 and E06 support access exclusion; E07 clears Mara; either E08 or E09 clears Jo. Both complete submissions pass without requiring the other loading record, a specific prose explanation, or every clue. Without support for excluding outsiders, a submission does not pass on the three names alone. | FR-031, FR-042 through FR-044 |
| AC-005 | Accuse Elias using only the door log, his incident photo, or an unsupported claim; then force an unfinished check. | The weak argument receives a non-spoiling gap, not a correct-guess signal. An unfinished check is inconclusive. The draft remains editable and another submission is allowed without penalty. | FR-043 through FR-046 |
| AC-006 | Challenge Mara with E01, then revisit or switch interview modes. | The revision is allowed on evidence presentation without exact wording. Both statements and their interview order are visible. The revision does not identify the opener or become a verified fact just by being newer. | FR-006 through FR-011, FR-022 |
| AC-007 | Exercise equivalent questions, a permitted lie, and an invented fact in live replies. | Paraphrases preserve the permitted position and certainty. The permitted lie may appear; invented facts or leaked private content never display, enter the save, or change disclosures. Offer a labeled equivalent prepared answer or preserve the draft and offer retry or prepared questions. The first-playtest witness receives only permitted context and has no tools. | FR-007, FR-008, FR-012, SEC-001, SEC-002, SEC-004 |
| AC-008 | Complete the case in a live session and in a separate prepared-only session; also exhaust live usage mid-interview. | Each route reaches a supported accusation. The first-use notice appears before sending live text; prepared-only play sends none. A limit or interruption preserves state, offers a prepared path, and does not look like a character refusal. | FR-005, FR-010 through FR-013, NFR-003, NFR-005 |
| AC-009 | Request hints before and after finding relevant evidence. | Each level requires a separate request. No hint reveals undiscovered material, directs the player to an unvisited lead, or identifies the culprit directly or indirectly. Received hints reopen as seen. | FR-014 through FR-016 |
| AC-010 | Inspect timed evidence and a witness account, then make a notebook connection. | Timeline entries show their source and certainty without converting approximate time to an exact minute. Differing accounts remain distinct. Linked notes reopen source records without adding formal evidence or being required for accusation. | FR-020 through FR-026 |
| AC-011 | Close the case with a sound accusation. | **What You Proved** lists the accepted claims and citations. The editor is immediately available. **What Actually Happened** is optional and does not claim that the evidence uniquely proved the exact route, time, or motive. | FR-034, FR-047, FR-048, SEC-005 |
| AC-012 | Test removals and restoration in the actual editor. | Full evidence, removing E01 alone, removing E08 alone, and removing E09 alone each leave Elias unique. Removing E08 and E09 together permits a full verified history with Jo; Mara remains excluded. Restoring either record rules out that alternative. The canonical case is unchanged. | FR-032, FR-035 through FR-039, NFR-007 |
| AC-013 | Solve with E08 while E09 remains undiscovered; open the editor and remove E08. | E09 starts active with a neutral missed-clue label and undisclosed contents. It independently preserves the result. **Show why** can explain the retained support on request. Removing both does not name Jo until **Compare histories**. Viewing missed clues does not alter the investigation's discoveries. | FR-035, FR-038 through FR-041, SEC-005 |
| AC-014 | Run an inconclusive editor experiment, then change the active clues. | No false unique or alternative result appears. The selection is preserved, and a previous result is not shown as current for a different selection. For a verified result, the screen distinguishes alternate details with the same culprit from an alternate culprit. | FR-037, FR-038, FR-041, NFR-001 |
| AC-015 | Reopen a partially played case and a solved case; exercise save failure, redeploy, and backup restore. | Exact accepted state returns from the same case version, including drafts and editor results. A failed write is not reported saved; retry does not duplicate replies or half-apply a disclosure. A redeploy preserves saves and a backup can be restored. | FR-052 through FR-055, NFR-002 |
| AC-016 | Cancel a restart, then confirm one with a live reply pending. | Cancel keeps the current state. Confirm opens the same case version in its original starting state, preserves settings, and makes the new attempt the only resumable one. Prior progress is separate and a late reply cannot cross into the new attempt. | FR-056, FR-057, NFR-002 |
| AC-017 | Solve and compare histories by keyboard with increased text size and text equivalents. | Required controls and focus remain usable. Evidence, testimony, and inference can be distinguished without color. Text contains the clue facts without supplying the deduction. No live reply, image-only clue, audio, or dragging is required. | FR-049 through FR-051, NFR-004 |
| AC-018 | Review spoiler visibility and playtest data handling before posting the link. | Unsolved responses do not expose the solution or future disclosures. Game saves persist separately from facilitator notes. There are no default recordings or transcript copies, and the first-use notice and retention arrangements match the deployed setup. | FR-013, SEC-001, SEC-005 through SEC-007, NFR-006, NFR-008 |
| AC-019 | In a verification fixture, set aside testimony that contributes a formal constraint. | The analysis no longer uses that constraint unless an independent retained source supports it. The interview record and fixed rules do not change. A duplicate reference is not another source. | FR-020, FR-022, FR-036, FR-037 |
| AC-020 | Follow-up: submit a theory with incomplete citations to the assistant. | It cites a relevant clue already found, distinguishes it from the player's citations, and does not fetch an undiscovered item, propose a suspect, issue a verdict, or alter the accusation. | FR-017 through FR-019, SEC-003 |

## 20. MVP, Playtest Gates, and Roadmap

| Stage | In scope | Not implied |
| --- | --- | --- |
| First public playtest | One verified case; shared LinkedIn link; no account; desktop browsers; lead-first investigation, live and prepared interviews, linked notebook and timeline, authored hints, structured proof, solved-case review, full multi-clue editor, durable same-browser saves, and clean restart. | No multi-case archive, theory assistant, freeform board, procedural generation, cross-device sync, recovery after cleared browser data, phone support, or native app. This is not a full product launch. |
| Follow-up playtest | Add the narrow AI theory-review assistant and test whether it helps without doing the investigation for the player. Keep the same fact, access, and verdict boundaries. | No replacement of the engine judge, unrestricted tools, or commitment to an open-ended AI detective. |
| Later roadmap | Explore a mix of additional authored and verified procedural cases, a browsable archive, richer visual organization if needed, and portability or accessibility improvements based on evidence from the playtest. | Do not promise a campaign, difficulty progression, scoring, particular devices, or a release date. AI translation of free-form proof, if explored, requires player review and never replaces structured validation. |

### Before sharing the public link

- Run the in-scope acceptance checks, specifically the actual engine proof and ambiguity cases, complete live and prepared-only runs, quota fallback, independent saves in two profiles, restart, restore, and the accessibility paths.
- Resolve the pre-publication operating and data policies in section 21. Known spoilers, invalid or unwinnable cases, save exposure or loss, and inaccessible required steps block sharing. Cosmetic issues do not.

### What the playtest should teach

- **Investigation:** Observe whether people reach a supported accusation without facilitator help. In-game hints are allowed. Note whether friction came from discovering evidence, making the deduction, or using the accusation UI. The 20-to-30-minute target informs pacing, not individual success.
- **Editor:** Record finding a useful experiment independently separately from explaining a result after a neutral prompt. See whether players understand why one loading-bay record can preserve the conclusion but setting aside both changes it.
- **Reporting:** Use facilitator notes and voluntary excerpts rather than automatic recordings or copied transcripts. Keep findings distinct from the technical release gates. No fixed sample size or success percentage was agreed in discovery.

## 21. Dependencies, Assumptions, and Unresolved Decisions

| Item | Status and timing |
| --- | --- |
| Case and audience | *The Empty Case* is the fixed case. The intended audience and pacing are hypotheses. The case construction has been reviewed separately; production engine verification and playtesting remain required. |
| Groq | Chosen AI provider. Select the model and verify provider-side data handling before sharing the link. The context and response constraints here hold regardless of model choice. |
| Reply limits and operational targets | Decide the live allowance, reset window, and expectations for wait time and public traffic before sharing. The case must remain completable in prepared mode regardless of that configuration. No numeric provider limit, performance objective, or budget is assumed. |
| Game-save retention and deletion | Establish and communicate the policy before public access, including older attempts. This is distinct from durable saves during play and does not imply cross-device ownership or recovery. |
| Managed PostgreSQL and hosted browser delivery | Confirmed directions. Hosting vendor, backup implementation, browser support matrix within the desktop scope, and how the backend grants browser-profile save access belong to design and architecture. Verify durability and isolation in the deployed environment. |
| Application and solver architecture | React/TypeScript, Python/FastAPI, and Z3 are prior candidates, not architecture decisions in this PRD. Select the implementation that can express the claims and run the required consistency, reachability, and counterfactual checks. |
| Future progression and generation | Unresolved: mix of authored and procedural cases in a later release, whether every case needs an alternative-culprit experiment, campaign or difficulty progression, refined evidence board, and broader device support or account-based recovery. None blocks this playtest. |
