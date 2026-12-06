import { useEffect, useRef, useState } from "react";

import { ApiError, command, patchWork, request, send } from "./api";
import type { AccusationWork, Attempt, Draft, Verdict } from "./api";
import { ProofBuilder } from "./ProofBuilder";
import { ProseTranslation } from "./ProseTranslation";

const outcomes: Record<string, string> = {
  no_claims: "Add a claim that supports your accusation.",
  missing_citations: "Attach a record to each claim.",
  unavailable_citations: "A cited record is unavailable in this investigation.",
  inconsistent_citations: "The cited material could not describe one consistent history.",
  claim_not_established: "The cited record does not establish this claim.",
  irrelevant_claim: "This claim does not help identify who removed the miniature.",
  claims_do_not_identify: "The claims leave a gap in the identification.",
  evidence_does_not_identify: "The cited evidence leaves a gap in the identification.",
};

function verdictText(verdict: Verdict): string {
  if (verdict.status === "inconclusive") return "The solver could not finish. Your draft is ready to try again.";
  const claim = verdict.claim_index === null ? "" : `Claim ${verdict.claim_index + 1}. `;
  return claim + (outcomes[verdict.gap ?? ""] ?? "The submitted proof left a gap.");
}

export function AccusationPanel({ attempt, places, hidden, onSolved }: {
  attempt: Attempt;
  places: string[];
  hidden: boolean;
  onSolved: (accepted: Draft) => void;
}) {
  const [committed, setCommitted] = useState(attempt.accusation_work);
  const [draft, setDraft] = useState(attempt.accusation_work.draft);
  const [prose, setProse] = useState(attempt.accusation_work.prose);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const [historyOpen, setHistoryOpen] = useState(false);
  const [history, setHistory] = useState(attempt.prior_verdicts);
  const [verdict, setVerdict] = useState<Verdict>();
  const submission = useRef<{ id: string; draft: Draft } | null>(null);
  const dirty = draft !== committed.draft || prose !== committed.prose;
  const { id, case_version: version } = attempt;

  useEffect(() => {
    if (!dirty || saving || saveError) return;
    const timer = setTimeout(async () => {
      setSaving(true);
      try {
        const result = await patchWork<AccusationWork>({
          attempt_id: id, case_version: version, kind: "accusation", revision: committed.revision, draft, prose,
        });
        setCommitted({ revision: result.revision, draft, prose });
      } catch (error) {
        setSaveError(error instanceof Error ? error.message : "The draft could not be saved.");
        if (error instanceof ApiError && error.status === 409) {
          const latest = await request<Attempt>("/attempt").catch(() => undefined);
          if (latest?.id === id) setCommitted(latest.accusation_work);
        }
      } finally {
        setSaving(false);
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [committed, dirty, draft, id, prose, saveError, saving, version]);

  function edit(value: Draft) {
    setDraft(value);
    setVerdict(undefined);
  }

  async function submit() {
    setSubmitting(true);
    setSubmitError("");
    if (submission.current?.draft !== draft) submission.current = { id: crypto.randomUUID(), draft };
    try {
      const outcome = await send<Verdict>("/attempt/accusations", {
        ...command(attempt), draft, submission_id: submission.current.id,
      });
      submission.current = null;
      if (outcome.status === "supported") {
        onSolved(draft);
      } else {
        setVerdict(outcome);
        setHistory((previous) => [...previous, outcome]);
      }
    } catch (error) {
      setSubmitError(error instanceof Error ? error.message : "The accusation could not be checked.");
    } finally {
      setSubmitting(false);
    }
  }

  return <section className="content-column" hidden={hidden}>
    <h2>Build your accusation</h2>
    <p>Choose a suspect and cite discovered evidence for each claim.</p>
    {saveError ? <div>
      <p className="message" role="alert">{saveError}</p>
      <button className="secondary" disabled={saving} onClick={() => setSaveError("")}>Retry draft save</button>
    </div> : (dirty || committed.revision > 0) && <p className="notice" role="status">{dirty ? "Saving draft…" : "Draft saved."}</p>}
    <ProseTranslation attempt={attempt} prose={prose} onChange={setProse} onReview={edit} />
    {verdict && <p className="message" role="status">{verdictText(verdict)}</p>}
    {submitError && <p role="alert" className="message">{submitError}</p>}
    <ProofBuilder draft={draft} setDraft={edit} evidence={attempt.evidence}
      places={places} pending={submitting} onSubmit={() => void submit()} />
    {history.length > 0 && <details className="experiment-detail" onToggle={(event) => setHistoryOpen(event.currentTarget.open)}>
      <summary>Previous submission results ({history.length})</summary>
      {historyOpen && <ol className="review-list">{history.map((result, index) => <li key={index}>{verdictText(result)}</li>)}</ol>}
    </details>}
  </section>;
}
