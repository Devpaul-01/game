import { useState } from "react";

import { request } from "./api";
import type { Attempt, EvidenceCard, TimelineEntry } from "./api";
import { RecordCard } from "./RecordCard";

function Entry({ entry, pending, onRead }: { entry: TimelineEntry; pending: boolean; onRead: (id: string) => void }) {
  return <li>
    <p className="source">{entry.certainty}</p>
    <h4>{entry.time}</h4>
    <p>{entry.text}</p>
    {entry.evidence
      ? <button className="secondary" disabled={pending} onClick={() => { if (entry.evidence) onRead(entry.evidence); }}>
        Read {entry.source}
      </button>
      : <p className="source">Witness claim · {entry.source}</p>}
  </li>;
}

export function CaseTimeline({ attempt }: { attempt: Attempt }) {
  const [card, setCard] = useState<EvidenceCard>();
  const [pending, setPending] = useState(false);
  const [problem, setProblem] = useState("");

  async function read(id: string) {
    setPending(true);
    setProblem("");
    try {
      setCard(await request<EvidenceCard>(`/attempt/evidence/${id}`));
    } catch (error) {
      setProblem(error instanceof Error ? error.message : "The source is unavailable.");
    } finally {
      setPending(false);
    }
  }

  return <section aria-labelledby="timeline-title">
    <h2 id="timeline-title">Timeline</h2>
    {problem && <p className="message" role="alert">{problem}</p>}
    <div className="desk">
      <section aria-labelledby="recorded-times">
        <h3 id="recorded-times">Recorded times</h3>
        <ol className="timeline-list">{attempt.timeline.filter((entry) => entry.kind === "record").map((entry) =>
          <Entry key={entry.id} entry={entry} pending={pending} onRead={(id) => void read(id)} />)}</ol>
      </section>
      <section aria-labelledby="reported-times">
        <h3 id="reported-times">Reported times</h3>
        <ul className="timeline-list">{attempt.timeline.filter((entry) => entry.kind === "witness claim").map((entry) =>
          <Entry key={entry.id} entry={entry} pending={pending} onRead={(id) => void read(id)} />)}</ul>
      </section>
      {card && <section aria-label="Timeline source">
        <RecordCard card={card} />
        <button className="secondary" onClick={() => setCard(undefined)}>Close record</button>
      </section>}
    </div>
  </section>;
}
