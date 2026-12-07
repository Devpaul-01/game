import { useRef } from "react";

import { claimLabels, names } from "./api";
import type { Claim, Draft, EvidenceRef, Staff } from "./api";

const kinds = Object.keys(claimLabels) as Claim["kind"][];

function emptyClaim(kind: Claim["kind"]): Claim {
  const sources: string[] = [];
  switch (kind) {
    case "removal_window": return { kind, after: null, by: null, sources };
    case "remover_on_roster": return { kind, sources };
    case "at_location": return { kind, person: null, location: null, start: null, end: null, sources };
    case "public_door_opening": return { kind, time: null, sources };
    case "incident_photo_by": return { kind, person: null, sources };
  }
}

function PersonField({ label, value, onChange }: {
  label: string;
  value: Staff | null;
  onChange: (person: Staff | null) => void;
}) {
  return <label>{label}
    <select value={value ?? ""} onChange={(event) => onChange((event.target.value || null) as Staff | null)}>
      <option value="">Choose a person</option>
      {Object.entries(names).map(([id, name]) => <option value={id} key={id}>{name}</option>)}
    </select>
  </label>;
}

function ClockField({ label, value, onChange }: {
  label: string;
  value: string | null;
  onChange: (value: string | null) => void;
}) {
  return <label>{label}
    <input maxLength={16} placeholder="6:12" value={value ?? ""} pattern="6:[0-5][0-9](:00|:30)?"
      onChange={(event) => onChange(event.target.value || null)} />
  </label>;
}

function ClaimFields({ claim, update, places }: {
  claim: Claim;
  update: (claim: Claim) => void;
  places: string[];
}) {
  switch (claim.kind) {
    case "removal_window":
      return <div className="fields">
        <ClockField label="After" value={claim.after} onChange={(after) => update({ ...claim, after })} />
        <ClockField label="By" value={claim.by} onChange={(by) => update({ ...claim, by })} />
      </div>;
    case "at_location":
      return <div className="fields">
        <PersonField label="Person" value={claim.person} onChange={(person) => update({ ...claim, person })} />
        <label>Location
          <select value={claim.location ?? ""} onChange={(event) => update({ ...claim, location: event.target.value || null })}>
            <option value="">Choose a location</option>
            {places.map((place) => <option key={place} value={place}>{place}</option>)}
          </select>
        </label>
        <ClockField label="From" value={claim.start} onChange={(start) => update({ ...claim, start })} />
        <ClockField label="Through" value={claim.end} onChange={(end) => update({ ...claim, end })} />
      </div>;
    case "public_door_opening":
      return <ClockField label="Door opening time" value={claim.time} onChange={(time) => update({ ...claim, time })} />;
    case "incident_photo_by":
      return <PersonField label="Filed by" value={claim.person} onChange={(person) => update({ ...claim, person })} />;
    case "remover_on_roster":
      return null;
  }
}

export function ProofBuilder({ draft, setDraft, evidence, places, pending, onSubmit }: {
  draft: Draft;
  setDraft: (value: Draft) => void;
  evidence: EvidenceRef[];
  places: string[];
  pending: boolean;
  onSubmit: () => void;
}) {
  const addedClaim = useRef<number | null>(null);

  function updateClaim(index: number, updated: Claim) {
    setDraft({ ...draft, claims: draft.claims.map((claim, position) => position === index ? updated : claim) });
  }

  return <form className="proof-form" onSubmit={(event) => { event.preventDefault(); onSubmit(); }}>
    <PersonField label="Suspect" value={draft.suspect} onChange={(suspect) => setDraft({ ...draft, suspect })} />
    {draft.claims.map((claim, index) => <fieldset className="claim" key={index}>
      <legend>Claim {index + 1}</legend>
      <label>Claim type
        <select value={claim.kind} ref={(field) => {
          if (field && addedClaim.current === index) {
            addedClaim.current = null;
            field.focus();
          }
        }} onChange={(event) => updateClaim(index, emptyClaim(event.target.value as Claim["kind"]))}>
          {kinds.map((kind) => <option value={kind} key={kind}>{claimLabels[kind]}</option>)}
        </select>
      </label>
      <ClaimFields claim={claim} update={(updated) => updateClaim(index, updated)} places={places} />
      <div className="citations" role="group" aria-label="Supporting evidence">
        {evidence.map(({ id, title }) => <label className="citation" key={id}>
          <input type="checkbox" checked={claim.sources.includes(id)} onChange={(event) => {
            const sources = event.target.checked ? [...claim.sources, id] : claim.sources.filter((source) => source !== id);
            updateClaim(index, { ...claim, sources });
          }} />
          {title}
        </label>)}
      </div>
      <button className="secondary" type="button" onClick={() => {
        setDraft({ ...draft, claims: draft.claims.filter((_, position) => position !== index) });
      }}>Remove claim {index + 1}</button>
    </fieldset>)}
    <div className="actions">
      <button type="button" className="secondary" disabled={draft.claims.length >= 12}
        onClick={() => {
          addedClaim.current = draft.claims.length;
          setDraft({ ...draft, claims: [...draft.claims, emptyClaim("removal_window")] });
        }}>Add claim</button>
      <button type="submit" disabled={pending}>{pending ? "Checking proof…" : "Submit accusation"}</button>
    </div>
  </form>;
}
