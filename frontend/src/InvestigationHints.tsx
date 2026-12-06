import type { Attempt } from "./api";

export function InvestigationHints({ attempt, pending, onRequest }: {
  attempt: Attempt;
  pending: boolean;
  onRequest: () => void;
}) {
  return <section className="content-column" aria-labelledby="hints-title">
    <h2 id="hints-title">Hints</h2>
    {attempt.hints.length > 0 && <ol className="review-list" aria-live="polite">
      {attempt.hints.map((hint) => <li key={hint.level}>{hint.text}</li>)}
    </ol>}
    {!attempt.solved && attempt.can_request_hint
      ? <button disabled={pending} onClick={onRequest}>{attempt.hints.length ? "Request another hint" : "Request a hint"}</button>
      : <p>{attempt.solved ? "The investigation is complete." : "There are no further hints for the evidence you have."}</p>}
  </section>;
}
