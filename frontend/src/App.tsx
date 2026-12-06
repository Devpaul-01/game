import { useEffect, useState } from "react";

import { ApiError, command, names, request, send } from "./api";
import type { Attempt, CaseFile, Claim, Draft, EvidenceCard, Verdict, Witness } from "./api";
import { Notebook } from "./Notebook";
import { CaseTimeline } from "./CaseTimeline";
import { InvestigationHints } from "./InvestigationHints";
import { CaseReconstruction } from "./CaseReconstruction";
import { AmbiguityEditor } from "./AmbiguityEditor";
import { RestartInvestigation } from "./RestartInvestigation";
import { RecordCard } from "./RecordCard";
import { ProofBuilder } from "./ProofBuilder";
import { ProseTranslation } from "./ProseTranslation";

type Page = "file" | "leads" | "evidence" | "accusation" | "review" | "editor" | "hints" | "timeline" | "notebook";

const feedback: Record<string, string> = {
  no_claims: "Add a claim that supports your accusation.",
  missing_citations: "Attach a record to each claim.",
  unavailable_citations: "A cited record is unavailable in this investigation.",
  inconsistent_citations: "The cited material could not describe one consistent history.",
  claim_not_established: "The cited record does not establish this claim.",
  irrelevant_claim: "This claim does not help identify who removed the miniature.",
  claims_do_not_identify: "The claims leave a gap in the identification.",
  evidence_does_not_identify: "The cited evidence leaves a gap in the identification.",
};

function Interview({ witness, attempt, pending, onTurn }: {
  witness: Witness;
  attempt: Attempt;
  pending: boolean;
  onTurn: (input: { topic: string } | { evidence: string }) => void;
}) {
  const [source, setSource] = useState("");
  return <section className="interview" aria-labelledby="witness-title">
    <p className="source">{witness.role}</p>
    <h3 id="witness-title">{witness.name}</h3>
    <div className="transcript" aria-label="Interview transcript" aria-live="polite">
      {witness.statements.map((statement, index) => <div className="statement" key={index}>
        {statement.question && <p className="question">{statement.question}</p>}
        <p>{statement.text}</p>
      </div>)}
    </div>
    <div className="questions">
      {witness.topics.map((topic) => <button type="button" className="secondary" key={topic.id}
        disabled={pending} onClick={() => onTurn({ topic: topic.id })}>{topic.label}</button>)}
    </div>
    <form className="challenge" onSubmit={(event) => { event.preventDefault(); if (source) onTurn({ evidence: source }); }}>
      <label>Evidence to present
        <select value={source} onChange={(event) => setSource(event.target.value)}>
          <option value="">Choose evidence</option>
          {attempt.evidence.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
        </select>
      </label>
      <button disabled={!source || pending}>Present evidence</button>
    </form>
  </section>;
}

function places(attempt: Attempt): string[] {
  const ids = new Set(attempt.leads.map((lead) => lead.id));
  return [
    "gallery",
    ...(ids.has("lobby_desk") ? ["lobby", "lobby desk"] : []),
    ...(ids.has("prep_alcove") ? ["prep alcove"] : []),
    ...(attempt.evidence.some(({ id }) => id === "E06") ? ["handling recess"] : []),
    ...(ids.has("loading_bay") ? ["loading bay"] : []),
  ];
}

function provedClaim(claim: Claim): string {
  switch (claim.kind) {
    case "removal_window": return `The miniature was removed after ${claim.after} and by ${claim.by} p.m.`;
    case "remover_on_roster": return "The remover was on the handling roster.";
    case "at_location": return `${claim.person && names[claim.person]} was at the ${claim.location} from ${claim.start} through ${claim.end} p.m.`;
    case "public_door_opening": return `The public door opened at ${claim.time} p.m.`;
    case "incident_photo_by": return `${claim.person && names[claim.person]} filed the incident photo.`;
  }
}

export default function App() {
  const [caseFile, setCaseFile] = useState<CaseFile>();
  const [attempt, setAttempt] = useState<Attempt>();
  const [page, setPage] = useState<Page>("file");
  const [selectedWitness, selectWitness] = useState<string>();
  const [annotation, setAnnotation] = useState<string>();
  const [card, setCard] = useState<EvidenceCard>();
  const [draft, setDraft] = useState<Draft>({ suspect: null, claims: [] });
  const [prose, setProse] = useState("");
  const [review, setReview] = useState<Draft>();
  const [pending, setPending] = useState(false);
  const [problem, setProblem] = useState("");
  const [verdict, setVerdict] = useState<Verdict>();

  useEffect(() => {
    let mounted = true;
    async function initialize() {
      try {
        const [file, saved] = await Promise.all([
          request<CaseFile>("/case"),
          request<Attempt>("/attempt").catch((error: unknown) => {
            if (error instanceof ApiError && [401, 404].includes(error.status)) return undefined;
            throw error;
          }),
        ]);
        if (mounted) {
          setCaseFile(file);
          setAttempt(saved);
        }
      } catch (error) {
        if (mounted) {
          setProblem(error instanceof Error ? error.message : "The case file is unavailable.");
        }
      }
    }
    void initialize();
    return () => { mounted = false; };
  }, []);

  async function perform(task: () => Promise<void>) {
    if (pending) return;
    setPending(true);
    setProblem("");
    try {
      await task();
    } catch (error) {
      setProblem(error instanceof Error ? error.message : "Try again in a moment.");
    } finally {
      setPending(false);
    }
  }

  async function openReview() {
    const proof = await request<Draft>("/attempt/proof");
    setReview(proof);
    setPage("review");
  }

  async function start() {
    if (attempt?.solved) {
      await openReview();
      return;
    }
    if (!attempt) {
      await send("/session");
      setAttempt(await send<Attempt>("/attempt/start"));
    }
    setPage("leads");
  }

  function tab(next: Page) {
    setProblem("");
    if (next === "notebook") setAnnotation(undefined);
    if (next === "review") void perform(openReview);
    else setPage(next);
  }

  const witness = attempt?.witnesses.find((candidate) => candidate.id === selectedWitness);
  return <div className="app-shell">
    <header className="masthead">
      <a href="/" aria-label="Archive of Small Alibis case file">Archive <em>of Small Alibis</em></a>
      <span>{page === "file" ? "Case file" : "Investigation desk"}</span>
    </header>
    <main id="case-content">
      {problem && <p className="message" role="alert">{problem}</p>}
      {!caseFile && !problem && <p role="status">Opening case file…</p>}
      {page === "file" && caseFile && <section className="cover">
        <h1>{caseFile.title}</h1>
        <p className="incident">{caseFile.incident}</p>
        <button disabled={pending} onClick={() => void perform(start)}>
          {attempt?.solved ? "Review Case" : attempt ? "Continue Investigation" : "Start Investigation"}
        </button>
        <p className="notice">{caseFile.resume_notice}</p>
      </section>}
      {page !== "file" && attempt && caseFile && <>
        <header className="case-heading">
          <h1>{caseFile.title}</h1>
          <p>{caseFile.incident}</p>
        </header>
        <nav className="tabs" aria-label="Investigation sections">
          <button aria-current={page === "leads" ? "page" : undefined} onClick={() => tab("leads")}>Leads</button>
          <button aria-current={page === "evidence" ? "page" : undefined} onClick={() => tab("evidence")}>Evidence</button>
          {attempt.solved
            ? <button aria-current={page === "review" ? "page" : undefined} onClick={() => tab("review")}>Case review</button>
            : <button aria-current={page === "accusation" ? "page" : undefined} onClick={() => tab("accusation")}>Accusation</button>}
          {attempt.solved && <button aria-current={page === "editor" ? "page" : undefined}
            onClick={() => tab("editor")}>Ambiguity editor</button>}
          <button aria-current={page === "notebook" ? "page" : undefined} onClick={() => tab("notebook")}>Notebook</button>
          <button aria-current={page === "timeline" ? "page" : undefined} onClick={() => tab("timeline")}>Timeline</button>
          <button aria-current={page === "hints" ? "page" : undefined} onClick={() => tab("hints")}>Hints</button>
        </nav>
        {page === "timeline" && <CaseTimeline attempt={attempt} onAnnotate={(id) => { setAnnotation(id); setPage("notebook"); }} />}
        {page === "notebook" && <Notebook key={`${attempt.id}-${annotation ?? "notes"}`} attempt={attempt} initialLink={annotation}
          onUpdate={(updated) => setAttempt((current) => current?.id === updated.id ? {
            ...current, notes: updated.notes, notebook_revision: updated.notebook_revision,
          } : current)} />}
        {page === "hints" && <InvestigationHints attempt={attempt} pending={pending} onRequest={() => void perform(async () => {
          setAttempt(await send<Attempt>("/attempt/hints", { ...command(attempt), received: attempt.hints.length }));
        })} />}
        {page === "leads" && <div className="desk">
          <section aria-labelledby="leads-title">
            <h2 id="leads-title">Follow a lead</h2>
            <ul className="lead-list">
              {attempt.leads.map((lead) => <li key={lead.id}>
                <div><h3>{lead.title}</h3><p>{lead.description}</p></div>
                <button className="secondary" disabled={pending || lead.visited}
                  onClick={() => void perform(async () => {
                    setAttempt(await send<Attempt>("/attempt/inspections", { ...command(attempt), lead: lead.id }));
                  })}>{lead.visited ? "Inspected" : `Inspect ${lead.title}`}</button>
              </li>)}
            </ul>
          </section>
          <section aria-labelledby="interviews-title">
            <h2 id="interviews-title">Interviews</h2>
            <div className="questions">
              {attempt.witnesses.map((candidate) => <button key={candidate.id} className="secondary"
                aria-pressed={candidate.id === selectedWitness}
                onClick={() => selectWitness(candidate.id)}>{`Interview ${candidate.name}`}</button>)}
            </div>
            {witness && <Interview key={witness.id} witness={witness} attempt={attempt} pending={pending}
              onTurn={(input) => void perform(async () => {
                setAttempt(await send<Attempt>(`/attempt/interviews/${witness.id}/turns`, { ...command(attempt), ...input }));
              })} />}
            {!witness && attempt.witnesses[0]?.statements[0] && <blockquote className="opening">
              <p>{attempt.witnesses[0].statements[0].text}</p>
              <cite>{attempt.witnesses[0].name} · Opening account</cite>
            </blockquote>}
          </section>
        </div>}
        {page === "evidence" && <div className="desk">
          <section aria-labelledby="evidence-title">
            <h2 id="evidence-title">Discovered evidence</h2>
            <ul className="lead-list">
              {attempt.evidence.map((item) => <li key={item.id}>
                <button className="secondary" aria-pressed={card?.source_id === item.id}
                  onClick={() => void perform(async () => {
                    setCard(await request<EvidenceCard>(`/attempt/evidence/${item.id}`));
                  })}>{item.title}</button>
              </li>)}
            </ul>
          </section>
          {card && <RecordCard card={card} />}
        </div>}
        {page === "accusation" && <section className="content-column">
          <h2>Build your accusation</h2>
          <p>Choose a suspect and cite discovered evidence for each claim.</p>
          <ProseTranslation attempt={attempt} prose={prose} onChange={setProse} onReview={(suggested) => {
            setDraft(suggested);
            setVerdict(undefined);
          }} />
          {verdict && verdict.status !== "supported" && <p className="message" role="status">
            {verdict.claim_index !== null ? `Claim ${verdict.claim_index + 1}. ` : ""}
            {verdict.status === "inconclusive"
              ? "The solver could not finish. Your draft is ready to try again."
              : feedback[verdict.gap ?? ""] ?? "The submitted proof left a gap."}
          </p>}
          <ProofBuilder draft={draft} setDraft={setDraft} evidence={attempt.evidence}
            places={places(attempt)} pending={pending} onSubmit={() => void perform(async () => {
              const outcome = await send<Verdict>("/attempt/accusations", { ...command(attempt), draft });
              setVerdict(outcome);
              if (outcome.status === "supported") {
                setAttempt({ ...attempt, solved: true });
                await openReview();
              }
            })} />
        </section>}
        {page === "editor" && attempt.solved && <AmbiguityEditor attempt={attempt} />}
        {page === "review" && review && <section className="content-column">
          <h2>What you proved</h2>
          <p>{review.suspect && names[review.suspect]} removed the miniature.</p>
          <ol className="review-list">
            {review.claims.map((claim, index) => <li key={index}>
              <strong>{provedClaim(claim)}</strong>
              <ul>{claim.sources.map((id) => <li key={id}>{attempt.evidence.find((item) => item.id === id)?.title}</li>)}</ul>
            </li>)}
          </ol>
          <CaseReconstruction />
        </section>}
      </>}
      {attempt && !attempt.solved && <RestartInvestigation key={attempt.id} pending={pending}
        onRestart={() => perform(async () => {
          const fresh = await send<Attempt>("/attempt/restart", { ...command(attempt), confirmed: true });
          setAttempt(fresh);
          selectWitness(undefined);
          setCard(undefined);
          setDraft({ suspect: null, claims: [] });
          setProse("");
          setVerdict(undefined);
          setPage("leads");
        })} />}
    </main>
  </div>;
}
