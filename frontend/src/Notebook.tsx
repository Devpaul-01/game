import { useState } from "react";

import { ApiError, command, patchWork, request } from "./api";
import type { Attempt, EvidenceCard, Note, NoteKind } from "./api";
import { RecordCard } from "./RecordCard";

const labels: Record<NoteKind, string> = {
  note: "Note", theory: "Working theory", question: "Open question", annotation: "Timeline annotation",
};

function newNote(link?: string): Note {
  return { id: crypto.randomUUID(), kind: link ? "annotation" : "note", text: "", links: link ? [link] : [] };
}

export function Notebook({ attempt, initialLink, onUpdate }: {
  attempt: Attempt;
  initialLink?: string;
  onUpdate: (attempt: Attempt) => void;
}) {
  const [draft, setDraft] = useState(() => newNote(initialLink));
  const [selected, setSelected] = useState<string>();
  const [card, setCard] = useState<EvidenceCard>();
  const [saving, setSaving] = useState(false);
  const [opening, setOpening] = useState(false);
  const [problem, setProblem] = useState("");
  const [saved, setSaved] = useState(false);
  const records = attempt.evidence.map((record) => ({ id: record.id, label: record.title }));
  const accounts = attempt.witnesses.flatMap((witness) => witness.statements.map((statement, index) => ({
    ...statement, witness: witness.name, label: `${witness.name}, statement ${index + 1}`,
  })));
  const account = accounts.find(({ id }) => id === selected);

  function edit(note: Note) {
    setDraft(note);
    setSaved(false);
  }

  async function save() {
    setSaving(true);
    setProblem("");
    try {
      onUpdate(await patchWork<Attempt>({
        ...command(attempt), kind: "notebook", revision: attempt.notebook_revision,
        note_id: draft.id, note_kind: draft.kind, text: draft.text, links: draft.links,
      }));
      setDraft(newNote());
      setSaved(true);
    } catch (error) {
      setProblem(error instanceof Error ? error.message : "The note could not be saved.");
      if (error instanceof ApiError && error.status === 409) {
        const latest = await request<Attempt>("/attempt").catch(() => undefined);
        if (latest?.id === attempt.id) onUpdate(latest);
      }
    } finally {
      setSaving(false);
    }
  }

  async function open(id: string) {
    setSelected(id);
    setCard(undefined);
    setProblem("");
    if (!records.some((record) => record.id === id)) return;
    setOpening(true);
    try {
      setCard(await request<EvidenceCard>(`/attempt/evidence/${id}`));
    } catch (error) {
      setProblem(error instanceof Error ? error.message : "The record is unavailable.");
    } finally {
      setOpening(false);
    }
  }

  const sources = [...records, ...accounts];
  return <section aria-labelledby="notebook-title">
    <h2 id="notebook-title">Notebook</h2>
    {problem && <p className="message" role="alert">{problem}</p>}
    {saved && <p role="status">Note saved.</p>}
    <div className="desk">
      <section aria-labelledby="note-editor-title">
        <h3 id="note-editor-title">{attempt.notes.some((note) => note.id === draft.id) ? "Edit note" : "Add a note"}</h3>
        <form className="proof-form" onSubmit={(event) => { event.preventDefault(); void save(); }}>
          <label>Entry type
            <select value={draft.kind} disabled={saving} onChange={(event) => edit({ ...draft, kind: event.target.value as NoteKind })}>
              {Object.entries(labels).map(([kind, label]) => <option value={kind} key={kind}>{label}</option>)}
            </select>
          </label>
          <label>Note text
            <textarea rows={5} maxLength={2000} required value={draft.text} disabled={saving}
              onChange={(event) => edit({ ...draft, text: event.target.value })} />
          </label>
          <fieldset className="claim" disabled={saving}>
            <legend>Link sources</legend>
            {sources.map(({ id, label }) => <label key={id} className="citation">
              <input type="checkbox" checked={draft.links.includes(id)} disabled={draft.links.length >= 20 && !draft.links.includes(id)}
                onChange={(event) => edit({ ...draft, links: event.target.checked ? [...draft.links, id] : draft.links.filter((link) => link !== id) })} />
              {label}
            </label>)}
          </fieldset>
          <div className="actions">
            <button disabled={saving || !draft.text.trim()}>{saving ? "Saving note…" : "Save note"}</button>
            <button type="button" className="secondary" disabled={saving} onClick={() => edit(newNote())}>Start a new note</button>
          </div>
        </form>
      </section>
      <section aria-labelledby="notebook-entries">
        <h3 id="notebook-entries">Your entries</h3>
        {attempt.notes.length === 0 && <p>No entries yet.</p>}
        <ul className="timeline-list">{attempt.notes.map((note) => <li key={note.id}>
          <p className="source">{labels[note.kind]}</p>
          <p className="note-text">{note.text}</p>
          <div className="actions">
            {note.links.map((id) => <button className="secondary" key={id} disabled={opening} onClick={() => void open(id)}>
              Open {sources.find((source) => source.id === id)?.label ?? id}
            </button>)}
            <button className="secondary" disabled={saving} onClick={() => edit(note)}>Edit entry</button>
          </div>
        </li>)}</ul>
      </section>
      {(card || account) && <section aria-label="Linked source">
        {card && <RecordCard card={card} />}
        {account && <><h3>{account.label}</h3><p className="source">Witness claim</p>
          {account.question && <p>{account.question}</p>}<blockquote>{account.text}</blockquote></>}
        <button className="secondary" onClick={() => { setCard(undefined); setSelected(undefined); }}>Close source</button>
      </section>}
    </div>
  </section>;
}
