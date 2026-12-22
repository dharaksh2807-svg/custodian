import { useEffect, useState } from "react";
import { API_BASE } from "../api/client";
import { Badge, Button, Card } from "../components/ui/primitives";

type Case = {
  case_id: string;
  provenance: string;
  outcome: string;
  playbook: string;
};
type Assessment = {
  outcome: string;
  execution_mode: string;
  provenance: string;
  root_cause: { component: string; check_kind: string } | null;
  confidence: { candidates: { score: number; blocking_gates: string[] }[] };
  impact: Record<string, unknown>;
  limitations: string[];
  usage: { tool_calls: number; provider_requests: number; latency_ms: number };
};

export function PortableCases() {
  const [cases, setCases] = useState<Case[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [report, setReport] = useState<Assessment | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const response = await fetch(`${API_BASE}/portable`, {
          signal: controller.signal,
        });
        if (!response.ok) throw new Error("unavailable");
        const value = (await response.json()) as { items: Case[] };
        if (!controller.signal.aborted) setCases(value.items ?? []);
      } catch {
        if (!controller.signal.aborted)
          setError("Portable snapshots are unavailable.");
      }
    }
    void load();
    return () => controller.abort();
  }, []);
  useEffect(() => {
    if (!selected) return;
    const controller = new AbortController();
    setReport(null);
    async function load() {
      try {
        const response = await fetch(`${API_BASE}/portable/${selected}`, {
          signal: controller.signal,
        });
        if (!response.ok) throw new Error("unavailable");
        const value = (await response.json()) as Assessment;
        if (!controller.signal.aborted) {
          setReport(value);
          setError(null);
        }
      } catch {
        if (!controller.signal.aborted)
          setError("The selected snapshot is unavailable.");
      }
    }
    void load();
    return () => controller.abort();
  }, [selected]);
  return (
    <Card>
      <h2 className="text-lg font-semibold">
        Portable snapshot investigations
      </h2>
      <p className="mt-2 text-xs text-slate-400">
        Owner-ingested evidence · deterministic host assessment · zero provider
        requests
      </p>
      {error && (
        <p className="mt-3 text-amber-200" role="status">
          {error}
        </p>
      )}
      {!error && cases.length === 0 && (
        <p className="mt-3 text-sm text-slate-400">
          No portable snapshots have been imported.
        </p>
      )}
      <ul className="mt-3 flex flex-wrap gap-3">
        {cases.map((c) => (
          <li key={c.case_id}>
            <Button onClick={() => setSelected(c.case_id)}>
              {c.playbook} · {c.provenance} · {c.outcome} ·{" "}
              {c.case_id.slice(0, 8)}
            </Button>
          </li>
        ))}
      </ul>
      {selected && !report && !error && (
        <p role="status">Loading snapshot assessment…</p>
      )}
      {report && (
        <div className="mt-4 space-y-3 text-sm">
          <Badge tone={report.outcome === "diagnosed" ? "ok" : "warn"}>
            {report.outcome}
          </Badge>
          <p>
            {report.root_cause
              ? `Bound ${report.root_cause.check_kind} precondition failed at ${report.root_cause.component}.`
              : "No selected verified cause."}
          </p>
          <p>
            {report.provenance} · {report.execution_mode} · host confidence{" "}
            {report.confidence.candidates[0]?.score ?? 0}/100
          </p>
          <p>
            {report.usage.tool_calls} tools · {report.usage.provider_requests}{" "}
            provider requests · {report.usage.latency_ms} ms
          </p>
          <details>
            <summary>Impact, evidence limits and confidence gates</summary>
            <pre className="mt-3 overflow-auto text-xs">
              {JSON.stringify(
                {
                  impact: report.impact,
                  confidence: report.confidence,
                  limitations: report.limitations,
                },
                null,
                2,
              )}
            </pre>
          </details>
          <nav
            className="flex flex-wrap gap-4 text-sky-300 underline"
            aria-label="Snapshot exports"
          >
            <a href={`${API_BASE}/portable/${selected}`} download>
              JSON and evidence trace
            </a>
            <a href={`${API_BASE}/portable/${selected}/report.txt`} download>
              Readable snapshot report
            </a>
          </nav>
        </div>
      )}
    </Card>
  );
}
