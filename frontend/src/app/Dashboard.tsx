import { useEffect, useState } from "react";
import { API_BASE, ApiClientError } from "../api/client";
import { PortableCases } from "./PortableCases";
import { Badge, Button, Card } from "../components/ui/primitives";

type Incident = {
  incident_id: string;
  title: string;
  severity: string;
  state: string;
  component_id: string;
  metric_name: string;
  observed: number;
  baseline: number | null;
  investigation_id: string | null;
  investigation_state: string | null;
  opened_at: string;
};
type Report = {
  outcome: string;
  root_cause: { component_id: string; statement: string } | null;
  confidence: { score: number; explanation: string; breakdown: unknown };
  severity: string;
  missing_evidence: string[];
  limitations: string[];
  causal_chain: {
    from_component: string;
    to_component: string;
    relation: string;
  }[];
  alternatives: { hypothesis_id: string; statement: string; status: string }[];
  usage: {
    requests: number;
    tool_calls: number;
    input_tokens: number | null;
    output_tokens: number | null;
    time_ms: number;
    provider_mode: string;
    prompt_version: string;
  };
};
type Impact = {
  severity: string;
  severity_basis: string;
  observed_populations: {
    component_id: string;
    input_count: number;
    output_count: number;
    rejected_count: number;
    backlog_count: number;
    evidence_ids: string[];
  }[];
  potential_downstream: string[];
  dependencies: {
    upstream_id: string;
    downstream_id: string;
    evidence_ids: string[];
  }[];
};
type Claim = {
  claim_id: string;
  state: string;
  reason: string;
  statement: string;
  evidence_ids: string[];
};
type Export = {
  investigation: { state: string; termination_code: string | null };
  verification: {
    verification_id: string;
    result: { report: Report; claims: Claim[] };
  }[];
  evidence: {
    evidence_id: string;
    fact_kind: string;
    source_group: string;
    completeness: string;
    retrieved_at: string;
    facts: unknown;
  }[];
  trace: {
    seq: number;
    occurred_at: string;
    event_type: string;
    safe_payload: unknown;
  }[];
};
type Platform = {
  status: string;
  synthetic: boolean;
  freshness_seconds?: number;
  source_storage_bytes?: number;
  metrics: Record<string, unknown>[];
};

async function read<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    signal,
    headers: { Accept: "application/json" },
  });
  if (!response.ok)
    throw new ApiClientError(
      `Data unavailable (HTTP ${response.status})`,
      response.status,
    );
  return (await response.json()) as T;
}

function EvidenceLinks({ ids }: { ids: string[] }) {
  return (
    <div className="mt-2 space-y-1">
      {ids.map((id) => (
        <a
          className="block break-all font-mono text-xs text-sky-300 underline"
          href={`#evidence-${id}`}
          key={id}
          onClick={() =>
            document.getElementById(`evidence-${id}`)?.setAttribute("open", "")
          }
        >
          {id}
        </a>
      ))}
    </div>
  );
}

function Details({ job }: { job: string }) {
  const [data, setData] = useState<Export | null>(null);
  const [impact, setImpact] = useState<Impact | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    setData(null);
    setImpact(null);
    setError(null);
    let inFlight = false;
    async function load() {
      if (inFlight) return;
      inFlight = true;
      try {
        const value = await read<Export>(
          `/investigations/${job}/export`,
          controller.signal,
        );
        if (!controller.signal.aborted) {
          setData(value);
          setError(null);
          try {
            const context = await read<Impact>(
              `/investigations/${job}/impact`,
              controller.signal,
            );
            if (!controller.signal.aborted) setImpact(context);
          } catch {
            if (!controller.signal.aborted) setImpact(null);
          }
        }
      } catch {
        if (!controller.signal.aborted)
          setError("Investigation details are unavailable.");
      } finally {
        inFlight = false;
      }
    }
    void load();
    const timer = setInterval(() => void load(), 15000);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [job]);
  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p role="status">Loading captured investigation…</p>;
  const verified = data.verification.at(-1);
  const report = verified?.result.report;
  const diagnosed =
    report?.outcome === "diagnosed" && report.root_cause !== null;
  return (
    <div className="space-y-5">
      <Card>
        <div className="flex flex-wrap justify-between gap-3">
          <h3 className="text-xl font-semibold">Investigation summary</h3>
          <Badge tone={diagnosed ? "ok" : "warn"}>
            {report?.outcome ?? "Unverified"}
          </Badge>
        </div>
        <p className="mt-4 text-lg">
          {diagnosed
            ? report.root_cause?.statement
            : "No selected verified root cause."}
        </p>
        <dl className="mt-5 grid gap-4 text-sm sm:grid-cols-3">
          <div>
            <dt className="text-slate-400">Root-cause component</dt>
            <dd>
              {diagnosed ? report.root_cause?.component_id : "Unestablished"}
            </dd>
          </div>
          <div>
            <dt className="text-slate-400">Host confidence</dt>
            <dd>
              {report
                ? `${report.confidence.score}/100 · heuristic`
                : "Unverified"}
            </dd>
          </div>
          <div>
            <dt className="text-slate-400">Original execution</dt>
            <dd>{data.investigation.state}</dd>
          </div>
        </dl>
        <p className="mt-4 text-xs text-slate-400">
          The latest immutable assessment is shown. Original execution state and
          earlier assessments remain preserved.
        </p>
        <p className="mt-2 text-xs text-amber-200">
          Read-only advisory boundary. Human review required. No remediation
          applied.
        </p>
        <nav
          aria-label="Investigation exports"
          className="mt-5 flex flex-wrap gap-4 text-sm text-sky-300 underline"
        >
          <a href={`/?investigation=${job}`}>Permalink</a>
          <a
            href={`${API_BASE}/investigations/${job}/export`}
            download={`${job}.json`}
          >
            JSON package
          </a>
          {report && (
            <a
              href={`${API_BASE}/investigations/${job}/report.txt`}
              download={`${job}.txt`}
            >
              Readable report
            </a>
          )}
          <a
            href={`${API_BASE}/investigations/${job}/trace`}
            download={`${job}-trace.json`}
          >
            Trace export
          </a>
        </nav>
      </Card>
      {report && (
        <>
          <Card>
            <h3 className="font-semibold">
              Observed dependency and causal chain
            </h3>
            {report.causal_chain.length ? (
              <ol className="mt-3 flex flex-wrap gap-3">
                {report.causal_chain.map((edge, i) => (
                  <li
                    className="rounded border border-slate-700 p-3 text-sm"
                    key={i}
                  >
                    {edge.from_component} → {edge.to_component}
                    <span className="block text-xs text-slate-400">
                      {edge.relation} · inferred
                    </span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="mt-3 text-sm text-slate-400">
                No qualified causal chain.
              </p>
            )}
          </Card>
          <Card>
            <h3 className="font-semibold">Impact and uncertainty</h3>
            <p className="mt-3 text-sm">
              Business cost, SLA policy, ownership and the earliest causal
              failure are unknown without corresponding evidence.
            </p>
            {impact && (
              <>
                <p className="mt-3 text-sm">
                  Detector severity {impact.severity} · {impact.severity_basis}
                </p>
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  {impact.observed_populations.map((p, i) => (
                    <div
                      className="rounded border border-slate-700 p-3 text-sm"
                      key={i}
                    >
                      <strong>{p.component_id}</strong>
                      <p>
                        {p.input_count} input · {p.output_count} output ·{" "}
                        {p.rejected_count} rejected · {p.backlog_count} backlog
                      </p>
                      <EvidenceLinks ids={p.evidence_ids} />
                    </div>
                  ))}
                </div>
                <p className="mt-3 text-sm">
                  Potential downstream spread{" "}
                  {impact.potential_downstream.join(" → ") ||
                    "No retrieved downstream path"}
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  Counts retain their captured window scope. Reachability alone
                  does not prove impact.
                </p>
              </>
            )}
            <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-amber-200">
              {report.missing_evidence.map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
            <details className="mt-3">
              <summary>Limitations and host confidence contributions</summary>
              <p className="mt-2 text-sm">{report.confidence.explanation}</p>
              <pre className="mt-3 overflow-auto text-xs">
                {JSON.stringify(
                  {
                    contributions: report.confidence.breakdown,
                    limitations: report.limitations,
                  },
                  null,
                  2,
                )}
              </pre>
            </details>
          </Card>
          <Card>
            <h3 className="font-semibold">Alternative hypotheses</h3>
            <ul className="mt-3 space-y-3 text-sm">
              {report.alternatives.map((a) => (
                <li key={a.hypothesis_id}>
                  <Badge>{a.status}</Badge> {a.statement}
                </li>
              ))}
            </ul>
          </Card>
          <Card>
            <h3 className="font-semibold">Actual execution usage</h3>
            <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-3">
              <div>
                <dt className="text-slate-400">Provider requests / tools</dt>
                <dd>
                  {report.usage.requests} / {report.usage.tool_calls}
                </dd>
              </div>
              <div>
                <dt className="text-slate-400">Input / output tokens</dt>
                <dd>
                  {report.usage.input_tokens ?? "unknown"} /{" "}
                  {report.usage.output_tokens ?? "unknown"}
                </dd>
              </div>
              <div>
                <dt className="text-slate-400">Execution time</dt>
                <dd>{(report.usage.time_ms / 1000).toFixed(2)} s</dd>
              </div>
            </dl>
            <p className="mt-3 text-xs text-slate-400">
              {report.usage.provider_mode} · {report.usage.prompt_version}
            </p>
          </Card>
          <Card>
            <details>
              <summary>Material claim decisions</summary>
              <ul className="mt-3 space-y-3 text-sm">
                {verified.result.claims.map((claim) => (
                  <li key={claim.claim_id}>
                    <Badge>{claim.state}</Badge> {claim.statement}
                    <p className="text-xs text-slate-400">{claim.reason}</p>
                    <EvidenceLinks ids={claim.evidence_ids} />
                  </li>
                ))}
              </ul>
            </details>
          </Card>
        </>
      )}
      <Card>
        <h3 className="font-semibold">Captured evidence</h3>
        {data.evidence.map((e) => (
          <details
            className="mt-3 rounded border border-slate-800 p-3 text-sm"
            key={e.evidence_id}
            id={`evidence-${e.evidence_id}`}
          >
            <summary>
              {e.fact_kind} · {e.completeness}
              <span className="block break-all font-mono text-xs text-slate-400">
                {e.evidence_id}
              </span>
            </summary>
            <pre className="mt-3 max-h-96 overflow-auto text-xs">
              {JSON.stringify(e.facts, null, 2)}
            </pre>
          </details>
        ))}
      </Card>
      <Card>
        <h3 className="font-semibold">Investigation timeline</h3>
        <ol className="mt-4 space-y-3 border-l border-slate-700 pl-4 text-sm">
          {data.trace.map((e) => (
            <li key={e.seq}>
              <span className="text-xs text-slate-400">{e.occurred_at}</span>
              <details>
                <summary>
                  {e.seq} · {e.event_type}
                </summary>
                <pre className="overflow-auto text-xs">
                  {JSON.stringify(e.safe_payload, null, 2)}
                </pre>
              </details>
            </li>
          ))}
        </ol>
      </Card>
    </div>
  );
}

export function Dashboard() {
  const [incidents, setIncidents] = useState<Incident[] | null>(null);
  const [platform, setPlatform] = useState<Platform | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(() => {
    const value = new URLSearchParams(location.search).get("investigation");
    return value && /^[a-f0-9-]{36}$/i.test(value) ? value : null;
  });
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let inFlight = false;
    async function load() {
      if (inFlight) return;
      inFlight = true;
      try {
        const [items, health] = await Promise.all([
          read<{ items: Incident[] }>("/incidents", controller.signal),
          read<Platform>("/platform", controller.signal),
        ]);
        if (!controller.signal.aborted) {
          setIncidents(items.items);
          setSelected(
            (current) =>
              current ??
              items.items.find((item) => item.investigation_id)
                ?.investigation_id ??
              null,
          );
          setPlatform(health);
          setError(null);
        }
      } catch {
        if (!controller.signal.aborted)
          setError(
            "Live incident data is unavailable. Previously loaded data may be stale.",
          );
      } finally {
        inFlight = false;
      }
    }
    void load();
    const timer = setInterval(() => void load(), 15000);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [refresh]);
  return (
    <div className="space-y-5">
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-semibold">Live platform</h2>
          <Button onClick={() => setRefresh((n) => n + 1)}>
            Refresh incidents
          </Button>
        </div>
        <p className="mt-2 text-xs text-slate-400">
          Synthetic LogiFlow · read-only observations · refresh every 15 seconds
        </p>
        {error && (
          <p className="mt-3 text-amber-200" role="status">
            {error}
          </p>
        )}
        {!platform && !error && <p role="status">Loading live observations…</p>}
        {platform && (
          <>
            <div className="mt-4 flex flex-wrap items-center gap-5 text-sm">
              <Badge tone={platform.status === "healthy" ? "ok" : "warn"}>
                {platform.status}
              </Badge>
              <span>
                Freshness {platform.freshness_seconds?.toFixed(1) ?? "unknown"}{" "}
                s
              </span>
              <span>
                Source storage{" "}
                {platform.source_storage_bytes
                  ? `${(platform.source_storage_bytes / 1000000).toFixed(1)} MB`
                  : "unknown"}
              </span>
            </div>
            <details className="mt-4 text-sm">
              <summary>Actual window metrics</summary>
              <pre className="mt-3 overflow-auto text-xs">
                {JSON.stringify(platform.metrics, null, 2)}
              </pre>
            </details>
          </>
        )}
      </Card>
      <div className="grid items-start gap-5 lg:grid-cols-[320px_minmax(0,1fr)]">
        <Card>
          <h2 className="text-lg font-semibold">Detected incidents</h2>
          {incidents?.length === 0 && (
            <p className="mt-3 text-sm text-slate-400">
              No detected incidents in this page.
            </p>
          )}
          <ul className="mt-4 max-h-[70vh] divide-y divide-slate-800 overflow-y-auto pr-2">
            {incidents?.map((i) => (
              <li
                data-investigation={i.investigation_id ?? undefined}
                className="flex flex-wrap items-center justify-between gap-4 py-4"
                key={i.incident_id}
              >
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={i.severity === "high" ? "error" : "warn"}>
                      {i.severity}
                    </Badge>
                    <h3 className="break-words font-medium">{i.title}</h3>
                  </div>
                  <p className="mt-2 text-xs text-slate-400">
                    Detected at {i.component_id} · {i.metric_name} {i.observed}{" "}
                    · baseline {i.baseline ?? "unknown"}
                  </p>
                  <p className="mt-1 text-xs text-slate-400">
                    {i.investigation_state ?? "Awaiting investigation"}
                  </p>
                </div>
                {i.investigation_id && (
                  <Button onClick={() => setSelected(i.investigation_id)}>
                    Review investigation
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </Card>
        {selected ? (
          <Details key={selected} job={selected} />
        ) : (
          <Card>
            <p>Select an investigated incident to review its evidence.</p>
          </Card>
        )}
      </div>
      <PortableCases />
    </div>
  );
}
