import { useState } from "react";

import { command, send } from "./api";
import type { Attempt, Draft } from "./api";

type Suggestion = {
  status: "ready" | "needs_clarification" | "invalid_output" | "unavailable" | "timeout";
  draft: Draft | null;
};

const fallback: Record<Exclude<Suggestion["status"], "ready" | "needs_clarification">, string> = {
  unavailable: "Translation is unavailable. You can retry or keep using the structured builder.",
  timeout: "Translation timed out. You can retry or keep using the structured builder.",
  invalid_output: "Translation returned an unusable draft. You can retry or keep using the structured builder.",
};

export function ProseTranslation({ attempt, prose, onChange, onReview }: {
  attempt: Attempt;
  prose: string;
  onChange: (prose: string) => void;
  onReview: (draft: Draft) => void;
}) {
  const [consent, setConsent] = useState(false);
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<Suggestion>();

  async function translate() {
    const submitted = prose;
    setPending(true);
    setResult(undefined);
    try {
      setResult(await send<Suggestion>("/attempt/accusations/translate", {
        ...command(attempt), prose: submitted, consent: true,
      }));
    } catch {
      setResult({ status: "unavailable", draft: null });
    } finally {
      setPending(false);
    }
  }

  return <details className="prose-translation">
    <summary>Describe your accusation in your own words</summary>
    <p>Your text and discovered records it references are sent to Groq for translation. Leave out personal information.</p>
    <label>Accusation in your own words
      <textarea value={prose} rows={5} maxLength={3000} disabled={pending}
        onChange={(event) => { onChange(event.target.value); setResult(undefined); }} />
    </label>
    <label className="citation consent">
      <input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} />
      Allow AI translation for this draft
    </label>
    <button type="button" className="secondary" disabled={!consent || !prose.trim() || pending}
      onClick={() => void translate()}>{pending ? "Translating…" : "Translate draft"}</button>
    {result && <div className="translation-result" role="status">
      {result.draft ? <>
        <p>{result.status === "needs_clarification"
          ? "Some fields need your input. Review the draft and fill in the missing details."
          : "The draft is ready to review and edit."}</p>
        <button type="button" className="secondary" onClick={() => {
          if (result.draft) onReview(result.draft);
          setResult(undefined);
        }}>Load translation into builder</button>
        <p className="notice">Loading replaces the current builder draft. You can edit it before you submit.</p>
      </> : <p>{result.status in fallback ? fallback[result.status as keyof typeof fallback] : fallback.invalid_output}</p>}
    </div>}
  </details>;
}
