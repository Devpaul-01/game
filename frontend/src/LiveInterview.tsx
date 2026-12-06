import { useRef, useState } from "react";

import { command, send } from "./api";
import type { Attempt, Witness } from "./api";

type Answer = { status: "accepted"; attempt: Attempt } | { status: "clarify" | "fallback" };
type Mode = "live" | "prepared";

export function LiveInterview({ attempt, witness, busy, onAnswer }: {
  attempt: Attempt;
  witness: Witness;
  busy: boolean;
  onAnswer: (attempt: Attempt) => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const [question, setQuestion] = useState("");
  const [evidence, setEvidence] = useState("");
  const [consent, setConsent] = useState(false);
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<"clarify" | "fallback">();
  const [problem, setProblem] = useState("");
  const operation = useRef<{ id: string; mode: Mode } | null>(null);

  function edited() {
    operation.current = null;
    setResult(undefined);
    setProblem("");
  }

  async function ask(mode: Mode) {
    setPending(true);
    setProblem("");
    setResult(undefined);
    if (operation.current?.mode !== mode) operation.current = { id: crypto.randomUUID(), mode };
    try {
      const reply = await send<Answer>(`/attempt/interviews/${witness.id}/live`, {
        ...command(attempt), mode, question, evidence: evidence || null, consent, operation_id: operation.current.id,
      });
      if (reply.status === "accepted") {
        onAnswer(reply.attempt);
        setQuestion("");
        setEvidence("");
        operation.current = null;
      } else {
        setResult(reply.status);
      }
    } catch (error) {
      setProblem(error instanceof Error ? error.message : "The interview request failed. Try again or use prepared questions.");
    } finally {
      setPending(false);
    }
  }

  return <div className="prose-translation">
    <button className="secondary" aria-expanded={expanded} onClick={() => setExpanded(!expanded)}>Ask in your own words</button>
    {expanded && <form className="challenge" onSubmit={(event) => { event.preventDefault(); void ask("live"); }}>
      <p>Groq processes your question and any record you present. Accepted exchanges are saved with the case. Leave out personal information. You can use prepared questions at any time.</p>
      <label className="citation">
        <input type="checkbox" checked={consent} disabled={pending} onChange={(event) => setConsent(event.target.checked)} />
        Allow live interview processing
      </label>
      <label>Your question
        <textarea rows={3} maxLength={300} value={question} disabled={pending}
          onChange={(event) => { setQuestion(event.target.value); edited(); }} />
      </label>
      <label>Record for this question
        <select value={evidence} disabled={pending} onChange={(event) => { setEvidence(event.target.value); edited(); }}>
          <option value="">Choose a record (optional)</option>
          {attempt.evidence.map((record) => <option key={record.id} value={record.id}>{record.title}</option>)}
        </select>
      </label>
      <button disabled={busy || pending || !consent || (!question.trim() && !evidence)}>
        {pending ? "Waiting for reply…" : "Send live question"}
      </button>
      {result === "clarify" && <p role="status">Ask one question about a prepared topic, or use the prepared questions.</p>}
      {result === "fallback" && <div role="status">
        <p>Live replies are unavailable. You can retry or use an equivalent prepared reply.</p>
        <button type="button" className="secondary" disabled={busy || pending} onClick={() => void ask("prepared")}>Use prepared reply</button>
      </div>}
      {problem && <p className="message" role="alert">{problem}</p>}
    </form>}
  </div>;
}
