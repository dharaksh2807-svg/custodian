import { useEffect, useState } from "react";
import {
  API_BASE,
  fetchInvestigationExport,
  fetchInvestigationImpact,
} from "../../api/client";
import type {
  EvidenceRecord,
  ImpactContext,
  InvestigationExport,
  TraceRecord,
} from "../../types/api";
import {
  copyToClipboard,
  formatDateTimeUtc,
  formatNumber,
  humanizeCode,
  parseConfidenceBreakdown,
  severityTone,
  shortId,
} from "../../lib/format";
import {
  Badge,
  Card,
  ErrorBanner,
  Icons,
  LoadingBlock,
  cn,
  type BadgeTone,
} from "../../components/ui/primitives";

type DetailTab = "summary" | "hypotheses" | "evidence" | "trace" | "json";

function summarizeEvidence(e: EvidenceRecord): string {
  const factsObj =
    e.facts && typeof e.facts === "object"
      ? (e.facts as Record<string, unknown>)
      : null;
  if (!factsObj) return "Captured observation record";
  const rows = Array.isArray(factsObj.facts) ? factsObj.facts : null;
  const rowCount =
    typeof factsObj.row_count === "number"
      ? factsObj.row_count
      : rows
        ? rows.length
        : null;
  const parts: string[] = [];
  if (rowCount !== null) parts.push(`${rowCount} ${rowCount === 1 ? "fact" : "facts"}`);
  if (e.component_id) parts.push(e.component_id);
  if (typeof factsObj.status === "string") parts.push(`status ${factsObj.status}`);
  if (e.truncated) parts.push("truncated");
  return parts.join(" · ") || "Captured observation record";
}

function summarizeTrace(t: TraceRecord): { label: string; tone: BadgeTone; detail: string | null } {
  const p =
    t.safe_payload && typeof t.safe_payload === "object"
      ? (t.safe_payload as Record<string, unknown>)
      : {};
  const tool = typeof p.tool === "string" ? p.tool : typeof p.name === "string" ? p.name : null;
  const status = typeof p.status === "string" ? p.status : typeof p.state === "string" ? p.state : null;
  const errCode = typeof p.error_code === "string" ? p.error_code : null;
  const httpStatus = typeof p.http_status === "number" ? p.http_status : null;
  const model = typeof p.model === "string" ? p.model : null;

  switch (t.event_type) {
    case "queued":
      return {
        label: "Queued",
        tone: "neutral",
        detail: typeof p.execution_class === "string" ? humanizeCode(p.execution_class) : null,
      };
    case "started":
      return {
        label: "Started",
        tone: "info",
        detail: typeof p.prompt_version === "string" ? `${p.prompt_version} (${String(p.provider_mode ?? "")})` : null,
      };
    case "tool_requested":
      return { label: "Tool requested", tone: "info", detail: tool };
    case "tool_result":
      return {
        label: "Tool result",
        tone: status === "error" ? "error" : status === "partial" ? "warn" : "ok",
        detail: [tool, status, typeof p.row_count === "number" ? `${p.row_count} rows` : null]
          .filter(Boolean)
          .join(" · ") || null,
      };
    case "provider_requested":
      return {
        label: "Provider request",
        tone: "info",
        detail: [model, typeof p.operation === "string" ? p.operation : null].filter(Boolean).join(" · ") || null,
      };
    case "provider_result":
      return {
        label: "Provider result",
        tone: errCode || (httpStatus && httpStatus >= 400) || status === "error" ? "error" : "ok",
        detail: [status, errCode, httpStatus ? `HTTP ${httpStatus}` : null].filter(Boolean).join(" · ") || null,
      };
    case "provider_retry":
      return { label: "Provider retry", tone: "warn", detail: errCode ?? status };
    case "budget_or_provider_stop":
      return { label: "Provider/budget stop", tone: "error", detail: errCode ?? (typeof p.reason === "string" ? humanizeCode(p.reason) : null) };
    case "terminal":
      return {
        label: "Terminal outcome",
        tone: status === "diagnosed" ? "ok" : "warn",
        detail: [status, typeof p.technical_status === "string" ? humanizeCode(p.technical_status) : null]
          .filter(Boolean)
          .join(" · ") || null,
      };
    default:
      return {
        label: humanizeCode(t.event_type),
        tone: "neutral",
        detail: typeof p.playbook === "string" ? `Playbook: ${p.playbook}` : typeof p.stage === "string" ? `Stage: ${p.stage}` : null,
      };
  }
}

export function IncidentDetail({ jobId }: { jobId: string }) {
  const [data, setData] = useState<InvestigationExport | null>(null);
  const [impact, setImpact] = useState<ImpactContext | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<DetailTab>("summary");
  const [highlightEvidence, setHighlightEvidence] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setData(null);
    setImpact(null);
    setError(null);
    setTab("summary");
    setHighlightEvidence(null);
    let inFlight = false;

    async function load() {
      if (inFlight) return;
      inFlight = true;
      try {
        const value = await fetchInvestigationExport(jobId, controller.signal);
        if (!controller.signal.aborted) {
          setData(value);
          setError(null);
          try {
            const context = await fetchInvestigationImpact(
              jobId,
              controller.signal,
            );
            if (!controller.signal.aborted) setImpact(context);
          } catch {
            if (!controller.signal.aborted) setImpact(null);
          }
        }
      } catch {
        if (!controller.signal.aborted) {
          setError("Investigation details are unavailable.");
        }
      } finally {
        inFlight = false;
      }
    }

    void load();
    const timer = setInterval(() => void load(), 15_000);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [jobId]);

  useEffect(() => {
    if (tab !== "evidence" || !highlightEvidence) return;
    const el = document.getElementById(`evidence-${highlightEvidence}`);
    if (el) {
      el.setAttribute("open", "");
      if (typeof el.scrollIntoView === "function") {
        el.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    }
  }, [tab, highlightEvidence]);

  function openEvidence(id: string) {
    setHighlightEvidence(id);
    setTab("evidence");
  }

  async function copy(val: string, key: string) {
    if (await copyToClipboard(val)) {
      setCopiedId(key);
      setTimeout(() => setCopiedId(null), 1600);
    }
  }

  if (error) return <ErrorBanner message={error} />;
  if (!data) return <LoadingBlock label="Loading captured investigation…" />;

  const verified = data.verification.at(-1);
  const report = verified?.result.report;
  const diagnosed =
    report?.outcome === "diagnosed" && report.root_cause !== null;
  const isRetrospective = Boolean(verified?.result.retrospective);
  const providerFailed =
    (data.provider ?? []).some(
      (p) =>
        p.status === "error" ||
        (p.error_code && /503|unavailable|timeout|rate/i.test(p.error_code)),
    ) ||
    data.trace.some((t) => t.event_type === "budget_or_provider_stop");

  const confidenceScore = report?.confidence.score ?? 0;
  const parsedConfidence = parseConfidenceBreakdown(report?.confidence.breakdown);

  const tabs: { id: DetailTab; label: string; count?: number }[] = [
    { id: "summary", label: "Summary" },
    {
      id: "hypotheses",
      label: "Claims & Rivals",
      count:
        (report?.alternatives.length ?? 0) + (verified?.result.claims.length ?? 0),
    },
    { id: "evidence", label: "Evidence", count: data.evidence.length },
    { id: "trace", label: "Trace", count: data.trace.length },
    { id: "json", label: "JSON" },
  ];

  const evidenceLinks = (ids: string[]) => (
    <div className="mt-2 flex flex-wrap gap-1.5">
      {ids.map((id) => (
        <a
          key={id}
          href={`#evidence-${id}`}
          onClick={(ev) => {
            ev.preventDefault();
            openEvidence(id);
          }}
          className="inline-flex items-center gap-1 rounded border border-sky-800/60 bg-sky-950/40 px-2 py-0.5 font-mono text-[10px] text-sky-300 transition hover:border-sky-600 hover:bg-sky-950/70"
          title={id}
        >
          ev:{shortId(id)}
        </a>
      ))}
    </div>
  );

  return (
    <div className="space-y-4">
      {/* One-Screen RCA Summary */}
      <Card className="space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-lg font-semibold text-slate-50">
                Investigation summary
              </h3>
              <Badge tone={diagnosed ? "ok" : providerFailed ? "error" : "warn"}>
                {report?.outcome ?? "Unverified"}
              </Badge>
              {report && (
                <Badge tone={severityTone(report.severity)}>
                  {report.severity} severity
                </Badge>
              )}
              {providerFailed && !diagnosed && (
                <Badge tone="error">Provider unavailable</Badge>
              )}
              {isRetrospective && (
                <Badge tone="info">Retrospective verification</Badge>
              )}
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Original execution:{" "}
              <span className="font-mono text-slate-200">
                {data.investigation.state}
              </span>
              {data.investigation.termination_code
                ? ` (${data.investigation.termination_code})`
                : ""}
              {" · "}
              {data.verification.length > 0
                ? `${data.verification.length} immutable verification${data.verification.length > 1 ? "s" : ""} recorded`
                : "No host verification yet"}
            </p>
          </div>
          <Badge tone="ok">{Icons.shield} Read-only advisory</Badge>
        </div>

        {/* What / Where / Why / Confidence one-screen grid */}
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-3.5">
            <p className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
              What happened &amp; why
            </p>
            <p className="mt-1.5 text-sm leading-6 text-slate-100">
              {diagnosed
                ? report?.root_cause?.statement
                : "No selected verified root cause."}
            </p>
            {!diagnosed && providerFailed && (
              <p className="mt-1.5 text-xs text-amber-200">
                The external synthesis provider failed or was unavailable before
                returning a verified draft. Custodian abstained truthfully rather
                than fabricating a cause.
              </p>
            )}
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="min-w-0 rounded-lg border border-slate-800 bg-slate-950/50 p-3.5">
              <p className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
                Root-cause component
              </p>
              <p className="mt-1.5 break-all font-mono text-sm font-semibold text-slate-100">
                {diagnosed ? report?.root_cause?.component_id : "Unestablished"}
              </p>
              <div className="mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-xs text-slate-400">
                {diagnosed && report?.root_cause?.mechanism_code && (
                  <span>
                    Mechanism: {humanizeCode(report.root_cause.mechanism_code)}
                  </span>
                )}
                {report?.domain && (
                  <span>Domain: {humanizeCode(report.domain)}</span>
                )}
              </div>
            </div>

            <div className="min-w-0 rounded-lg border border-slate-800 bg-slate-950/50 p-3.5">
              <p className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
                Host confidence
              </p>
              <p className="mt-1.5 text-sm font-semibold text-slate-100 tabular-nums">
                {report
                  ? `${report.confidence.score}/100 · heuristic`
                  : "Unverified"}
              </p>
              {report && (
                <>
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-800">
                    <div
                      className={cn(
                        "h-full rounded-full transition-all",
                        confidenceScore >= 80
                          ? "bg-emerald-500"
                          : confidenceScore >= 40
                            ? "bg-amber-500"
                            : "bg-slate-600",
                      )}
                      style={{
                        width: `${Math.max(confidenceScore > 0 ? 4 : 0, Math.min(100, confidenceScore))}%`,
                      }}
                    />
                  </div>
                  <p className="mt-1 text-[10px] text-slate-500">
                    Uncalibrated evidence heuristic ({report.confidence.band ?? "low"} band)
                  </p>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Compact execution usage strip */}
        {report && (
          <dl className="grid grid-cols-2 gap-3 rounded-lg border border-slate-800/70 bg-slate-950/35 px-3.5 py-3 text-xs sm:grid-cols-3">
            <div>
              <dt className="text-slate-500">Mode</dt>
              <dd className="mt-0.5 font-medium text-slate-200">
                {report.usage.provider_mode}
              </dd>
            </div>
            <div className="min-w-0">
              <dt className="text-slate-500">Model</dt>
              <dd className="mt-0.5 truncate font-mono text-slate-200">
                {report.usage.model_id ?? data.investigation.model_id ?? "—"}
              </dd>
            </div>
            <div className="min-w-0">
              <dt className="text-slate-500">Prompt</dt>
              <dd className="mt-0.5 truncate font-mono text-slate-200">
                {report.usage.prompt_version}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Requests / Tools</dt>
              <dd className="mt-0.5 font-medium text-slate-200 tabular-nums">
                {report.usage.requests} / {report.usage.tool_calls}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Tokens (in / out)</dt>
              <dd className="mt-0.5 font-medium text-slate-200 tabular-nums">
                {report.usage.input_tokens ?? "unknown"} /{" "}
                {report.usage.output_tokens ?? "unknown"}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Latency</dt>
              <dd className="mt-0.5 font-medium text-slate-200 tabular-nums">
                {(report.usage.time_ms / 1000).toFixed(2)} s
              </dd>
            </div>
          </dl>
        )}

        {/* Export actions & advisory boundary */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800/80 pt-3">
          <p className="text-[11px] text-amber-200/90">
            Human review required. No code, schema, or data change was applied.
          </p>
          <nav
            aria-label="Investigation exports"
            className="flex flex-wrap items-center gap-3 text-xs font-medium text-sky-300"
          >
            <a
              className="hover:underline"
              href={`/?investigation=${jobId}`}
            >
              Permalink
            </a>
            <a
              className="hover:underline"
              href={`${API_BASE}/investigations/${jobId}/export`}
              download={`${jobId}.json`}
            >
              JSON package
            </a>
            {report && (
              <a
                className="hover:underline"
                href={`${API_BASE}/investigations/${jobId}/report.txt`}
                download={`${jobId}.txt`}
              >
                Readable report
              </a>
            )}
            <a
              className="hover:underline"
              href={`${API_BASE}/investigations/${jobId}/trace`}
              download={`${jobId}-trace.json`}
            >
              Trace export
            </a>
          </nav>
        </div>
      </Card>

      {/* Sectioned detail tabs */}
      <div
        role="tablist"
        aria-label="Investigation detail views"
        className="flex flex-wrap gap-1 overflow-x-auto rounded-xl border border-slate-800/90 bg-[#0d1320] p-1"
      >
        {tabs.map((item) => {
          const active = tab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setTab(item.id)}
              className={cn(
                "inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium transition focus-visible:outline-2 focus-visible:outline-sky-400",
                active
                  ? "bg-slate-800 text-slate-50 shadow-sm"
                  : "text-slate-400 hover:bg-slate-800/40 hover:text-slate-200",
              )}
            >
              {item.label}
              {item.count !== undefined && (
                <span className="rounded bg-slate-900/90 px-1.5 py-0.5 text-[10px] text-slate-400 tabular-nums">
                  {item.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* TAB: Summary & Causal Chain */}
      {tab === "summary" && (
        <div className="space-y-4">
          {report ? (
            <>
              <Card>
                <h4 className="text-sm font-semibold text-slate-100">
                  Causal chain
                </h4>
                {report.causal_chain.length > 0 ? (
                  <ol className="mt-3 flex flex-wrap items-center gap-2.5">
                    {report.causal_chain.map((edge, i) => (
                      <li
                        key={i}
                        className="flex flex-wrap items-center gap-2 rounded-lg border border-emerald-800/50 bg-emerald-950/25 px-3 py-2 text-xs"
                      >
                        <span className="font-mono font-semibold text-slate-100">
                          {edge.from_component}
                        </span>
                        <span className="text-emerald-400" aria-hidden="true">
                          →
                        </span>
                        <span className="font-mono font-semibold text-slate-100">
                          {edge.to_component}
                        </span>
                        <Badge tone="neutral">{humanizeCode(edge.relation)}</Badge>
                        {edge.status && (
                          <span className="text-[10px] text-slate-400">
                            ({humanizeCode(edge.status)})
                          </span>
                        )}
                      </li>
                    ))}
                  </ol>
                ) : (
                  <p className="mt-2 text-xs text-slate-400">
                    No qualified causal chain established for this investigation.
                  </p>
                )}
              </Card>

              <Card className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h4 className="text-sm font-semibold text-slate-100">
                    Impact &amp; observed populations
                  </h4>
                  <Badge tone="neutral">
                    Business impact / SLA: Unknown
                  </Badge>
                </div>
                <p className="text-xs leading-5 text-slate-400">
                  Business cost, SLA policy, ownership, and earliest causal
                  failure remain unknown without corresponding policy/ownership
                  evidence.
                </p>

                {impact && (
                  <>
                    <p className="text-xs text-slate-300">
                      Detector severity:{" "}
                      <strong className="font-semibold">{impact.severity}</strong>{" "}
                      · Basis:{" "}
                      <span className="font-mono text-slate-200">
                        {impact.severity_basis}
                      </span>
                    </p>
                    {impact.observed_populations.length > 0 && (
                      <div className="overflow-x-auto">
                        <table className="w-full min-w-[540px] text-left text-xs tabular-nums">
                          <thead className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                            <tr>
                              <th className="py-2 pr-3 font-medium">Component</th>
                              <th className="px-2 py-2 font-medium text-right">Input</th>
                              <th className="px-2 py-2 font-medium text-right">Output</th>
                              <th className="px-2 py-2 font-medium text-right">Rejected</th>
                              <th className="px-2 py-2 font-medium text-right">Backlog</th>
                              <th className="pl-3 py-2 font-medium">Evidence</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-800/70">
                            {impact.observed_populations.map((p, idx) => (
                              <tr key={idx}>
                                <td className="py-2 pr-3 font-mono text-slate-200">
                                  {p.component_id}
                                </td>
                                <td className="px-2 py-2 text-right text-slate-200">
                                  {formatNumber(p.input_count)}
                                </td>
                                <td className="px-2 py-2 text-right text-slate-200">
                                  {formatNumber(p.output_count)}
                                </td>
                                <td className="px-2 py-2 text-right text-slate-200">
                                  {formatNumber(p.rejected_count)}
                                </td>
                                <td className="px-2 py-2 text-right text-slate-200">
                                  {formatNumber(p.backlog_count)}
                                </td>
                                <td className="pl-3 py-1">
                                  {evidenceLinks(p.evidence_ids)}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                    <p className="text-xs text-slate-300">
                      Potential downstream reachability:{" "}
                      <span className="font-mono text-slate-200">
                        {impact.potential_downstream.join(" → ") ||
                          "No retrieved downstream path"}
                      </span>
                    </p>
                  </>
                )}
              </Card>

              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <Card>
                  <h4 className="text-sm font-semibold text-slate-100">
                    Missing evidence &amp; uncertainty
                  </h4>
                  {report.missing_evidence.length === 0 ? (
                    <p className="mt-2 text-xs text-emerald-300">
                      No blocking evidence gaps reported by the host verifier.
                    </p>
                  ) : (
                    <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-amber-200">
                      {report.missing_evidence.map((m, i) => (
                        <li key={i}>{m}</li>
                      ))}
                    </ul>
                  )}
                  {report.limitations.length > 0 && (
                    <details className="mt-3 text-xs">
                      <summary className="cursor-pointer text-slate-400 hover:text-slate-200">
                        Verification limitations ({report.limitations.length})
                      </summary>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-slate-400">
                        {report.limitations.map((lim, i) => (
                          <li key={i}>{lim}</li>
                        ))}
                      </ul>
                    </details>
                  )}
                </Card>

                <Card>
                  <h4 className="text-sm font-semibold text-slate-100">
                    Confidence score breakdown
                  </h4>
                  <p className="mt-1 text-xs text-slate-400">
                    {report.confidence.explanation}
                  </p>
                  {parsedConfidence.candidates.length > 0 ? (
                    <div className="mt-3 space-y-3">
                      {parsedConfidence.candidates.map((cand) => (
                        <div
                          key={cand.key}
                          className="rounded-lg border border-slate-800 bg-slate-950/50 p-3 text-xs"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono font-semibold text-slate-200">
                              {cand.key}
                            </span>
                            <Badge tone={cand.score >= 80 ? "ok" : "warn"}>
                              {cand.score}/100 · {cand.band}
                            </Badge>
                          </div>
                          {cand.factors.length > 0 && (
                            <dl className="mt-2 grid grid-cols-2 gap-1.5 text-[11px] tabular-nums">
                              {cand.factors.map((f) => (
                                <div
                                  key={f.key}
                                  className="flex items-center justify-between rounded bg-slate-900/70 px-2 py-1"
                                >
                                  <dt className="text-slate-400">{f.label}</dt>
                                  <dd
                                    className={
                                      f.isPenalty
                                        ? "font-semibold text-rose-300"
                                        : "font-semibold text-slate-100"
                                    }
                                  >
                                    {f.value}
                                    {f.max ? `/${f.max}` : ""}
                                  </dd>
                                </div>
                              ))}
                            </dl>
                          )}
                          {cand.blocking.length > 0 && (
                            <p className="mt-2 text-[11px] text-amber-200">
                              Blocking gates: {cand.blocking.join(", ")}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="mt-2 text-xs text-slate-400">
                      No scored candidate hypotheses available.
                    </p>
                  )}

                  {data.verification.length > 1 && (
                    <details className="mt-3 text-xs">
                      <summary className="cursor-pointer text-sky-300 hover:underline">
                        Immutable verification history ({data.verification.length} records)
                      </summary>
                      <ul className="mt-2 space-y-1.5">
                        {data.verification.map((v) => (
                          <li
                            key={v.verification_id}
                            className="flex flex-wrap items-center justify-between gap-2 rounded bg-slate-950/60 px-2.5 py-1.5"
                          >
                            <span className="font-mono text-[11px] text-slate-300">
                              {shortId(v.verification_id)}{" "}
                              {v.result.retrospective ? "(retrospective)" : "(original)"}
                            </span>
                            <Badge
                              tone={
                                v.result.report.outcome === "diagnosed"
                                  ? "ok"
                                  : "warn"
                              }
                            >
                              {v.result.report.outcome} ·{" "}
                              {v.result.report.confidence.score}/100
                            </Badge>
                          </li>
                        ))}
                      </ul>
                    </details>
                  )}
                </Card>
              </div>
            </>
          ) : (
            <Card>
              <p className="text-sm text-slate-300">
                This investigation has no persisted host verification record.
                Unverified proposals are never displayed as confirmed root
                causes.
              </p>
            </Card>
          )}
        </div>
      )}

      {/* TAB: Hypotheses & Claims */}
      {tab === "hypotheses" && (
        <div className="space-y-4">
          <Card>
            <h4 className="text-sm font-semibold text-slate-100">
              Alternative hypotheses
            </h4>
            {!report || report.alternatives.length === 0 ? (
              <p className="mt-2 text-xs text-slate-400">
                No alternative hypotheses recorded.
              </p>
            ) : (
              <ul className="mt-3 space-y-2.5 text-xs">
                {report.alternatives.map((a) => (
                  <li
                    key={a.hypothesis_id}
                    className="rounded-lg border border-slate-800 bg-slate-950/45 p-3"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge
                        tone={
                          a.status === "contradicted"
                            ? "error"
                            : a.status === "supported"
                              ? "ok"
                              : "warn"
                        }
                      >
                        {a.status}
                      </Badge>
                      <span className="text-slate-200">{a.statement}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <Card>
            <h4 className="text-sm font-semibold text-slate-100">
              Material claim decisions
            </h4>
            {!verified || verified.result.claims.length === 0 ? (
              <p className="mt-2 text-xs text-slate-400">
                No claim verification decisions recorded.
              </p>
            ) : (
              <ul className="mt-3 space-y-2.5 text-xs">
                {verified.result.claims.map((claim) => (
                  <li
                    key={claim.claim_id}
                    className="rounded-lg border border-slate-800 bg-slate-950/45 p-3"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge
                        tone={
                          claim.state === "verified"
                            ? "ok"
                            : claim.state === "invalid"
                              ? "error"
                              : "warn"
                        }
                      >
                        {claim.state}
                      </Badge>
                      <span className="font-medium text-slate-100">
                        {claim.statement}
                      </span>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-400">
                      Reason: {humanizeCode(claim.reason)}
                    </p>
                    {claim.evidence_ids.length > 0 &&
                      evidenceLinks(claim.evidence_ids)}
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}

      {/* TAB: Evidence Explorer */}
      {tab === "evidence" && (
        <Card className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h4 className="text-sm font-semibold text-slate-100">
                Captured sanitized evidence ({data.evidence.length})
              </h4>
              <p className="text-xs text-slate-400">
                Immutable snapshots retrieved by read-only tools before cutoff.
                Expand any item for structured JSON.
              </p>
            </div>
          </div>
          {data.evidence.length === 0 ? (
            <p className="text-xs text-slate-400">
              No evidence records captured for this investigation.
            </p>
          ) : (
            <div className="space-y-2.5">
              {data.evidence.map((e) => {
                const isTarget = highlightEvidence === e.evidence_id;
                return (
                  <details
                    key={e.evidence_id}
                    id={`evidence-${e.evidence_id}`}
                    open={isTarget || undefined}
                    className={cn(
                      "rounded-lg border bg-slate-950/50 p-3 text-xs",
                      isTarget
                        ? "border-sky-500/80 ring-1 ring-sky-500/30"
                        : "border-slate-800",
                    )}
                  >
                    <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2 list-none">
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono font-semibold text-sky-300">
                            {e.fact_kind}
                          </span>
                          <Badge
                            tone={
                              e.completeness === "complete"
                                ? "ok"
                                : e.completeness === "partial"
                                  ? "warn"
                                  : "error"
                            }
                          >
                            {e.completeness}
                          </Badge>
                          <Badge tone="neutral">
                            {humanizeCode(e.source_group)}
                          </Badge>
                        </div>
                        <p className="mt-1 text-[11px] text-slate-400">
                          {summarizeEvidence(e)} · Retrieved{" "}
                          {formatDateTimeUtc(e.retrieved_at)}
                        </p>
                      </div>
                      <span className="font-mono text-[10px] text-slate-500">
                        {shortId(e.evidence_id)}
                      </span>
                    </summary>
                    <div className="mt-3 space-y-2 border-t border-slate-800/80 pt-3">
                      <p className="break-all font-mono text-[10px] text-slate-400">
                        Evidence ID: {e.evidence_id}
                      </p>
                      <pre className="max-h-96 overflow-auto rounded-lg bg-[#090d14] p-3 text-[11px] text-slate-300">
                        {JSON.stringify(e.facts, null, 2)}
                      </pre>
                    </div>
                  </details>
                );
              })}
            </div>
          )}
        </Card>
      )}

      {/* TAB: Investigation Trace */}
      {tab === "trace" && (
        <Card className="space-y-4">
          <div>
            <h4 className="text-sm font-semibold text-slate-100">
              Investigation timeline ({data.trace.length} events)
            </h4>
            <p className="text-xs text-slate-400">
              Step-by-step trace of tool calls, readiness checks, provider
              calls/retries, and terminal outcomes.
            </p>
          </div>
          {data.trace.length === 0 ? (
            <p className="text-xs text-slate-400">No trace events recorded.</p>
          ) : (
            <ol className="relative space-y-2.5 border-l border-slate-800 pl-4 text-xs">
              {data.trace.map((e) => {
                const summary = summarizeTrace(e);
                return (
                  <li key={e.seq} className="relative">
                    <span
                      className="absolute -left-[21px] top-2 h-2 w-2 rounded-full bg-slate-600 ring-4 ring-[#101622]"
                      aria-hidden="true"
                    />
                    <details className="rounded-lg border border-slate-800/80 bg-slate-950/45 px-3 py-2">
                      <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2 list-none">
                        <div className="flex min-w-0 flex-wrap items-center gap-2">
                          <span className="font-mono text-[10px] text-slate-500 tabular-nums shrink-0">
                            #{String(e.seq).padStart(2, "0")}
                          </span>
                          <Badge tone={summary.tone}>{summary.label}</Badge>
                          {summary.detail && (
                            <span className="truncate font-mono text-[11px] text-slate-200">
                              {summary.detail}
                            </span>
                          )}
                        </div>
                        <span className="ml-auto shrink-0 whitespace-nowrap font-mono text-[10px] text-slate-500 tabular-nums">
                          {formatDateTimeUtc(e.occurred_at)}
                        </span>
                      </summary>
                      <pre className="mt-2 max-h-64 overflow-auto rounded bg-[#090d14] p-2.5 text-[11px] text-slate-300">
                        {JSON.stringify(e.safe_payload, null, 2)}
                      </pre>
                    </details>
                  </li>
                );
              })}
            </ol>
          )}
        </Card>
      )}

      {/* TAB: Technical JSON & Identifiers */}
      {tab === "json" && (
        <Card className="space-y-4">
          <div>
            <h4 className="text-sm font-semibold text-slate-100">
              Internal identifiers &amp; digests
            </h4>
            <p className="text-xs text-slate-400">
              Kept off the primary RCA summary for readability while remaining
              fully inspectable and copyable.
            </p>
          </div>
          <dl className="grid grid-cols-1 gap-2.5 text-xs md:grid-cols-2">
            {[
              { label: "Investigation ID", val: data.investigation.investigation_id ?? jobId },
              { label: "Incident ID", val: data.investigation.incident_id ?? "—" },
              { label: "Latest Verification ID", val: verified?.verification_id ?? "—" },
              { label: "Snapshot SHA-256", val: verified?.snapshot_sha256 ?? verified?.result.snapshot_sha256 ?? "—" },
              { label: "Policy SHA-256", val: verified?.policy_sha256 ?? "—" },
              { label: "Config Hash", val: data.investigation.config_hash ?? "—" },
            ].map((item) => (
              <div
                key={item.label}
                className="flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2"
              >
                <div className="min-w-0">
                  <dt className="text-[10px] text-slate-400">{item.label}</dt>
                  <dd className="truncate font-mono text-[11px] text-slate-200">
                    {item.val}
                  </dd>
                </div>
                {item.val !== "—" && (
                  <button
                    type="button"
                    onClick={() => void copy(item.val, item.label)}
                    className="shrink-0 rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
                    aria-label={`Copy ${item.label}`}
                  >
                    {copiedId === item.label ? Icons.check : Icons.copy}
                  </button>
                )}
              </div>
            ))}
          </dl>

          <details open>
            <summary className="cursor-pointer text-xs font-medium text-slate-300">
              Full exported JSON package
            </summary>
            <pre className="mt-2 max-h-[500px] overflow-auto rounded-lg bg-[#090d14] p-3 text-[11px] text-slate-300">
              {JSON.stringify(data, null, 2)}
            </pre>
          </details>
        </Card>
      )}
    </div>
  );
}
