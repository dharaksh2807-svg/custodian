import { useEffect, useState } from "react";
import { API_BASE, fetchPortableCase, fetchPortableCases } from "../../api/client";
import type { PortableAssessment, PortableCase } from "../../types/api";
import { formatDateTimeUtc, humanizeCode, shortId } from "../../lib/format";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  LoadingBlock,
} from "../../components/ui/primitives";

export function PortableCases() {
  const [cases, setCases] = useState<PortableCase[] | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [report, setReport] = useState<PortableAssessment | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const value = await fetchPortableCases(controller.signal);
        if (!controller.signal.aborted) {
          setCases(value.items ?? []);
          setError(null);
        }
      } catch {
        if (!controller.signal.aborted) {
          setCases([]);
          setError("Portable snapshots are unavailable.");
        }
      }
    }
    void load();
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!selected) return;
    const caseId = selected;
    const controller = new AbortController();
    setReport(null);
    async function load() {
      try {
        const value = await fetchPortableCase(caseId, controller.signal);
        if (!controller.signal.aborted) {
          setReport(value);
          setError(null);
        }
      } catch {
        if (!controller.signal.aborted) {
          setError("The selected snapshot is unavailable.");
        }
      }
    }
    void load();
    return () => controller.abort();
  }, [selected]);

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-slate-50">
            Portable snapshot investigations
          </h3>
          <p className="mt-0.5 text-xs text-slate-400">
            Owner-ingested offline evidence bundles · Deterministic host
            assessment · Zero external provider requests
          </p>
        </div>
        <Badge tone="warn">Offline demonstration</Badge>
      </div>

      {error && <ErrorBanner message={error} />}

      {cases === null && !error && (
        <LoadingBlock label="Checking imported portable snapshots…" />
      )}

      {cases && !error && cases.length === 0 && (
        <EmptyState
          title="No portable snapshots have been imported."
          description="Portable offline cases are loaded explicitly via the owner CLI into the metadata database. None are currently imported in this environment."
        />
      )}

      {cases && cases.length > 0 && (
        <ul className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {cases.map((c) => {
            const active = selected === c.case_id;
            return (
              <li key={c.case_id}>
                <Button
                  variant={active ? "primary" : "default"}
                  className="w-full justify-between text-left"
                  onClick={() => setSelected(c.case_id)}
                >
                  <span className="truncate font-mono text-xs">
                    {c.playbook} · {c.provenance} · {c.outcome} ·{" "}
                    {shortId(c.case_id)}
                  </span>
                </Button>
                {c.created_at && (
                  <p className="mt-1 px-1 text-[10px] text-slate-500">
                    {formatDateTimeUtc(c.created_at)}
                  </p>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {selected && !report && !error && (
        <LoadingBlock label="Loading snapshot assessment…" />
      )}

      {report && selected && (
        <div className="space-y-3 rounded-xl border border-slate-800 bg-slate-950/50 p-4 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={report.outcome === "diagnosed" ? "ok" : "warn"}>
              {report.outcome}
            </Badge>
            <Badge tone="neutral">{humanizeCode(report.provenance)}</Badge>
            <Badge tone="neutral">{humanizeCode(report.execution_mode)}</Badge>
          </div>
          <p className="text-sm text-slate-100">
            {report.root_cause
              ? `Bound ${report.root_cause.check_kind} precondition failed at ${report.root_cause.component}.`
              : "No selected verified cause."}
          </p>
          <p className="text-slate-400">
            {report.provenance} · {report.execution_mode} · host confidence{" "}
            {report.confidence.candidates[0]?.score ?? 0}/100
          </p>
          <p className="text-slate-400 tabular-nums">
            {report.usage.tool_calls} tools · {report.usage.provider_requests}{" "}
            provider requests · {report.usage.latency_ms} ms
          </p>
          <details className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
            <summary className="cursor-pointer font-medium text-slate-300">
              Impact, evidence limits and confidence gates
            </summary>
            <pre className="mt-2 max-h-72 overflow-auto text-[11px] text-slate-300">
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
            className="flex flex-wrap gap-4 pt-1 text-sky-300 underline"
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
