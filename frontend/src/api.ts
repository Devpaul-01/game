export type EvidenceRef = { id: string; title: string };

export type EvidenceCard = Omit<EvidenceRef, "id"> & {
  source_id: string;
  provenance: string;
  establishes: string;
  limits: string;
  text_equivalent: string;
};

export type Lead = { id: string; title: string; description: string; visited: boolean };
export type Topic = { id: string; label: string };
export type Witness = {
  id: string;
  name: string;
  role: string;
  topics: Topic[];
  statements: { id: string; text: string; question: string | null; mode: "live" | "prepared" }[];
};

export type TimelineEntry = {
  id: string;
  kind: "record" | "witness claim";
  time: string;
  certainty: string;
  source: string;
  text: string;
  evidence: string | null;
};

export type NoteKind = "note" | "theory" | "question" | "annotation";
export type Note = { id: string; kind: NoteKind; text: string; links: string[] };

export type Attempt = {
  id: string;
  case_version: number;
  solved: boolean;
  hints: { level: number; text: string }[];
  can_request_hint: boolean;
  timeline: TimelineEntry[];
  notes: Note[];
  notebook_revision: number;
  accusation_work: AccusationWork;
  prior_verdicts: Verdict[];
  leads: Lead[];
  evidence: EvidenceRef[];
  witnesses: Witness[];
};

export type CaseFile = {
  title: string;
  incident: string;
  resume_notice: string;
  save_policy: { deletion_contact: string | null } | null;
};
export type Staff = "mara" | "elias" | "jo";

type Sources = { sources: string[] };
export type Claim = Sources & (
  | { kind: "removal_window"; after: string | null; by: string | null }
  | { kind: "remover_on_roster" }
  | { kind: "at_location"; person: Staff | null; location: string | null; start: string | null; end: string | null }
  | { kind: "public_door_opening"; time: string | null }
  | { kind: "incident_photo_by"; person: Staff | null }
);
export type Draft = { suspect: Staff | null; claims: Claim[] };
export type AccusationWork = { revision: number; draft: Draft; prose: string };
export type Verdict = {
  status: "supported" | "unsupported" | "inconclusive";
  gap: string | null;
  claim_index: number | null;
};

export class ApiError extends Error {
  constructor(readonly status: number, message: string) {
    super(message);
  }
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, init);
  if (!response.ok) {
    const data: { detail?: unknown } = await response.json().catch(() => ({}));
    const detail = typeof data.detail === "string" ? data.detail : "Review the fields and try again.";
    throw new ApiError(response.status, detail);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export function send<T>(path: string, body?: object): Promise<T> {
  return request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
}

export function patchWork<T>(body: object): Promise<T> {
  return request("/attempt/work", {
    method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
}

export function command(attempt: Attempt) {
  return { attempt_id: attempt.id, case_version: attempt.case_version };
}

export const names: Record<Staff, string> = {
  mara: "Mara Vale",
  elias: "Elias Reed",
  jo: "Jo Bell",
};

export const claimLabels: Record<Claim["kind"], string> = {
  removal_window: "Removal time window",
  remover_on_roster: "Remover was registered",
  at_location: "Person at a location",
  public_door_opening: "Public door opened",
  incident_photo_by: "Staff photo filed by",
};
