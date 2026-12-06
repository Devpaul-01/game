import { useEffect, useState } from "react";

import { ApiError, command, request, send } from "./api";
import type { Attempt, EvidenceCard, EvidenceRef } from "./api";
import { RecordCard } from "./RecordCard";

type Source = EvidenceRef & { opened: boolean };
type Result = {
  run_number: number;
  revision: number;
  current: boolean;
  outcome: "one_history" | "same_remover_multiple_histories" | "different_remover_possible" | "inconclusive";
  same_remover_variation: boolean;
  timing_can_vary: boolean;
  can_compare: boolean;
};
type Workspace = {
  experiment_id: string;
  revision: number;
  sources: { source: Source; retained: boolean; used_in_proof: boolean }[];
  result: Result | null;
  previous_results: Result[];
};
type Explanation = {
  explanation: string;
  sources: { source: Source; retained: boolean; supports_unique_remover: boolean; supporting_observation: string | null }[];
};
type Comparison = {
  original_remover: string;
  possible_remover: string;
  rows: { field: string; happened: string; could_have_happened: string }[];
  retained_source_checks: { source: Source; status: string }[];
};
type Detail = { number: number } & (
  | { kind: "explanation"; data: Explanation }
  | { kind: "comparison"; data: Comparison }
);

const endpoint = "/attempt/editor";
const outcomes: Record<Result["outcome"], string> = {
  one_history: "The retained evidence allows one modeled history.",
  same_remover_multiple_histories: "The original remover is still the only possibility.",
  different_remover_possible: "A different remover fits the retained evidence.",
  inconclusive: "The analysis could not finish. Run the experiment again to retry.",
};
const comparisonFields: Record<string, string> = {
  removal_time: "Removal time",
  handling_access: "Access to the display",
  possible_remover_at_removal: "Possible remover’s whereabouts",
};

function HistoryComparison({ data }: { data: Comparison }) {
  return <section className="experiment-detail" aria-labelledby="comparison-title">
    <h4 id="comparison-title">Verified comparison</h4>
    <table className="history-comparison">
      <thead><tr><th scope="col">Event</th><th scope="col">What happened</th><th scope="col">What could have happened</th></tr></thead>
      <tbody>
        <tr><th scope="row">Remover</th><td>{data.original_remover}</td><td>{data.possible_remover}</td></tr>
        {data.rows.map((row) => <tr key={row.field}>
          <th scope="row">{comparisonFields[row.field]}</th><td>{row.happened}</td><td>{row.could_have_happened}</td>
        </tr>)}
      </tbody>
    </table>
    <h4>Retained evidence</h4>
    <ul>{data.retained_source_checks.map(({ source, status }) => <li key={source.id}>{source.title} · {status}</li>)}</ul>
  </section>;
}

export function AmbiguityEditor({ attempt }: { attempt: Attempt }) {
  const [workspace, setWorkspace] = useState<Workspace>();
  const [detail, setDetail] = useState<Detail>();
  const [card, setCard] = useState<EvidenceCard>();
  const [pending, setPending] = useState(false);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    let active = true;
    void send<Workspace>(endpoint, command(attempt)).then((value) => {
      if (active) setWorkspace(value);
    }).catch((error: unknown) => {
      if (active) setProblem(error instanceof Error ? error.message : "The editor is unavailable.");
    });
    return () => { active = false; };
  }, [attempt]);

  async function perform(task: () => Promise<void>) {
    if (pending) return;
    setPending(true);
    setProblem("");
    try {
      await task();
    } catch (error) {
      setProblem(error instanceof Error ? error.message : "Try again in a moment.");
      if (error instanceof ApiError && error.status === 409) {
        const latest = await send<Workspace>(endpoint, command(attempt)).catch(() => undefined);
        if (latest) {
          setWorkspace(latest);
          setDetail(undefined);
        }
      }
    } finally {
      setPending(false);
    }
  }

  function showResult(result: Result) {
    const getDetail = (kind: Detail["kind"]) => void perform(async () => {
      const path = `${endpoint}/${workspace?.experiment_id}/runs/${result.run_number}/${kind}`;
      const number = result.run_number;
      setDetail(kind === "explanation"
        ? { number, kind, data: await request<Explanation>(path) }
        : { number, kind, data: await request<Comparison>(path) });
    });
    return <>
      <p>{outcomes[result.outcome]}</p>
      {result.same_remover_variation && <p>Some details of the original remover’s history can vary.</p>}
      {result.timing_can_vary && <p>The exact removal time can vary.</p>}
      <div className="actions">
        <button className="secondary" disabled={pending} onClick={() => getDetail("explanation")}>Show why</button>
        {result.can_compare && <button className="secondary" disabled={pending}
          onClick={() => getDetail("comparison")}>Compare histories</button>}
      </div>
      {detail?.number === result.run_number && (detail.kind === "comparison"
        ? <HistoryComparison data={detail.data} />
        : <section className="experiment-detail" aria-label="Analysis explanation">
          <p>{detail.data.explanation}</p>
          <ul>{detail.data.sources.map(({ source, retained, supports_unique_remover, supporting_observation }) => <li key={source.id}>
            <strong>{source.title}</strong> · {retained ? "Retained" : "Set aside"}
            {supports_unique_remover && <span> · Helps rule out other removers</span>}
            {supporting_observation && <p>{supporting_observation}</p>}
          </li>)}</ul>
        </section>)}
    </>;
  }

  const experiment = workspace && { ...command(attempt), experiment_id: workspace.experiment_id };
  return <section aria-labelledby="editor-title">
    <h2 id="editor-title">Ambiguity editor</h2>
    <p>Set evidence aside and test what the remaining sources can prove.</p>
    {problem && <p className="message" role="alert">{problem}</p>}
    {!workspace && !problem && <p role="status">Opening experiment…</p>}
    {!workspace && problem && <button onClick={() => void perform(async () => {
      setWorkspace(await send<Workspace>(endpoint, command(attempt)));
    })} disabled={pending}>Retry opening editor</button>}
    {workspace && experiment && <div className="desk">
      <section aria-labelledby="editor-evidence-title">
        <h3 id="editor-evidence-title">Evidence selection</h3>
        <ul className="experiment-sources">
          {workspace.sources.map(({ source, retained, used_in_proof }) => <li key={source.id}>
            <label className="citation">
              <input type="checkbox" checked={retained} disabled={pending} onChange={(event) => {
                const checked = event.currentTarget.checked;
                const selection = workspace.sources.filter((row) => row.source.id === source.id ? checked : row.retained);
                void perform(async () => {
                  setWorkspace(await send<Workspace>(`${endpoint}/selection`, {
                    ...experiment, revision: workspace.revision, retained: selection.map((row) => row.source.id),
                  }));
                  setDetail(undefined);
                });
              }} />
              {source.title}
            </label>
            {used_in_proof && <span className="source">Used in your proof</span>}
            <button className="secondary" disabled={pending} onClick={() => void perform(async () => {
              const opened = await send<{ workspace: Workspace; card: EvidenceCard }>(`${endpoint}/sources/${source.id}`, experiment);
              setWorkspace(opened.workspace);
              setCard(opened.card);
              setDetail(undefined);
            })}>{source.opened ? "Read" : "Open"} {source.title}</button>
          </li>)}
        </ul>
        <button disabled={pending} onClick={() => void perform(async () => {
          setWorkspace(await send<Workspace>(`${endpoint}/runs`, { ...experiment, revision: workspace.revision }));
          setDetail(undefined);
        })}>Run experiment</button>
      </section>
      <div>
        <section aria-labelledby="editor-result-title">
          <h3 id="editor-result-title">Current result</h3>
          {workspace.result
            ? <div aria-live="polite">{showResult(workspace.result)}</div>
            : <p role="status">Run the experiment to analyze this selection.</p>}
        </section>
        {workspace.previous_results.length > 0 && <section className="experiment-detail" aria-label="Previous results">
          <h4>Previous results</h4>
          {workspace.previous_results.map((result) => <details key={result.run_number}>
            <summary>Run {result.run_number}</summary>{showResult(result)}
          </details>)}
        </section>}
      </div>
      {card && <section aria-label="Editor evidence card">
        <RecordCard card={card} />
        <button className="secondary" onClick={() => setCard(undefined)}>Close record</button>
      </section>}
    </div>}
  </section>;
}
