import { useState } from "react";

import { request } from "./api";
import type { Attempt, EvidenceCard, TimelineEntry } from "./api";
import { RecordCard } from "./RecordCard";

function Entry({ entry, pending, onRead, onAnnotate }: { entry: TimelineEntry; pending: boolean; onRead: (id: string) => void; onAnnotate: (id: string) => void }) {
  return <li>
    <p className="source">{entry.certainty}</p>
    <h4>{entry.time}</h4>
    <p>{entry.text}</p>
    {entry.evidence
      ? <button className="secondary" disabled={pending} onClick={() => { if (entry.evidence) onRead(entry.evidence); }}>
        Read {entry.source}
      </button>
      : <p className="source">Witness claim · {entry.source}</p>}
    <button className="secondary timeline-annotate" onClick={() => onAnnotate(entry.id)}>Annotate {entry.time}</button>
  </li>;
}

export function CaseTimeline({ attempt, onAnnotate }: { attempt: Attempt; onAnnotate: (id: string) => void }) {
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
          <Entry key={entry.id} entry={entry} pending={pending} onRead={(id) => void read(id)} onAnnotate={onAnnotate} />)}</ol>
      </section>
      <section aria-labelledby="reported-times">
        <h3 id="reported-times">Reported times</h3>
        <ul className="timeline-list">{attempt.timeline.filter((entry) => entry.kind === "witness claim").map((entry) =>
          <Entry key={entry.id} entry={entry} pending={pending} onRead={(id) => void read(id)} onAnnotate={onAnnotate} />)}</ul>
      </section>
      {attempt.notes.some((note) => note.kind === "annotation") && <section aria-labelledby="timeline-annotations">
        <h3 id="timeline-annotations">Your annotations</h3>
        <ul className="timeline-list">{attempt.notes.filter((note) => note.kind === "annotation").map((note) => <li key={note.id}>
          <p className="note-text">{note.text}</p>
          {attempt.timeline.filter(({ id }) => note.links.includes(id)).map((entry) => <p className="source" key={entry.id}>
            {entry.time} ? {entry.source}
          </p>)}
        </li>)}</ul>
      </section>}
      {card && <section aria-label="Timeline source">
        <RecordCard card={card} />
        <button className="secondary" onClick={() => setCard(undefined)}>Close record</button>
      </section>}
    </div>
  </section>;
}
