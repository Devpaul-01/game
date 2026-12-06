import { useState } from "react";

export function RestartInvestigation({ pending, onRestart }: {
  pending: boolean;
  onRestart: () => Promise<void>;
}) {
  const [confirming, setConfirming] = useState(false);
  return <div className="restart-investigation">
    {!confirming ? <button className="secondary" disabled={pending} onClick={() => setConfirming(true)}>
      Restart investigation
    </button> : <section aria-label="Confirm restart">
      <p>Start a fresh investigation of this case. Your discoveries, interviews, and draft will not carry over.</p>
      <div className="actions">
        <button disabled={pending} onClick={() => void onRestart()}>Start fresh investigation</button>
        <button className="secondary" disabled={pending} onClick={() => setConfirming(false)}>Keep investigating</button>
      </div>
    </section>}
  </div>;
}
