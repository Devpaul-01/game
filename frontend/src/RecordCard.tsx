import type { EvidenceCard } from "./api";

export function RecordCard({ card }: { card: EvidenceCard }) {
  return <article className="record">
    <p className="source">{card.provenance}</p>
    <h3>{card.title}</h3>
    <dl>
      <dt>Directly establishes</dt><dd>{card.establishes}</dd>
      <dt>Does not establish</dt><dd>{card.limits}</dd>
      <dt>Source transcript</dt><dd>{card.text_equivalent}</dd>
    </dl>
  </article>;
}
