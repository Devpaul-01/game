import { useState } from "react";

import { request } from "./api";

type Reconstruction = {
  summary: string;
  events: { time: string; description: string }[];
  accounts: string[];
};

export function CaseReconstruction() {
  const [history, setHistory] = useState<Reconstruction>();
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [problem, setProblem] = useState("");

  async function show() {
    setPending(true);
    setProblem("");
    try {
      if (!history) setHistory(await request<Reconstruction>("/attempt/reconstruction"));
      setOpen(true);
    } catch (error) {
      setProblem(error instanceof Error ? error.message : "The reconstruction is unavailable.");
    } finally {
      setPending(false);
    }
  }

  return <div className="experiment-detail">
    <button className="secondary" aria-expanded={open} disabled={pending}
      onClick={() => open ? setOpen(false) : void show()}>
      {pending ? "Opening reconstruction…" : open ? "Hide reconstruction" : "Read what actually happened"}
    </button>
    {problem && <p className="message" role="alert">{problem}</p>}
    {open && history && <section aria-labelledby="reconstruction-title">
      <h3 id="reconstruction-title">What actually happened</h3>
      <p>{history.summary}</p>
      <ol className="review-list">
        {history.events.map((event) => <li key={event.time}><strong>{event.time}</strong> · {event.description}</li>)}
      </ol>
      <h4>Witness accounts</h4>
      <ul className="review-list">{history.accounts.map((account) => <li key={account}>{account}</li>)}</ul>
    </section>}
  </div>;
}
