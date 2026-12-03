# Archive of Small Alibis

## Product Concept and Design Brief

**Document purpose:** A shared product and design reference for product
discovery, requirements definition, technical planning, and eventual
implementation.

**Current direction:** A single-player, 2D, AI-enhanced detective
mystery game. The player is the detective. AI portrays witnesses and
supports investigation, while a deterministic mystery engine controls
the truth.

------------------------------------------------------------------------

## 1. Product Overview

*Archive of Small Alibis* is a detective mystery game built around
investigating fictional incidents. The player examines evidence,
interviews characters, reconstructs timelines, compares conflicting
accounts, develops theories, and ultimately makes an accusation.

The game combines two experiences:

1.  **Classic detective investigation:** evidence collection, timelines,
    suspect analysis, contradictions, deductions, and accusation.
2.  **Interactive AI characters:** witnesses can be questioned
    naturally, respond in character, react to evidence, and reveal
    information according to carefully defined rules.

The goal is to make the player feel like a detective conducting an
investigation---not like someone chatting with an AI that happens to
have a detective-game theme.

The player is a human investigator. AI plays supporting roles; it does
not play the detective on the player's behalf.

### Core design principle

**The mystery engine owns the truth. AI gives that truth a human
voice.**

AI may express, dramatize, explain, and help explore information, but it
must never invent or alter the facts that determine whether a case is
logically valid.

------------------------------------------------------------------------

## 2. Confirmed Product Decisions

The following choices are established unless deliberately revisited
during product discovery.

  -----------------------------------------------------------------------
  Area                                Decision
  ----------------------------------- -----------------------------------
  Experience                          Hybrid: evidence-based detective
                                      gameplay plus interactive AI
                                      characters

  Player role                         The player is the detective

  AI roles                            Witness roleplay, investigation
                                      assistant, progressive hints, and
                                      narrative generation

  Visual approach                     2D

  Game structure                      Single-player

  Mystery truth                       Stored and governed by a
                                      deterministic case model

  Witness behavior                    Witnesses can change what they say
                                      when confronted with relevant
                                      evidence, but the underlying truth
                                      does not change

  Culprit confidentiality             Ordinary AI components should not
                                      receive the culprit identity

  Technical direction                 React/TypeScript frontend,
                                      Python/FastAPI backend, and a
                                      formal constraint solver are
                                      promising starting points---not yet
                                      an immutable architecture

  3D                                  Not part of the initial direction;
                                      Three.js is not required for the
                                      planned 2D experience
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 3. Product Vision and Experience

A player should be able to:

-   Open a case and understand the incident.
-   Explore relevant locations and inspect evidence.
-   Interview witnesses using natural language.
-   Ask follow-up questions and challenge statements with discovered
    evidence.
-   Compare witness accounts and identify inconsistencies.
-   Build and annotate a timeline.
-   Record theories, observations, and unresolved questions.
-   Ask an investigative assistant for help without having it solve the
    case.
-   Request hints when stuck.
-   Make an accusation and explain the reasoning behind it.
-   Review how the case was solved.
-   Experiment with removing evidence to discover whether the remaining
    evidence still proves the same conclusion.

The experience should reward careful reasoning, curiosity, and the
ability to distinguish facts from assumptions.

------------------------------------------------------------------------

## 4. The Mystery and Case Model

Every case should have a structured representation of its fictional
world and the incident being investigated.

A case may contain:

-   Incident description and context.
-   Setting and locations.
-   Characters and relationships.
-   Objects and their locations or ownership.
-   A chronological sequence of events.
-   Character movements and access permissions.
-   Witness observations, beliefs, memories, and knowledge.
-   Physical, written, digital, and testimonial evidence.
-   Statements, including truthful, misleading, mistaken, incomplete, or
    deliberately false statements.
-   Hidden history and the actual sequence of events.
-   A culprit and a defensible explanation of the incident.
-   Formal constraints that determine which histories are possible.

### 4.1 Hidden history

The hidden history is the canonical account of what actually happened.
It may specify:

-   Where each character was at particular times.
-   When characters moved between locations.
-   Which objects they handled or accessed.
-   What actions they performed.
-   What they could observe.
-   What they knew, believed, misunderstood, or were told.
-   How the incident occurred.

This history is the source from which evidence and witness knowledge are
derived.

### 4.2 Separate truth, knowledge, and player understanding

The system must maintain distinct information layers:

1.  **Canonical truth:** what actually happened.
2.  **Character knowledge:** what each character observed, experienced,
    was told, or reasonably believes.
3.  **Player knowledge:** what the player has discovered.
4.  **Player theories:** interpretations and hypotheses created by the
    player.

These layers must not be mixed. A witness cannot know something merely
because it exists in the canonical history. The player cannot see
undiscovered evidence just because it exists in the case database. A
player-created theory must not become a canonical fact.

### 4.3 Case generation

The generator should create cases from structured components rather than
relying on a single unconstrained AI prompt.

Potential incident types include:

-   Theft or disappearance.
-   Switched or tampered-with objects.
-   Fraud or deception.
-   Missing documents.
-   Sabotage.
-   Conflicting accounts.
-   Disputed ownership.
-   Unexplained access to a restricted area.

Potential settings include:

-   Festivals and public events.
-   Museums and galleries.
-   Hotels.
-   Schools and universities.
-   Family gatherings.
-   Small towns.
-   Offices.
-   Trains.
-   Estates and private properties.

These are examples for exploration, not a fixed list.

The generator should produce a coherent world, hidden history,
characters, evidence, witness knowledge, and formal constraints. It
should validate the case before allowing it into the playable archive.

### 4.4 Reproducibility

Each generated case should retain its random seed and generator version.
This makes it possible to reproduce a case, debug generation failures,
and compare changes in generator behavior over time.

------------------------------------------------------------------------

## 5. Evidence System

Evidence is the foundation of the investigation. Each item should have
both a human-readable representation and a structured representation
that the engine can reason about.

Potential evidence categories:

-   Witness testimony.
-   Physical evidence.
-   Photographs.
-   Written documents.
-   Digital records.
-   Environmental observations.
-   Timeline evidence.
-   Relationship or access evidence.

### 5.1 Evidence record

A structured evidence item may contain:

-   Stable evidence ID.
-   Name and category.
-   Visual representation or asset reference.
-   Player-facing description.
-   Source or discovery method.
-   Time and location, where relevant.
-   Related characters, objects, and events.
-   Formal facts or constraints represented by the evidence.
-   Whether the player has discovered it.
-   Which witness statements it can challenge.
-   Whether it can be removed in ambiguity experiments.

### 5.2 What evidence can establish

Evidence may:

-   Establish that a character was in a location.
-   Establish or constrain a time.
-   Eliminate an impossible route.
-   Establish access or opportunity.
-   Contradict a witness statement.
-   Establish that an object was moved or handled.
-   Distinguish between competing possible histories.

Evidence descriptions must not quietly introduce facts that are absent
from the formal case model.

### 5.3 Evidence board

The player should be able to arrange evidence and create connections
between items, characters, locations, and events.

The interface must distinguish:

-   Relationships formally established by the case.
-   Connections proposed by the player.
-   Connections suggested by the assistant.
-   Connections that remain unverified.

A visual connection drawn by the player is a theory, not proof.

------------------------------------------------------------------------

## 6. Witness AI and Interviews

Witness roleplay is one of the central AI features.

The LLM should actually portray the witness in conversation. It should
not simply return generic factual answers about a character.

### 6.1 Witness profiles

Each witness should have structured data covering:

**Identity and presentation** - Personality. - Speaking style. -
Background. - Relationships. - Motivations. - Emotional tendencies.

**Knowledge and experience** - What the witness personally observed. -
What they experienced. - What they were told. - What they believe
happened. - What they misunderstand. - What they do not know.

**Secrets and disclosure behavior** - What they are hiding. - What they
initially admit. - What they refuse to disclose. - What they are willing
to reveal under pressure. - What evidence can challenge their
statements. - What conditions permit additional disclosure.

### 6.2 Witness behavior

Possible witness traits include:

-   Cooperative.
-   Nervous.
-   Defensive.
-   Manipulative.
-   Dishonest.
-   Mistaken.
-   Observant.
-   Evasive.
-   Emotional.

These traits are not mutually exclusive.

The system must distinguish between:

-   Deliberate lies.
-   Honest mistakes.
-   Incomplete or unreliable memory.
-   Uncertain observations.
-   Misunderstandings.
-   Statements that are technically true but deliberately misleading.

A witness should only claim to know what they observed, experienced,
were told, or could reasonably infer.

For example, if Anna saw Clara enter the kitchen at 13:15, Anna may
report that observation. She does not automatically know what Clara did
after entering or what Clara was thinking.

### 6.3 Dynamic responses to evidence

A witness may change their account when confronted with relevant
evidence. The change should be governed by the case model and disclosure
rules, not invented by the LLM.

Example progression:

-   Initial response: "I wasn't anywhere near the kitchen."
-   After a relevant witness statement: "I may have walked past it. But
    I didn't go inside."
-   After stronger evidence: "Fine. I went inside briefly. I didn't
    touch the cake."

The witness's underlying actions do not change. Only what they choose or
are able to disclose changes.

### 6.4 Interview interface

The player should be able to:

-   Select a character and begin an interview.
-   Ask free-text questions.
-   Ask follow-up questions.
-   Challenge a statement using evidence already discovered.
-   Review earlier answers.
-   Record or bookmark important statements.
-   End an interview and return to it later.

The interview system should preserve conversation history and the
witness's disclosure state.

### 6.5 Witness boundaries

A witness must not:

-   Know facts outside their defined knowledge.
-   Reveal undiscovered evidence as if they had access to it.
-   Confess to actions they did not perform.
-   Change the hidden history to accommodate the conversation.
-   Know the culprit simply because the model has access to a case
    summary.
-   Invent a new event to make an answer sound convincing.

When a question falls outside a witness's knowledge, the response should
reflect that naturally.

------------------------------------------------------------------------

## 7. Culprit Confidentiality and AI Information Boundaries

Culprit confidentiality must be enforced architecturally, not merely
through a prompt saying "do not reveal the culprit."

The preferred approach is to avoid providing the culprit identity to
ordinary AI components at all.

  -----------------------------------------------------------------------
  Component                           Access to culprit identity
  ----------------------------------- -----------------------------------
  Mystery/case engine                 Yes

  Solution evaluator                  Yes

  Witness AI                          No, by default

  Investigation assistant             No

  Hint generator                      No

  Ordinary narrative generation       No

  Post-case solution explanation      Controlled access after case
                                      completion
  -----------------------------------------------------------------------

The backend should construct a restricted context for each AI feature.
It should not send the complete case object to every model.

The browser must never receive hidden solution data during normal
gameplay.

The final solution explanation is a special, explicitly authorized flow
that becomes available after the case is completed or otherwise unlocked
by the game.

------------------------------------------------------------------------

## 8. AI Investigation Assistant

The investigation assistant is separate from the witnesses. It is an
investigative partner, not a character who personally witnessed the
incident.

It can help the player:

-   Analyse discovered evidence.
-   Identify contradictions.
-   Compare witness statements.
-   Examine suspect access and opportunity.
-   Find gaps in the timeline.
-   Compare competing theories.
-   Identify unsupported assumptions.
-   Understand what remains unknown.

It should challenge the player's reasoning rather than automatically
agreeing.

### 8.1 Information access

The assistant should receive only player-permitted information through
controlled backend tools or context builders, such as:

-   Discovered evidence.
-   Public character profiles.
-   Known timeline entries.
-   Discovered statements.
-   Solver-approved comparisons and contradictions.
-   Player-created theories.
-   Relevant investigation progress.

It must not receive canonical culprit identity or unrestricted hidden
history.

### 8.2 Reasoning labels

The assistant should distinguish:

-   **Established fact**
-   **Witness claim**
-   **Possible explanation**
-   **Contradiction**
-   **Unverified assumption**
-   **Unknown**

Example:

Player: "I think James did it."

Assistant: "That is possible, but we haven't established that James
could reach the kitchen during the critical interval. Let's check the
timing and the route before treating that as a strong theory."

If the player asks directly who committed the incident, the assistant
should redirect toward evidence and reasoning rather than disclose the
answer.

------------------------------------------------------------------------

## 9. Progressive Hint System

Hints should be optional, context-aware, and grounded in the formal case
model.

A possible escalation structure:

1.  **Attention nudge:** direct the player toward something worth
    reconsidering.
2.  **Relationship hint:** point toward a connection between two
    discovered clues.
3.  **Reasoning hint:** explain a relevant deduction or constraint.
4.  **Solution explanation:** available only in an explicit post-case
    review.

Example progression:

1.  "Take another look at the time the kitchen was left unattended."
2.  "Compare that interval with the time recorded in the delivery
    receipt."
3.  "The travel time between the entrance and the kitchen makes one
    account impossible."

The first three levels should not name the culprit.

Hints should account for:

-   Evidence discovered.
-   Interviews completed.
-   Contradictions identified.
-   Timeline progress.
-   Player theories.
-   Previous hints used.

The hint generator should receive solver-derived facts and reasoning
steps. It must not invent contradictions or independently solve the
case.

------------------------------------------------------------------------

## 10. Timeline and Investigation Workspace

### 10.1 Timeline

The timeline should be derived from the canonical case model, but the
player should only see information they have discovered or are permitted
to access.

Each event can have a certainty classification:

-   Established.
-   Reported.
-   Inferred.
-   Disputed.
-   Unknown.

The player should be able to:

-   Filter by character or location.
-   Open an event to see supporting evidence.
-   Compare conflicting reported times.
-   Add personal annotations.
-   Identify gaps or overlaps.

Use discrete time slots initially if that makes the constraint model
easier to validate.

### 10.2 Personal investigation workspace

The player should have a notebook or workspace for:

-   Notes.
-   Suspect observations.
-   Important statements.
-   Bookmarks.
-   Timeline annotations.
-   Theories.
-   Unresolved contradictions.
-   Questions to investigate later.

Personal notes and theories must remain separate from canonical facts.

------------------------------------------------------------------------

## 11. Signature Feature: Playable Ambiguity Editor

The **Playable Ambiguity Editor** is a defining feature of the project.
It should be treated as a core product capability, not a minor post-game
bonus.

After solving a case, the player can remove selected evidence and ask:

**Would the remaining evidence still prove the same conclusion?**

The engine then searches for complete alternative histories that satisfy
all remaining evidence and case constraints.

### 11.1 Possible outcomes

1.  **Culprit remains unique:** the remaining evidence still identifies
    only one possible culprit.
2.  **Multiple histories, same culprit:** other details of the incident
    become uncertain, but the culprit remains uniquely determined.
3.  **Multiple possible culprits:** at least two valid histories satisfy
    the remaining evidence and identify different culprits.

These outcomes must be distinguished. Ambiguity about a detail of the
event is not necessarily ambiguity about who committed it.

### 11.2 Player experience

The player should be able to:

-   Remove one or more evidence items.
-   Restore removed evidence.
-   Run the ambiguity analysis.
-   Compare valid alternative histories.
-   Inspect differences between timelines.
-   See which facts remain established.
-   See why a removed clue mattered.
-   Save or revisit experiments without changing the original case.

The interface could show alternative timelines side by side and
highlight the facts that differ.

### 11.3 Technical requirements

The ambiguity engine must search for complete valid histories, not
merely produce plausible-sounding alternative explanations.

For culprit ambiguity, the solver should search for another valid model
with a different culprit identity.

The original case must remain immutable. Each experiment should operate
on a separate evidence configuration or derived solver query.

### 11.4 Uniqueness and case quality

A case does not need every detail of its entire hidden history to be
uniquely determined. It does need enough evidence to establish the
intended culprit uniquely at the start of normal play.

The generator should reject or repair cases where another culprit
remains valid under the full original evidence set.

------------------------------------------------------------------------

## 12. Accusation and Case Conclusion

At the end of an investigation, the player should submit an accusation.

The accusation flow should allow the player to:

-   Select a suspect.
-   Explain the reasoning.
-   Attach supporting evidence.
-   Reference contradictions and timeline deductions.

### 12.1 Evaluation

The evaluator should distinguish:

-   Correct culprit with strong reasoning.
-   Correct culprit with weak or incomplete reasoning.
-   Incorrect culprit.
-   Unsupported accusation.

A wrong accusation should provide useful feedback about a reasoning gap
without revealing the correct culprit.

A correct accusation should lead to a case conclusion that explains:

-   What happened.
-   The actual sequence of events.
-   The role of each important character.
-   Which evidence established the solution.
-   Which statements were misleading or mistaken.
-   How other suspects were eliminated.
-   Which deductions the player made correctly.
-   Which important clues the player missed.

The solution explanation is the point at which controlled access to the
full canonical history is appropriate.

------------------------------------------------------------------------

## 13. Narrative Generation

AI may help generate or express:

-   Case introductions.
-   Character profiles.
-   Witness dialogue.
-   Emotional reactions.
-   Letters and documents.
-   Location descriptions.
-   Evidence descriptions.
-   Alternative-history explanations.
-   Case conclusions.

However, narrative generation must be grounded in structured case data.

The model may choose how to phrase a fact. It may not create a new fact
that changes the solution.

For critical information, structured templates or validated generation
may be more reliable than unconstrained prose.

Generated content should be checked for unsupported claims,
contradictions, accidental culprit disclosure, and information leakage.

------------------------------------------------------------------------

## 14. 2D Visual and Interaction Direction

The game should feel like a polished detective archive rather than a
generic CRUD dashboard.

Potential visual language:

-   Detective desk.
-   Case folders and files.
-   Photographs.
-   Handwritten notes.
-   Paper textures.
-   Evidence labels.
-   Timeline annotations.
-   Stamps and archive markings.
-   Character portraits.

Potential interactions:

-   Opening folders.
-   Dragging evidence onto a board.
-   Drawing connections between clues.
-   Highlighting contradictions.
-   Moving through timeline events.
-   Seeing witness reactions during interviews.
-   Comparing alternative histories.
-   Removing and restoring evidence.

### 14.1 Potential screens

1.  Main menu.
2.  Case archive.
3.  Case introduction.
4.  Main investigation desk.
5.  Evidence detail.
6.  Character profile.
7.  Witness interview.
8.  Timeline.
9.  Notebook.
10. Accusation.
11. Case conclusion.
12. Ambiguity editor.

The exact layout and navigation should be explored during product
discovery.

### 14.2 Frontend direction

React, CSS, SVG, and animation libraries should be sufficient for the
planned 2D experience. Three.js is not necessary unless a future feature
creates a specific need for 3D.

The experience can be desktop-first while remaining usable on smaller
screens.

------------------------------------------------------------------------

## 15. Technical Direction to Explore

This is a proposed starting point for architecture discussions, not a
final implementation mandate.

### Frontend

-   React.
-   TypeScript.
-   Tailwind CSS.
-   Framer Motion for interface transitions and animation.
-   Zustand for client-side state.
-   TanStack Query for server state and API interactions.

### Backend

-   Python.
-   FastAPI.
-   Pydantic for schemas and validation.
-   SQLAlchemy for database access.

### Mystery and constraint engine

-   Z3 or another suitable constraint solver.
-   Finite characters, locations, objects, events, and discrete time
    slots as an initial model.
-   Explicit constraints for movement, access, object state,
    observations, and evidence.

### Persistence

-   SQLite may be sufficient for early development.
-   PostgreSQL can be introduced when deployment or concurrency
    requirements justify it.

### AI integration

-   External LLM API behind a provider abstraction.
-   Separate orchestration and context-building for witnesses,
    assistant, hints, and narrative.
-   Strictly scoped model context.
-   Validation of AI outputs before displaying or persisting them.

### Testing

-   Pytest for backend and solver tests.
-   Frontend component and interaction tests.
-   Integration tests for AI boundaries and game workflows.
-   Generated-case validation tests.

The mystery engine should remain independent of the selected AI
provider.

------------------------------------------------------------------------

## 16. Mystery Solver and Formal Verification

A constraint solver such as Z3 is a promising way to model and validate
cases.

The world can be represented using:

-   Characters.
-   Locations.
-   Time slots.
-   Objects.
-   Events.
-   Relationships.
-   Access permissions.
-   Observations.
-   Evidence.

Potential constraints include:

-   A person cannot be in two places at the same time.
-   Travel requires sufficient time.
-   An object cannot be in two locations simultaneously.
-   Restricted locations require valid access.
-   Events must satisfy their prerequisites.
-   Witness observations must be possible from the witness's location
    and perspective.
-   A statement must match the witness's knowledge unless the case
    explicitly defines it as a lie, mistake, or misleading statement.

### 16.1 Case validation

Before publication, a generated case should pass checks such as:

-   The hidden history satisfies all world constraints.
-   Every evidence item is consistent with the intended history.
-   Every witness's knowledge is plausible.
-   The case has a valid intended solution.
-   The culprit is uniquely identifiable under the original evidence
    set.
-   The ambiguity engine can correctly detect alternative histories when
    evidence is removed.

### 16.2 Solver behavior

Solver operations should have bounded execution time and clear failure
handling.

A timeout or solver error must not be silently treated as proof that a
solution is unique.

The system should distinguish:

-   A valid model found.
-   No model exists.
-   Uniqueness established by an additional search.
-   Search timed out or failed.
-   Search is still running.

For large ambiguity experiments, the search may run asynchronously and
report progress or completion later.

------------------------------------------------------------------------

## 17. Persistence and Case Lifecycle

The system should persist enough information for a player to leave and
resume an investigation.

Potential persisted state:

-   Active case.
-   Discovered evidence.
-   Completed interviews.
-   Witness conversation history.
-   Witness disclosure state.
-   Player notes.
-   Timeline annotations.
-   Hints used.
-   Theories.
-   Accusation attempts.
-   Case completion state.
-   Ambiguity experiments.

The archive may support:

-   Unstarted cases.
-   Active cases.
-   Completed cases.
-   Replayable cases.

Case data should retain the generator version and seed needed for
reproducibility.

------------------------------------------------------------------------

## 18. Nonfunctional Requirements and Safety Boundaries

### Reliability

-   AI failure must not corrupt a case or invalidate core gameplay.
-   AI requests should not block unrelated game actions.
-   Solver failures should be logged and surfaced appropriately.
-   Every published case must pass validation.
-   The core investigation should remain usable if an AI provider is
    temporarily unavailable.

### Security and information control

-   Ground truth remains on the server.
-   The browser never receives the solution during ordinary gameplay.
-   AI contexts are built from explicitly permitted information.
-   User input is untrusted.
-   Generated AI content is validated.
-   API keys remain on the server.
-   Witness, assistant, and hint tools must not have unrestricted access
    to case data.

### AI cost and latency

-   Cache generated narrative where appropriate.
-   Use deterministic engine results instead of LLM calls for simple
    operations.
-   Avoid LLM calls for actions such as filtering a timeline or opening
    an evidence card.
-   Limit conversation context.
-   Track token usage and cost.
-   Support configurable providers and models.

### Accessibility

-   Readable typography.
-   Keyboard navigation.
-   Adequate contrast.
-   Alternative text for visual evidence.
-   Clear visual distinction between confirmed evidence, witness claims,
    theories, and unknown information.
-   Responsive layouts.

------------------------------------------------------------------------

## 19. Potential Development Phases

The sequence below is a planning proposal. Product discovery should
refine the scope before implementation begins.

### Phase 1 --- Product discovery

Clarify the core gameplay loop, case structure, witness mechanics,
investigation tools, ambiguity experiments, progression, and MVP
boundaries.

### Phase 2 --- Mystery engine

Build the structured case model, hidden-history representation, evidence
model, and basic constraint validation.

### Phase 3 --- Ambiguity engine

Implement alternative-history searches, culprit uniqueness checks,
evidence removal, and comparison of valid histories.

### Phase 4 --- Core game interface

Build the case archive, investigation desk, evidence viewer, interviews
interface, timeline, and notebook using deterministic sample cases.

### Phase 5 --- Witness AI

Add character roleplay, controlled disclosure, evidence challenges,
conversation persistence, and strict knowledge boundaries.

### Phase 6 --- Investigation assistant

Add evidence-grounded reasoning, contradiction analysis, theory review,
and uncertainty labels.

### Phase 7 --- Narrative generation and hints

Add case introductions, character presentation, descriptions,
progressive hints, and conclusion narratives.

### Phase 8 --- Persistence and archive

Add reliable save/resume behavior, completed-case storage, replay, and
saved ambiguity experiments.

### Phase 9 --- Quality and polish

Playtest generated cases, tune difficulty, test AI failure modes,
improve visual design, and refine performance.

------------------------------------------------------------------------

## 20. Product Discovery Questions Still Open

These questions should be explored before the PRD and architecture are
finalized. They are not decisions that should be silently assumed.

### Case structure and progression

-   Are cases standalone, or should characters and locations recur?
-   Should the game have a campaign, an archive of independent cases, or
    both?
-   How long should a typical case take?
-   Should players choose a case category or difficulty?
-   Should cases be fully procedural, authored, or a combination?

### Witness mechanics

-   How many witnesses should a typical case contain?
-   Should every suspect be interviewable?
-   Can witnesses interact with one another?
-   Should characters remember earlier interviews?
-   Should emotional state influence dialogue?
-   Can a witness protect another character?
-   Can several pieces of evidence be presented in one interview?

### Investigation

-   How does the player discover evidence?
-   Are locations explorable, or is discovery primarily through case
    files?
-   Can the player make mistakes or miss evidence permanently?
-   How much freedom should the player have in building timelines and
    theories?
-   Should there be relationship graphs or side investigations?

### Assistant and hints

-   Should the assistant have a persistent identity and personality?
-   How neutral should it be?
-   How directly should it challenge weak reasoning?
-   Should it explain its deductions step by step?
-   How should hint escalation work?

### Ambiguity editor

-   Can players remove several clues at once?
-   Can they remove witness statements as well as physical evidence?
-   Should experiments be saved?
-   Should alternative histories be compared side by side?
-   How much of the remaining solution space should be explained?

### Progression and delivery

-   Should there be a campaign or difficulty progression?
-   Should players receive scores or reasoning-quality feedback?
-   Should the game be desktop-first web?
-   Is an account required?
-   How long should cases and experiments be stored?
-   Should AI usage have limits?

### Edge cases

-   What happens if an AI provider fails during an interview?
-   What happens when a witness is asked about something they could not
    know?
-   What happens when a player presents irrelevant evidence?
-   What happens if a generated case fails uniqueness validation?
-   How should repeated wrong accusations work?
-   What happens if a player abandons and resumes a case?
-   How should unsupported AI claims be detected and handled?

------------------------------------------------------------------------

## 21. MVP Scope: A Guiding Principle

The MVP should be small enough to build and test, but large enough to
preserve the project's identity.

It should not become merely a chat interface with a list of clues. The
combination of structured mysteries, interactive witnesses,
evidence-based reasoning, and the ambiguity editor is what makes this
project distinctive.

A useful early milestone would be one carefully designed, fully
validated case with:

-   A small cast of characters.
-   A handful of locations.
-   A coherent hidden history.
-   Evidence that supports a unique culprit.
-   A working timeline.
-   Basic witness interviews.
-   A simple accusation flow.
-   An initial ambiguity experiment that can demonstrate how removing a
    clue changes what can be proven.

The exact number of characters, clues, and locations should be
determined during discovery and playtesting rather than fixed
prematurely.

------------------------------------------------------------------------

## 22. Working Principles for Future Design and Implementation

1.  The mystery engine owns the truth.
2.  AI must not invent facts that affect case validity.
3.  Character knowledge must be separate from canonical truth.
4.  Player knowledge must be separate from hidden case data.
5.  Player theories must not become canonical facts.
6.  Culprit confidentiality is enforced through information boundaries,
    not prompts alone.
7.  Witnesses can change disclosures, but the underlying history never
    changes.
8.  Hints and assistant reasoning must be grounded in solver-approved
    information.
9.  The ambiguity editor must search valid alternative histories, not
    generate fictional possibilities.
10. The original case must remain unchanged by experiments.
11. AI failure must not break the core investigation.
12. The 2D detective experience should take priority over unnecessary
    technical complexity.

------------------------------------------------------------------------

## 23. Recommended Collaboration Workflow

Use this document as the starting product brief for discussions with
Claude or another product/engineering agent.

The recommended sequence is:

1.  **Product discovery:** challenge assumptions, explore open
    questions, and agree on the gameplay experience.
2.  **Product requirements document:** turn the agreed decisions into
    features, functional requirements, user journeys, and acceptance
    criteria.
3.  **Technical architecture:** design the case model, solver, backend,
    AI boundaries, frontend, persistence, and deployment.
4.  **Implementation plan:** break the architecture into milestones,
    dependencies, and testable tasks.
5.  **Implementation:** build incrementally, validating the mystery
    engine before layering on AI and visual polish.

Do not jump directly from this concept brief into a large
implementation. The most important early work is to define a compelling
investigation loop and prove that the mystery engine can generate and
validate a fair case.
