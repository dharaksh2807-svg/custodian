import { useEffect, useState } from "react";
import {
  API_BASE,
  fetchPortableCase,
  fetchPortableCases,
} from "../../api/client";
import type { PortableAssessment, PortableCase } from "../../types/api";
import { formatDateTimeUtc, humanizeCode, shortId } from "../../lib/format";
import {
  Button,
  EmptyState,
  Icons,
  LoadingRow,
  Notice,
  Panel,
  StatusMark,
  Tag,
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
    <Panel className="p-5 sm:p-6 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="text-[15.5px] font-semibold tracking-[-0.015em] text-[#17212B]">
            Portable snapshot investigations
          </h2>
          <p className="mt-0.5 text-xs text-[#576675]">
            Owner-ingested offline evidence bundles evaluated deterministically
            with zero external model requests.
          </p>
        </div>
        <Tag>Offline deterministic</Tag>
      </div>

      {error && (
        <Notice tone="error" role="alert">
          {error}
        </Notice>
      )}

      {cases === null && !error && (
        <LoadingRow label="Checking imported portable snapshots…" />
      )}

      {cases && !error && cases.length === 0 && (
        <EmptyState
          title="No portable snapshots have been imported."
          description="Cases are loaded through Import Incident or the local CLI into the Custodian metadata database. Zero snapshots are currently stored in this environment."
        />
      )}

      {cases && cases.length > 0 && (
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {cases.map((c) => {
            const active = selected === c.case_id;
            return (
              <div key={c.case_id}>
                <Button
                  variant={active ? "primary" : "default"}
                  className="w-full justify-start font-mono text-xs"
                  onClick={() => setSelected(c.case_id)}
                >
                  {c.playbook} · {c.provenance} · {c.outcome} ·{" "}
                  {shortId(c.case_id)}
                </Button>
                {c.created_at && (
                  <p className="mt-1 px-1 text-[10.5px] text-[#576675]">
                    {formatDateTimeUtc(c.created_at)}
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}

      {selected && !report && !error && (
        <LoadingRow label="Loading snapshot assessment…" />
      )}

      {report && selected && (
        <div className="space-y-3 rounded-lg border border-[#DDE3EA] bg-[#F8FAFB] p-4 text-xs">
          <div className="flex flex-wrap items-center gap-2.5">
            <StatusMark
              variant="tag"
              tone={report.outcome === "diagnosed" ? "ok" : "warn"}
            >
              {report.outcome}
            </StatusMark>
            <Tag>{humanizeCode(report.provenance)}</Tag>
            <Tag>{humanizeCode(report.execution_mode)}</Tag>
          </div>
          <p className="text-[13.5px] font-medium text-[#17212B]">
            {report.root_cause
              ? `Bound ${report.root_cause.check_kind} precondition failed at ${report.root_cause.component}.`
              : "No selected verified cause."}
          </p>
          <p className="text-[#455464] tabular-nums">
            {report.provenance} · {report.execution_mode} · host confidence{" "}
            {report.confidence.candidates[0]?.score ?? 0}/100 ·{" "}
            {report.usage.tool_calls} tools · {report.usage.provider_requests}{" "}
            provider requests · {report.usage.latency_ms} ms
          </p>
          <details className="rounded-md border border-[#DDE3EA] bg-white px-3 py-2">
            <summary className="flex cursor-pointer items-center gap-1.5 font-medium text-[#455464]">
              <span
                className="details-chevron text-[#758494] transition-transform duration-150"
                aria-hidden="true"
              >
                {Icons.chevronRight}
              </span>
              Impact, evidence limits &amp; confidence gates
            </summary>
            <pre className="mt-2 max-h-72 overflow-auto text-[11px] text-[#17212B]">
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
          <details>
            <summary className="cursor-pointer font-medium">
              Evidence, hypotheses, missing evidence and trace
            </summary>
            <pre className="mt-2 max-h-96 overflow-auto whitespace-pre-wrap break-all text-xs">
              {JSON.stringify(report, null, 2)}
            </pre>
          </details>
          <a
            className="text-[#0F6A6E] underline"
            href={`${API_BASE}/portable/${selected}/trace`}
            download
          >
            Download trace
          </a>
          <nav
            className="flex flex-wrap gap-4 pt-1 font-medium text-[#0F6A6E]"
            aria-label="Snapshot exports"
          >
            <a
              className="inline-flex items-center gap-1 hover:underline"
              href={`${API_BASE}/portable/${selected}`}
              download
            >
              {Icons.download}
              JSON and evidence trace
            </a>
            <a
              className="inline-flex items-center gap-1 hover:underline"
              href={`${API_BASE}/portable/${selected}/report.txt`}
              download
            >
              {Icons.download}
              Readable snapshot report
            </a>
          </nav>
        </div>
      )}
    </Panel>
  );
}
