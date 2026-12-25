import { useEffect, useState } from "react";
import {
  API_BASE,
  fetchInvestigationExport,
  fetchInvestigationImpact,
} from "../../api/client";
import { listPackageVersions, listRecommendations } from "../../api/remediation";
import { RemediationWorkflowPanel } from "../../components/remediation/RemediationWorkflowPanel";
import type {
  EvidenceRecord,
  ImpactContext,
  InvestigationExport,
  TraceRecord,
} from "../../types/api";
import {
  copyToClipboard,
  formatDateTimeUtc,
  formatDeltaMs,
  formatNumber,
  humanizeCode,
  parseConfidenceBreakdown,
  shortId,
} from "../../lib/format";
import {
  Button,
  ConfidenceMeter,
  Icons,
  LoadingRow,
  Notice,
  Panel,
  SeverityMark,
  StatusMark,
  Tag,
  cn,
  type Tone,
} from "../../components/ui/primitives";

type DetailTab =
  | "summary"
  | "remediation"
  | "causal"
  | "evidence"
  | "hypotheses"
  | "impact"
  | "trace"
  | "technical";

type TraceFilter = "all" | "tools" | "provider" | "host";

/** Smart human-readable preview extracted from sanitized evidence facts. */
function previewEvidenceFacts(e: EvidenceRecord): string {
  const outer =
    e.facts && typeof e.facts === "object"
      ? (e.facts as Record<string, unknown>)
      : null;
  if (!outer) return "Captured observation snapshot";
  const rows = Array.isArray(outer.facts) ? outer.facts : [];
  const first =
    rows[0] && typeof rows[0] === "object"
      ? (rows[0] as Record<string, unknown>)
      : null;

  if (!first) {
    const count =
      typeof outer.row_count === "number" ? outer.row_count : rows.length;
    return `${count} ${count === 1 ? "fact" : "facts"} · status ${String(outer.status ?? "unknown")}`;
  }

  switch (e.fact_kind) {
    case "get_metrics": {
      const name = String(first.name ?? "metric");
      const val =
        typeof first.value === "number"
          ? first.unit === "ratio"
            ? `${(first.value * 100).toFixed(1)}%`
            : formatNumber(first.value)
          : String(first.value ?? "—");
      return `${rows.length} metric readings · latest ${name} = ${val}`;
    }
    case "compare_counts": {
      const a = first.count_a ?? first.stage_a_count ?? first.raw_count;
      const b = first.count_b ?? first.stage_b_count ?? first.output_count;
      if (a !== undefined && b !== undefined) {
        return `${rows.length} windows · ${String(first.stage_a ?? "a")}: ${String(a)} vs ${String(first.stage_b ?? "b")}: ${String(b)}`;
      }
      return `${rows.length} reconciliation windows`;
    }
    case "get_pipeline_runs":
      return `${rows.length} runs · status ${String(first.status ?? "—")}, in ${String(first.input_count ?? "—")} → out ${String(first.output_count ?? "—")}`;
    case "get_quality":
      return `${rows.length} checks · rule ${String(first.rule_code ?? "—")}, violations ${String(first.violations ?? "—")}/${String(first.total ?? "—")}`;
    case "get_changes":
      return `${rows.length} change${rows.length === 1 ? "" : "s"} · ${String(first.artifact_kind ?? "artifact")} ${String(first.version ?? "")}`;
    case "get_dependencies": {
      const edges = Array.isArray(first.edges) ? first.edges.length : 0;
      const nodes = Array.isArray(first.nodes) ? first.nodes.length : 0;
      return `${nodes} components · ${edges} time-valid directed edges`;
    }
    case "get_contracts":
      return `${rows.length} contract checks · mismatched ${String(first.mismatch_count ?? "—")}/${String(first.total ?? "—")}`;
    default:
      return `${rows.length} ${rows.length === 1 ? "record" : "records"} · status ${String(outer.status ?? "ok")}`;
  }
}

function classifyTrace(e: TraceRecord): {
  category: Exclude<TraceFilter, "all">;
  label: string;
  tone: Tone;
  detail: string | null;
} {
  const p =
    e.safe_payload && typeof e.safe_payload === "object"
      ? (e.safe_payload as Record<string, unknown>)
      : {};
  const tool =
    typeof p.tool === "string"
      ? p.tool
      : typeof p.name === "string"
        ? p.name
        : null;
  const status =
    typeof p.status === "string"
      ? p.status
      : typeof p.state === "string"
        ? p.state
        : null;
  const errCode = typeof p.error_code === "string" ? p.error_code : null;
  const httpStatus = typeof p.http_status === "number" ? p.http_status : null;

  if (e.event_type.startsWith("tool_")) {
    return {
      category: "tools",
      label: e.event_type === "tool_requested" ? "Tool request" : "Tool result",
      tone:
        e.event_type === "tool_requested"
          ? "accent"
          : status === "error"
            ? "error"
            : status === "partial"
              ? "warn"
              : "ok",
      detail:
        [
          tool,
          status,
          typeof p.row_count === "number" ? `${p.row_count} rows` : null,
        ]
          .filter(Boolean)
          .join(" · ") || null,
    };
  }
  if (
    e.event_type.startsWith("provider_") ||
    e.event_type === "budget_or_provider_stop"
  ) {
    return {
      category: "provider",
      label:
        e.event_type === "provider_requested"
          ? "Provider request"
          : e.event_type === "provider_retry"
            ? "Provider retry"
            : e.event_type === "provider_transition"
              ? "Provider transition"
              : e.event_type === "budget_or_provider_stop"
                ? "Provider / budget stop"
                : "Provider result",
      tone:
        e.event_type === "provider_retry" || e.event_type === "provider_transition"
          ? "warn"
          : errCode ||
              (httpStatus !== null && httpStatus >= 400) ||
              status === "error" ||
              e.event_type === "budget_or_provider_stop"
            ? "error"
            : e.event_type === "provider_requested"
              ? "accent"
              : "ok",
      detail:
        [
          typeof p.provider_id === "string" ? p.provider_id : null,
          typeof p.from_provider === "string" && typeof p.to_provider === "string"
            ? `${p.from_provider} → ${p.to_provider}`
            : null,
          typeof p.operation === "string" ? p.operation : null,
          status,
          errCode,
          httpStatus ? `HTTP ${httpStatus}` : null,
          typeof p.reason === "string" ? humanizeCode(p.reason) : null,
        ]
          .filter(Boolean)
          .join(" · ") || null,
    };
  }
  return {
    category: "host",
    label: humanizeCode(e.event_type),
    tone:
      e.event_type === "terminal"
        ? status === "diagnosed"
          ? "ok"
          : "warn"
        : "neutral",
    detail:
      [
        status,
        typeof p.playbook === "string" ? `playbook ${p.playbook}` : null,
        typeof p.stage === "string" ? `stage ${p.stage}` : null,
        typeof p.prompt_version === "string" ? p.prompt_version : null,
        typeof p.technical_status === "string"
          ? humanizeCode(p.technical_status)
          : null,
      ]
        .filter(Boolean)
        .join(" · ") || null,
  };
}

export function IncidentDetail({
  jobId,
  initialTab = "summary",
  providerMode = null,
  operatorAuthConfigured = null,
}: {
  jobId: string;
  initialTab?: DetailTab;
  providerMode?: string | null;
  operatorAuthConfigured?: boolean | null;
}) {
  const [data, setData] = useState<InvestigationExport | null>(null);
  const [impact, setImpact] = useState<ImpactContext | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<DetailTab>(initialTab);
  const [traceFilter, setTraceFilter] = useState<TraceFilter>("all");
  const [highlightEvidence, setHighlightEvidence] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [l2Summary, setL2Summary] = useState<{
    recs: number;
    packages: number;
    latestRev: number | null;
  } | null>(null);

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab, jobId]);

  useEffect(() => {
    const controller = new AbortController();
    setData(null);
    setImpact(null);
    setError(null);
    setL2Summary(null);
    setTraceFilter("all");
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
          try {
            const [recs, pkgs] = await Promise.all([
              listRecommendations("native", jobId, { signal: controller.signal }),
              listPackageVersions("native", jobId, { signal: controller.signal }),
            ]);
            if (!controller.signal.aborted) {
              setL2Summary({
                recs: recs.length,
                packages: pkgs.length,
                latestRev: pkgs.length > 0 ? pkgs[pkgs.length - 1]!.revision : null,
              });
            }
          } catch {
            if (!controller.signal.aborted) setL2Summary(null);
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
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 1600);
    }
  }

  if (error) {
    return (
      <Panel className="p-6">
        <Notice tone="error" role="alert">
          {error}
        </Notice>
      </Panel>
    );
  }
  if (!data) {
    return (
      <Panel className="px-6">
        <LoadingRow label="Loading captured investigation record…" />
      </Panel>
    );
  }

  const verified = data.verification.at(-1);
  const originalVerification = data.verification[0];
  const hasDualVerification =
    data.verification.length >= 2 &&
    originalVerification &&
    verified &&
    originalVerification.verification_id !== verified.verification_id;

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

  const providerAcct = data.provider_accounting;
  const actualProvider =
    providerAcct?.actual_provider ?? data.investigation.actual_provider ?? null;
  const requestedProvider =
    providerAcct?.requested_provider ?? data.investigation.requested_provider ?? null;
  const actualModelId =
    providerAcct?.actual_model_id ??
    data.investigation.actual_model_id ??
    report?.usage.model_id ??
    data.investigation.model_id ??
    null;
  const transitions =
    providerAcct?.provider_transitions ??
    data.investigation.provider_transitions ??
    [];
  const failedProviderRecord = (data.provider ?? []).find(
    (p) =>
      p.status === "error" ||
      (p.error_code && /503|unavailable|timeout|rate/i.test(p.error_code)),
  );
  const failedStatusCode =
    failedProviderRecord?.safe_response &&
    typeof failedProviderRecord.safe_response.status_code === "number"
      ? failedProviderRecord.safe_response.status_code
      : null;
  const isProviderUnavailable = Boolean(
    failedStatusCode === 503 ||
      failedStatusCode === 504 ||
      failedStatusCode === 429 ||
      (failedProviderRecord?.error_code &&
        /503|unavailable|timeout|rate/i.test(failedProviderRecord.error_code)) ||
      (!failedProviderRecord &&
        data.trace.some((t) => t.event_type === "budget_or_provider_stop")),
  );
  const failedProviderName =
    failedProviderRecord?.provider_id ??
    actualProvider ??
    requestedProvider ??
    null;
  const failedProviderModel = failedProviderRecord?.model_id ?? null;
  const failedProviderLabel = [
    failedStatusCode ? `HTTP ${failedStatusCode}` : null,
    failedProviderRecord?.error_code
      ? humanizeCode(failedProviderRecord.error_code)
      : null,
  ]
    .filter(Boolean)
    .join(" · ") || "provider error";
  const failedProviderMessage =
    failedProviderRecord?.safe_response &&
    typeof failedProviderRecord.safe_response.message === "string"
      ? failedProviderRecord.safe_response.message.length > 220
        ? `${failedProviderRecord.safe_response.message.slice(0, 217)}…`
        : failedProviderRecord.safe_response.message
      : null;
  const usageBuckets = Object.values(providerAcct?.usage_by_provider ?? {});
  const modelDiagnostics = Array.isArray(data.model_diagnostics)
    ? data.model_diagnostics
    : [];

  const confidenceScore = report?.confidence.score ?? 0;
  const parsedConfidence = parseConfidenceBreakdown(report?.confidence.breakdown);

  const tabs: { id: DetailTab; label: string; count?: number | string }[] = [
    { id: "summary", label: "Summary" },
    {
      id: "remediation",
      label: "Remediation",
      count: l2Summary?.latestRev
        ? `Rev ${l2Summary.latestRev}`
        : l2Summary?.recs
          ? `${l2Summary.recs} rec`
          : undefined,
    },
    { id: "causal", label: "Causal chain", count: report?.causal_chain.length ?? 0 },
    { id: "evidence", label: "Evidence", count: data.evidence.length },
    {
      id: "hypotheses",
      label: "Hypotheses",
      count: (report?.alternatives.length ?? 0) + (verified?.result.claims.length ?? 0),
    },
    { id: "impact", label: "Impact" },
    { id: "trace", label: "Trace", count: data.trace.length },
    { id: "technical", label: "Technical" },
  ];

  function onTabKeyDown(e: React.KeyboardEvent, idx: number) {
    if (e.key === "ArrowRight") {
      e.preventDefault();
      const next = tabs[(idx + 1) % tabs.length];
      if (next) setTab(next.id);
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      const prev = tabs[(idx - 1 + tabs.length) % tabs.length];
      if (prev) setTab(prev.id);
    }
  }

  const evidenceChipList = (ids: string[]) => (
    <div className="flex flex-wrap gap-1.5">
      {ids.map((id) => (
        <a
          key={id}
          href={`#evidence-${id}`}
          onClick={(ev) => {
            ev.preventDefault();
            openEvidence(id);
          }}
          className="inline-flex items-center rounded bg-[#ECF6F6] px-2 py-0.5 font-mono text-[11.5px] font-medium text-[#0F6A6E] transition-colors hover:bg-[#DCEEEF]"
          title={`Jump to evidence ${id}`}
        >
          ev:{shortId(id)}
        </a>
      ))}
    </div>
  );

  const traceEntries = data.trace
    .map((entry) => ({ entry, meta: classifyTrace(entry) }))
    .filter(({ meta }) => traceFilter === "all" || meta.category === traceFilter);
  const firstTraceTs = data.trace[0]?.occurred_at ?? null;

  const topAccentBorder = diagnosed
    ? "border-t-[3px] border-t-[#168449]"
    : providerFailed
      ? "border-t-[3px] border-t-[#C82845]"
      : "border-t-[3px] border-t-[#C46E12]";

  return (
    <Panel className={cn("overflow-hidden", topAccentBorder)}>
      {/* Airy Executive Triage Header — zero nested box soup */}
      <div className="px-6 py-6 sm:px-8 sm:py-7">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="sr-only">Investigation summary</h2>
            <StatusMark
              variant="tag"
              tone={diagnosed ? "ok" : providerFailed ? "error" : "warn"}
            >
              {diagnosed
                ? "Verified diagnosis"
                : report?.outcome
                  ? humanizeCode(report.outcome)
                  : "Unverified"}
            </StatusMark>
            {report && <SeverityMark severity={report.severity} />}
            {providerFailed && !diagnosed && (
              <StatusMark variant="tag" tone="error">
                {isProviderUnavailable ? "Provider unavailable" : "Provider error"}
              </StatusMark>
            )}
            {isRetrospective && <Tag>Retrospective</Tag>}
          </div>

          <nav
            aria-label="Investigation exports"
            className="flex shrink-0 flex-wrap items-center gap-1"
          >
            <Button
              size="sm"
              variant="ghost"
              onClick={() =>
                void copy(
                  `${window.location.origin}/?investigation=${jobId}`,
                  "permalink",
                )
              }
            >
              {copiedKey === "permalink" ? Icons.check : Icons.copy}
              <span>{copiedKey === "permalink" ? "Copied" : "Copy link"}</span>
            </Button>
            <a
              className="inline-flex h-8 items-center gap-1 rounded-md px-2.5 text-[13px] font-medium text-[#3F4E5E] transition-colors hover:bg-[#ECF0F3] hover:text-[#141E26]"
              href={`${API_BASE}/investigations/${jobId}/export`}
              download={`${jobId}.json`}
            >
              JSON
            </a>
            {report && (
              <a
                className="inline-flex h-8 items-center gap-1 rounded-md px-2.5 text-[13px] font-medium text-[#3F4E5E] transition-colors hover:bg-[#ECF0F3] hover:text-[#141E26]"
                href={`${API_BASE}/investigations/${jobId}/report.txt`}
                download={`${jobId}.txt`}
              >
                Readable report
              </a>
            )}
            <a
              className="inline-flex h-8 items-center gap-1 rounded-md px-2.5 text-[13px] font-medium text-[#3F4E5E] transition-colors hover:bg-[#ECF0F3] hover:text-[#141E26]"
              href={`${API_BASE}/investigations/${jobId}/trace`}
              download={`${jobId}-trace.json`}
            >
              Trace
            </a>
          </nav>
        </div>

        {/* Instant 1-second Headline Verdict directly on white space */}
        <p className="mt-5 max-w-3xl text-[21px] sm:text-[23px] font-semibold tracking-[-0.02em] leading-8 text-[#141E26]">
          {diagnosed
            ? report?.root_cause?.statement
            : "No selected verified root cause."}
        </p>

        <p className="mt-2 text-[13px] text-[#5A6A79]">
          Original execution:{" "}
          <span className="font-medium text-[#3F4E5E]">
            {data.investigation.state}
          </span>
          {data.investigation.termination_code
            ? ` (${data.investigation.termination_code})`
            : ""}
          {" · "}
          {data.verification.length}{" "}
          {data.verification.length === 1 ? "verification" : "verifications"} ·
          Read-only advisory
        </p>

        {/* Truthful 3-stage separation for provider failures (unavailable vs. request/schema errors) */}
        {providerFailed && !diagnosed && (
          <div className="mt-5 space-y-3 rounded-lg border-l-[3px] border-l-[#C82845] bg-[#FFF4F5] px-5 py-4 text-[13px]">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div>
                <p className="text-[12px] font-semibold text-[#15633A]">
                  1. Evidence collected
                </p>
                <p className="mt-0.5 text-[#141E26]">
                  {data.evidence.length} tool snapshots captured
                </p>
              </div>
              <div>
                <p className="text-[12px] font-semibold text-[#9E1C36]">
                  {isProviderUnavailable
                    ? "2. AI synthesis unavailable"
                    : "2. AI synthesis error"}
                </p>
                <p className="mt-0.5 text-[#141E26]">
                  {failedProviderName
                    ? `${failedProviderName}${failedProviderModel ? ` (${failedProviderModel})` : ""}`
                    : "External model"}{" "}
                  returned {failedProviderLabel}
                </p>
              </div>
              <div>
                <p className="text-[12px] font-semibold text-[#8A4B08]">
                  3. Verdict
                </p>
                <p className="mt-0.5 text-[#141E26]">
                  Abstained truthfully — not a root cause
                </p>
              </div>
            </div>
            {failedProviderMessage && (
              <p className="border-t border-[#F5C6CE] pt-2.5 text-[12px] text-[#7F1D2D]">
                {failedProviderMessage}
              </p>
            )}
          </div>
        )}

        {/* Calm borderless 4-column Key Facts Strip */}
        <dl className="mt-7 grid grid-cols-1 gap-6 border-t border-[#EAEEF2] pt-6 sm:grid-cols-2 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1.05fr)_minmax(0,0.95fr)_minmax(0,0.75fr)]">
          <div className="min-w-0">
            <dt className="text-[12.5px] font-medium text-[#5A6A79]">
              Root component
            </dt>
            <dd className="mt-1.5 font-mono text-[14.5px] font-semibold text-[#141E26] break-words">
              {diagnosed ? report?.root_cause?.component_id : "Unestablished"}
            </dd>
            <p className="mt-1 text-[12.5px] text-[#5A6A79]">
              {report?.domain
                ? humanizeCode(report.domain)
                : "Domain unestablished"}
            </p>
          </div>

          <div className="min-w-0">
            <dt className="text-[12.5px] font-medium text-[#5A6A79]">
              Host confidence
            </dt>
            <dd className="mt-1.5 space-y-2">
              {report ? (
                <>
                  <p className="text-[16px] font-semibold text-[#141E26] tabular-nums">
                    {report.confidence.score}/100 · heuristic
                  </p>
                  <ConfidenceMeter
                    score={confidenceScore}
                    label="Host-verified heuristic evidence score"
                  />
                  <p className="text-[12px] text-[#5A6A79]">
                    Uncalibrated evidence score
                  </p>
                </>
              ) : (
                <span className="text-[15px] font-semibold text-[#5A6A79]">
                  Unverified
                </span>
              )}
            </dd>
          </div>

          <div className="min-w-0">
            <dt className="text-[12.5px] font-medium text-[#5A6A79]">
              Observed impact
            </dt>
            <dd className="mt-1.5 text-[18px] font-semibold text-[#141E26] tabular-nums">
              {impact?.observed_populations?.[0]
                ? `${impact.observed_populations[0].input_count} → ${impact.observed_populations[0].output_count} rows`
                : "See Evidence"}
            </dd>
            <p className="mt-1 text-[12.5px] text-[#5A6A79]">
              SLA / cost: Unknown
            </p>
          </div>

          <div className="min-w-0">
            <dt className="text-[12.5px] font-medium text-[#5A6A79]">
              Execution
            </dt>
            <dd className="mt-1.5 text-[16px] font-semibold text-[#141E26] tabular-nums">
              {report
                ? `${(report.usage.time_ms / 1000).toFixed(1)}s`
                : "—"}
              <span className="ml-1.5 text-[13px] font-normal text-[#5A6A79]">
                {actualProvider ?? report?.usage.provider_mode ?? data.investigation.provider_mode ?? ""}
              </span>
            </dd>
            <p className="mt-1 text-[12.5px] text-[#5A6A79] tabular-nums">
              {report
                ? `${report.usage.requests} req · ${report.usage.tool_calls} tools`
                : `${data.investigation.tool_count ?? 0} tools`}
            </p>
          </div>
        </dl>
      </div>

      {/* 8 Clean Investigation Tabs */}
      <div
        role="tablist"
        aria-label="Investigation sections"
        className="flex gap-1 overflow-x-auto border-y border-[#E0E6EC] bg-[#F8FAFB] px-3 sm:px-5"
      >
        {tabs.map((item, idx) => {
          const active = tab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={active}
              tabIndex={active ? 0 : -1}
              onKeyDown={(e) => onTabKeyDown(e, idx)}
              onClick={() => setTab(item.id)}
              className={cn(
                "-mb-px inline-flex h-11 shrink-0 items-center gap-1.5 border-b-2 px-2 text-[13px] font-medium whitespace-nowrap transition-colors",
                active
                  ? "border-[#0F6A6E] text-[#0F6A6E]"
                  : "border-transparent text-[#5A6A79] hover:text-[#141E26]",
              )}
            >
              <span>{item.label}</span>
              {item.count !== undefined && (
                <span
                  className={cn(
                    "text-[12px] tabular-nums",
                    active ? "text-[#0F6A6E]" : "text-[#758494]",
                  )}
                >
                  {item.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Generous Tab Content Area */}
      <div className="p-6 sm:p-8">
        {/* 1. SUMMARY */}
        {tab === "summary" && (
          <div className="space-y-9">
            {/* Compact Level 2 Workflow Entry Strip */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#B4D6D8] bg-[#F2F8F8] px-4 py-3.5">
              <div className="min-w-0 space-y-0.5">
                <p className="text-[13.5px] font-semibold text-[#141E26]">
                  Remediation, assessment &amp; approval package
                </p>
                <p className="text-[12.5px] text-[#3F4E5E]">
                  {l2Summary && l2Summary.packages > 0
                    ? `Approval package Rev ${l2Summary.latestRev ?? l2Summary.packages} available · ${l2Summary.recs} recommendation${l2Summary.recs === 1 ? "" : "s"} · Status not_applied.`
                    : l2Summary && l2Summary.recs > 0
                      ? `${l2Summary.recs} recommendation${l2Summary.recs === 1 ? "" : "s"} recorded · ready for deterministic assessment & packaging.`
                      : "Inspect or initiate remediation recommendation, engineering risk assessment, and human review (not_applied)."}
                </p>
              </div>
              <Button
                size="sm"
                variant="primary"
                onClick={() => setTab("remediation")}
              >
                {l2Summary && l2Summary.packages > 0
                  ? "Open approval package →"
                  : "Open remediation workflow →"}
              </Button>
            </div>

            {!report ? (
              <Notice tone="neutral" role="note" title="No host verification record.">
                This investigation does not have a persisted host verification.
                Unverified proposals are never displayed as confirmed root causes.
              </Notice>
            ) : (
              <>
                {/* Dual-Verification Comparison — calm flat surfaces */}
                {hasDualVerification && originalVerification && verified && (
                  <section aria-label="Verification comparison">
                    <div className="flex flex-wrap items-baseline justify-between gap-2">
                      <h3 className="text-[15px] font-semibold text-[#141E26]">
                        Dual-verification comparison
                      </h3>
                      <span className="text-[12.5px] text-[#5A6A79]">
                        Original abstention preserved alongside retrospective audit
                      </span>
                    </div>
                    <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
                      {[
                        {
                          rec: originalVerification,
                          heading: `Original execution`,
                          highlight: false,
                        },
                        {
                          rec: verified,
                          heading: verified.result.retrospective
                            ? "Retrospective"
                            : "Latest",
                          highlight:
                            verified.result.report.outcome === "diagnosed",
                        },
                      ].map(({ rec, heading, highlight }) => {
                        const r = rec.result.report;
                        const ok = r.outcome === "diagnosed";
                        return (
                          <div
                            key={rec.verification_id}
                            className={cn(
                              "rounded-lg border-l-[3px] p-5",
                              highlight
                                ? "border-l-[#168449] bg-[#F3FAF6]"
                                : "border-l-[#94A3B8] bg-[#F4F6F8]",
                            )}
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="text-[14px] font-semibold text-[#141E26]">
                                {heading}
                              </span>
                              <StatusMark tone={ok ? "ok" : "warn"}>
                                {r.outcome} · {r.confidence.score}/100
                              </StatusMark>
                            </div>
                            <dl className="mt-4 space-y-2 text-[13px]">
                              <div className="flex justify-between gap-3">
                                <dt className="text-[#5A6A79]">Root component</dt>
                                <dd className="font-mono font-medium text-[#141E26]">
                                  {r.root_cause?.component_id ?? "Unestablished"}
                                </dd>
                              </div>
                              <div className="flex justify-between gap-3">
                                <dt className="text-[#5A6A79]">Mechanism</dt>
                                <dd className="text-[#141E26]">
                                  {r.root_cause?.mechanism_code
                                    ? humanizeCode(r.root_cause.mechanism_code)
                                    : "None selected"}
                                </dd>
                              </div>
                              <div className="flex justify-between gap-3">
                                <dt className="text-[#5A6A79]">Evidence gaps</dt>
                                <dd className="text-[#3F4E5E] tabular-nums">
                                  {r.missing_evidence.length === 0
                                    ? "None reported"
                                    : `${r.missing_evidence.length} gaps`}
                                </dd>
                              </div>
                              <div className="flex justify-between gap-3 pt-1 text-[12px] text-[#5A6A79]">
                                <dt>Verification ID</dt>
                                <dd className="font-mono">
                                  {shortId(rec.verification_id)}
                                </dd>
                              </div>
                            </dl>
                          </div>
                        );
                      })}
                    </div>
                  </section>
                )}

                <div className="grid grid-cols-1 gap-8 md:grid-cols-2">
                  <div>
                    <h3 className="text-[15px] font-semibold text-[#141E26]">
                      Assessment metadata
                    </h3>
                    <dl className="mt-3 divide-y divide-[#EAEEF2] text-[13.5px]">
                      <div className="flex justify-between gap-4 py-3">
                        <dt className="text-[#5A6A79]">Provider &amp; model</dt>
                        <dd className="text-right font-mono text-[13px] text-[#141E26]">
                          {actualProvider ? `${actualProvider} · ` : ""}
                          {actualModelId ?? "—"}
                        </dd>
                      </div>
                      {requestedProvider && (
                        <div className="flex justify-between gap-4 py-3">
                          <dt className="text-[#5A6A79]">Requested / fallback</dt>
                          <dd className="text-right font-mono text-[13px] text-[#141E26]">
                            {requestedProvider}
                            {providerAcct?.fallback_enabled &&
                            providerAcct.fallback_provider
                              ? ` → ${providerAcct.fallback_provider} (authorized)`
                              : " (disabled)"}
                          </dd>
                        </div>
                      )}
                      <div className="flex justify-between gap-4 py-3">
                        <dt className="text-[#5A6A79]">Prompt version</dt>
                        <dd className="font-mono text-[13px] text-[#141E26]">
                          {report.usage.prompt_version}
                        </dd>
                      </div>
                      <div className="flex justify-between gap-4 py-3">
                        <dt className="text-[#5A6A79]">Tokens (in / out)</dt>
                        <dd className="font-medium text-[#141E26] tabular-nums">
                          {report.usage.input_tokens ?? "unknown"} /{" "}
                          {report.usage.output_tokens ?? "unknown"}
                        </dd>
                      </div>
                      <div className="flex justify-between gap-4 py-3">
                        <dt className="text-[#5A6A79]">Root mechanism</dt>
                        <dd className="font-medium text-[#141E26]">
                          {diagnosed && report.root_cause?.mechanism_code
                            ? humanizeCode(report.root_cause.mechanism_code)
                            : "Unestablished"}
                        </dd>
                      </div>
                    </dl>
                  </div>

                  <div>
                    <h3 className="text-[15px] font-semibold text-[#141E26]">
                      Remaining uncertainty
                    </h3>
                    <div className="mt-3 space-y-4">
                      {report.missing_evidence.length === 0 ? (
                        <p className="text-[13.5px] leading-6 text-[#15633A]">
                          No blocking evidence gaps reported by the host verifier.
                        </p>
                      ) : (
                        <ul className="list-disc space-y-1.5 pl-5 text-[13.5px] leading-6 text-[#8A4B08]">
                          {report.missing_evidence.map((m, i) => (
                            <li key={i}>{m}</li>
                          ))}
                        </ul>
                      )}
                      <div className="flex flex-wrap gap-2.5 pt-1">
                        <Button size="sm" onClick={() => setTab("causal")}>
                          View causal chain
                        </Button>
                        <Button size="sm" onClick={() => setTab("evidence")}>
                          Browse evidence ({data.evidence.length})
                        </Button>
                      </div>
                    </div>
                  </div>
                </div>

                {transitions.length > 0 && (
                  <div>
                    <h3 className="text-[15px] font-semibold text-[#141E26]">
                      Provider transition history ({transitions.length})
                    </h3>
                    <div className="mt-3 overflow-x-auto border-t border-[#EAEEF2]">
                      <table className="w-full text-left text-[13px]">
                        <thead className="border-b border-[#EAEEF2] text-[12px] font-medium text-[#5A6A79]">
                          <tr>
                            <th className="py-2.5 pr-4 font-medium">Transition</th>
                            <th className="px-3 py-2.5 font-medium">Reason</th>
                            <th className="px-3 py-2.5 font-medium">Stage</th>
                            <th className="py-2.5 pl-3 text-right font-medium">Time (UTC)</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#EAEEF2]">
                          {transitions.map((tr, i) => (
                            <tr key={`${tr.request_id ?? i}`}>
                              <td className="py-3 pr-4 font-mono text-[12.5px] text-[#141E26]">
                                {tr.from_provider} ({tr.from_model}) → {tr.to_provider} ({tr.to_model})
                              </td>
                              <td className="px-3 py-3 font-medium text-[#8A4B08]">
                                {humanizeCode(tr.error_code)}
                                {tr.status_code ? ` (HTTP ${tr.status_code})` : ""}
                              </td>
                              <td className="px-3 py-3 text-[#3F4E5E]">
                                {tr.stage ?? "—"}
                              </td>
                              <td className="py-3 pl-3 text-right text-[12.5px] text-[#5A6A79]">
                                {formatDateTimeUtc(tr.occurred_at)}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {usageBuckets.length > 0 && (
                  <div>
                    <h3 className="text-[15px] font-semibold text-[#141E26]">
                      Provider usage accounting
                    </h3>
                    <div className="mt-3 overflow-x-auto border-t border-[#EAEEF2]">
                      <table className="w-full min-w-[540px] text-left text-[13px] tabular-nums">
                        <thead className="border-b border-[#EAEEF2] text-[12px] font-medium text-[#5A6A79]">
                          <tr>
                            <th className="py-2.5 pr-4 font-medium">Provider</th>
                            <th className="px-3 py-2.5 text-right font-medium">Req (ok/err)</th>
                            <th className="px-3 py-2.5 text-right font-medium">Measured / est / unk</th>
                            <th className="px-3 py-2.5 text-right font-medium">In / out / cached / rsn</th>
                            <th className="py-2.5 pl-3 text-right font-medium">Cost (USD)</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#EAEEF2]">
                          {usageBuckets.map((b) => (
                            <tr key={b.provider_id}>
                              <td className="py-3 pr-4 font-mono text-[12.5px] font-medium text-[#141E26]">
                                {b.provider_id}
                              </td>
                              <td className="px-3 py-3 text-right text-[#3F4E5E]">
                                {b.requests} ({b.ok_requests}/{b.error_requests})
                              </td>
                              <td className="px-3 py-3 text-right text-[#3F4E5E]">
                                {b.measured_requests}/{b.estimated_requests}/{b.unknown_requests}
                              </td>
                              <td className="px-3 py-3 text-right font-mono text-[12.5px] text-[#141E26]">
                                {b.input_tokens ?? "unk"} / {b.output_tokens ?? "unk"} /{" "}
                                {b.cached_tokens ?? "—"} / {b.reasoning_tokens ?? "—"}
                              </td>
                              <td className="py-3 pl-3 text-right font-mono text-[12.5px] text-[#141E26]">
                                {b.estimated_cost_usd !== null
                                  ? `$${b.estimated_cost_usd.toFixed(6)}`
                                  : "unknown"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {data.verification.length > 0 && (
                  <div>
                    <h3 className="text-[15px] font-semibold text-[#141E26]">
                      Verification history ({data.verification.length})
                    </h3>
                    <div className="mt-3 overflow-x-auto border-t border-[#EAEEF2]">
                      <table className="w-full text-left text-[13px]">
                        <thead className="border-b border-[#EAEEF2] text-[12px] font-medium text-[#5A6A79]">
                          <tr>
                            <th className="hidden py-2.5 pr-4 font-medium sm:table-cell">ID</th>
                            <th className="py-2.5 pr-4 font-medium">Kind</th>
                            <th className="px-3 py-2.5 font-medium">Outcome</th>
                            <th className="px-3 py-2.5 text-right font-medium">Score</th>
                            <th className="hidden py-2.5 pl-4 text-right font-medium sm:table-cell">Root component</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#EAEEF2] tabular-nums">
                          {data.verification.map((v) => (
                            <tr key={v.verification_id}>
                              <td className="hidden py-3 pr-4 font-mono text-[12.5px] text-[#5A6A79] sm:table-cell">
                                {shortId(v.verification_id)}
                              </td>
                              <td className="py-3 pr-4 text-[#3F4E5E]">
                                {v.result.retrospective ? "Retrospective" : "Original"}
                              </td>
                              <td className="px-3 py-3">
                                <StatusMark
                                  tone={
                                    v.result.report.outcome === "diagnosed"
                                      ? "ok"
                                      : "warn"
                                  }
                                >
                                  {v.result.report.outcome}
                                </StatusMark>
                              </td>
                              <td className="py-3 pl-3 pr-3 text-right font-semibold text-[#141E26]">
                                {v.result.report.confidence.score}/100
                              </td>
                              <td className="hidden py-3 pl-4 text-right font-mono text-[12.5px] text-[#141E26] sm:table-cell">
                                {v.result.report.root_cause?.component_id ?? "—"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* 2. REMEDIATION & APPROVAL (LEVEL 2) */}
        {tab === "remediation" && (
          <RemediationWorkflowPanel
            scope="native"
            investigationId={jobId}
            investigationOutcome={report?.outcome ?? null}
            investigationState={data.investigation.state}
            verificationId={verified?.verification_id ?? null}
            providerMode={providerMode}
            operatorAuthConfigured={operatorAuthConfigured}
          />
        )}

        {/* 3. CAUSAL CHAIN */}
        {tab === "causal" && (
          <div className="space-y-8">
            {!report || report.causal_chain.length === 0 ? (
              <Notice tone="neutral" title="No qualified causal chain.">
                Host verification did not establish a verified cause-to-symptom
                chain for this investigation. Unverified links are withheld.
              </Notice>
            ) : (
              <ol className="relative space-y-4 border-l-2 border-[#B4D6D8] pl-6">
                {diagnosed && report.root_cause && (
                  <li className="relative">
                    <span className="absolute -left-[31px] top-3.5 h-3 w-3 rounded-full border-2 border-white bg-[#168449] ring-1 ring-[#168449]" />
                    <div className="rounded-lg bg-[#F3FAF6] px-5 py-4">
                      <div className="flex flex-wrap items-center gap-2.5">
                        <span className="text-[12px] font-semibold text-[#15633A]">
                          Selected root cause
                        </span>
                        <span className="font-mono text-[13.5px] font-semibold text-[#141E26]">
                          {report.root_cause.component_id}
                        </span>
                        {report.root_cause.mechanism_code && (
                          <Tag>{humanizeCode(report.root_cause.mechanism_code)}</Tag>
                        )}
                      </div>
                      <p className="mt-1.5 text-[14px] leading-6 text-[#14532D]">
                        {report.root_cause.statement}
                      </p>
                    </div>
                  </li>
                )}
                {report.causal_chain.map((step, i) => (
                  <li key={i} className="relative">
                    <span className="absolute -left-[30px] top-4 h-2.5 w-2.5 rounded-full border-2 border-white bg-[#0F6A6E] ring-1 ring-[#0F6A6E]" />
                    <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-[#F6F8F9] px-5 py-4 text-[13.5px]">
                      <div className="flex flex-wrap items-center gap-2.5">
                        <span className="font-mono font-semibold text-[#141E26]">
                          {step.from_component}
                        </span>
                        <span className="text-[#758494]" aria-hidden="true">→</span>
                        <span className="font-mono font-semibold text-[#141E26]">
                          {step.to_component}
                        </span>
                      </div>
                      <div className="flex flex-wrap items-center gap-2.5">
                        <Tag>{humanizeCode(step.relation)}</Tag>
                        <StatusMark tone="neutral">
                          {humanizeCode(step.status ?? "inferred")}
                        </StatusMark>
                      </div>
                    </div>
                  </li>
                ))}
                {impact?.symptom_component && (
                  <li className="relative">
                    <span className="absolute -left-[30px] top-4 h-2.5 w-2.5 rounded-full border-2 border-white bg-[#C46E12] ring-1 ring-[#C46E12]" />
                    <div className="rounded-lg bg-[#FFF9EE] px-5 py-4">
                      <span className="text-[12px] font-semibold text-[#8A4B08]">
                        Observed symptom component
                      </span>
                      <p className="mt-1 font-mono text-[14px] font-semibold text-[#141E26]">
                        {impact.symptom_component}
                      </p>
                    </div>
                  </li>
                )}
              </ol>
            )}

            {report && report.alternatives.length > 0 && (
              <div>
                <h3 className="text-[15px] font-semibold text-[#141E26]">
                  Rejected / rival hypotheses
                </h3>
                <ul className="mt-3 divide-y divide-[#EAEEF2] border-t border-[#EAEEF2]">
                  {report.alternatives.map((a) => (
                    <li
                      key={a.hypothesis_id}
                      className="flex flex-wrap items-center justify-between gap-3 py-3.5 text-[13.5px]"
                    >
                      <span className="text-[#3F4E5E]">{a.statement}</span>
                      <StatusMark
                        tone={
                          a.status === "contradicted"
                            ? "error"
                            : a.status === "supported"
                              ? "ok"
                              : "warn"
                        }
                      >
                        {a.status}
                      </StatusMark>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* 3. EVIDENCE */}
        {tab === "evidence" && (
          <div>
            {data.evidence.length === 0 ? (
              <Notice tone="neutral">
                No sanitized evidence snapshots were captured.
              </Notice>
            ) : (
              <div className="divide-y divide-[#EAEEF2] border-t border-[#EAEEF2]">
                {data.evidence.map((e) => {
                  const isTarget = highlightEvidence === e.evidence_id;
                  return (
                    <details
                      key={e.evidence_id}
                      id={`evidence-${e.evidence_id}`}
                      open={isTarget || undefined}
                      className={cn(
                        "py-4 transition-colors",
                        isTarget && "bg-[#F2F8F8] px-3 -mx-3 rounded-md",
                      )}
                    >
                      <summary className="flex cursor-pointer flex-wrap items-start justify-between gap-3">
                        <div className="flex min-w-0 flex-1 items-start gap-2.5">
                          <span
                            className="details-chevron mt-1 text-[#758494] transition-transform duration-150"
                            aria-hidden="true"
                          >
                            {Icons.chevronRight}
                          </span>
                          <div className="min-w-0 flex-1 space-y-1">
                            <div className="flex flex-wrap items-center gap-2.5">
                              <span className="font-mono text-[13.5px] font-semibold text-[#0F6A6E]">
                                {e.fact_kind}
                              </span>
                              <StatusMark
                                tone={
                                  e.completeness === "complete"
                                    ? "ok"
                                    : e.completeness === "partial"
                                      ? "warn"
                                      : "error"
                                }
                              >
                                {e.completeness}
                              </StatusMark>
                              <Tag>{humanizeCode(e.source_group)}</Tag>
                            </div>
                            <p className="text-[13px] text-[#3F4E5E]">
                              {previewEvidenceFacts(e)}
                            </p>
                          </div>
                        </div>
                        <div className="shrink-0 text-right text-[12px] text-[#5A6A79] tabular-nums">
                          <div className="font-mono text-[#3F4E5E]">
                            {shortId(e.evidence_id)}
                          </div>
                          <div>{formatDateTimeUtc(e.retrieved_at).slice(11, 23)}</div>
                        </div>
                      </summary>

                      <div className="mt-3.5 space-y-2.5 pl-6">
                        <div className="flex flex-wrap items-center justify-between gap-2 text-[12px] text-[#5A6A79]">
                          <span className="break-all font-mono">
                            ID: {e.evidence_id}
                          </span>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => void copy(e.evidence_id, e.evidence_id)}
                          >
                            {copiedKey === e.evidence_id ? Icons.check : Icons.copy}
                            <span>
                              {copiedKey === e.evidence_id ? "Copied" : "Copy ID"}
                            </span>
                          </Button>
                        </div>
                        <pre className="max-h-80 overflow-auto rounded-md bg-[#F4F6F8] p-4 text-[12px] leading-5 text-[#141E26]">
                          {JSON.stringify(e.facts, null, 2)}
                        </pre>
                      </div>
                    </details>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* 4. HYPOTHESES & CLAIMS */}
        {tab === "hypotheses" && (
          <div className="space-y-9">
            <section>
              <h3 className="text-[15px] font-semibold text-[#141E26]">
                Alternative hypotheses
              </h3>
              {!report || report.alternatives.length === 0 ? (
                <p className="mt-3 text-[13.5px] text-[#5A6A79]">
                  No alternative hypotheses recorded.
                </p>
              ) : (
                <ul className="mt-3 space-y-2.5">
                  {report.alternatives.map((a) => {
                    const tone: Tone =
                      a.status === "contradicted"
                        ? "error"
                        : a.status === "supported"
                          ? "ok"
                          : a.status === "insufficient_evidence"
                            ? "neutral"
                            : "warn";
                    const bg =
                      tone === "error"
                        ? "border-l-[#C82845] bg-[#FFF4F5]"
                        : tone === "ok"
                          ? "border-l-[#168449] bg-[#F3FAF6]"
                          : tone === "warn"
                            ? "border-l-[#C46E12] bg-[#FFF9EE]"
                            : "border-l-[#758494] bg-[#F4F6F8]";
                    return (
                      <li
                        key={a.hypothesis_id}
                        className={cn(
                          "flex flex-wrap items-center justify-between gap-3 rounded-lg border-l-[3px] px-5 py-3.5 text-[13.5px]",
                          bg,
                        )}
                      >
                        <span className="font-medium text-[#141E26]">
                          {a.statement}
                        </span>
                        <StatusMark tone={tone}>
                          {humanizeCode(a.status)}
                        </StatusMark>
                      </li>
                    );
                  })}
                </ul>
              )}
            </section>

            <section>
              <h3 className="text-[15px] font-semibold text-[#141E26]">
                Material claim decisions ({verified?.result.claims.length ?? 0})
              </h3>
              {!verified || verified.result.claims.length === 0 ? (
                <p className="mt-3 text-[13.5px] text-[#5A6A79]">
                  No claim decisions recorded.
                </p>
              ) : (
                <div className="mt-3 overflow-x-auto border-t border-[#EAEEF2]">
                  <table className="w-full min-w-[600px] text-left text-[13.5px]">
                    <thead className="border-b border-[#EAEEF2] text-[12px] font-medium text-[#5A6A79]">
                      <tr>
                        <th className="py-2.5 pr-4 font-medium">State</th>
                        <th className="px-3 py-2.5 font-medium">Claim &amp; reason</th>
                        <th className="py-2.5 pl-4 font-medium">Evidence</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EAEEF2]">
                      {verified.result.claims.map((claim) => (
                        <tr key={claim.claim_id}>
                          <td className="py-3.5 pr-4 align-top">
                            <StatusMark
                              tone={
                                claim.state === "verified"
                                  ? "ok"
                                  : claim.state === "invalid"
                                    ? "error"
                                    : "warn"
                              }
                            >
                              {claim.state}
                            </StatusMark>
                          </td>
                          <td className="px-3 py-3.5 align-top">
                            <p className="font-medium text-[#141E26]">
                              {claim.statement}
                            </p>
                            <p className="mt-0.5 text-[12.5px] text-[#5A6A79]">
                              {humanizeCode(claim.reason)}
                            </p>
                          </td>
                          <td className="py-3.5 pl-4 align-top">
                            {claim.evidence_ids.length > 0
                              ? evidenceChipList(claim.evidence_ids)
                              : "—"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        )}

        {/* 5. IMPACT & UNCERTAINTY */}
        {tab === "impact" && (
          <div className="space-y-9">
            <div className="grid grid-cols-1 gap-6 border-b border-[#EAEEF2] pb-6 sm:grid-cols-3">
              <div>
                <p className="text-[12.5px] font-medium text-[#5A6A79]">
                  Business cost
                </p>
                <p className="mt-1 text-[14.5px] font-semibold text-[#141E26]">
                  Unknown (no cost policy)
                </p>
              </div>
              <div>
                <p className="text-[12.5px] font-medium text-[#5A6A79]">
                  SLA breach / owner
                </p>
                <p className="mt-1 text-[14.5px] font-semibold text-[#141E26]">
                  Unknown (no SLA record)
                </p>
              </div>
              <div>
                <p className="text-[12.5px] font-medium text-[#5A6A79]">
                  Potential downstream
                </p>
                <p className="mt-1 font-mono text-[13.5px] font-semibold text-[#141E26]">
                  {impact?.potential_downstream.join(" → ") ||
                    "No downstream path retrieved"}
                </p>
              </div>
            </div>

            {impact && Array.isArray(impact.observed_populations) && impact.observed_populations.length > 0 && (
              <section>
                <h3 className="text-[15px] font-semibold text-[#141E26]">
                  Observed populations
                </h3>
                <div className="mt-3 overflow-x-auto border-t border-[#EAEEF2]">
                  <table className="w-full min-w-[540px] text-left text-[13.5px] tabular-nums">
                    <thead className="border-b border-[#EAEEF2] text-[12px] font-medium text-[#5A6A79]">
                      <tr>
                        <th className="py-2.5 pr-4 font-medium">Component</th>
                        <th className="px-3 py-2.5 text-right font-medium">Input</th>
                        <th className="px-3 py-2.5 text-right font-medium">Output</th>
                        <th className="px-3 py-2.5 text-right font-medium">Rejected</th>
                        <th className="px-3 py-2.5 text-right font-medium">Backlog</th>
                        <th className="py-2.5 pl-4 font-medium">Evidence</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EAEEF2]">
                      {impact.observed_populations.map((p, idx) => (
                        <tr key={idx}>
                          <td className="py-3.5 pr-4 font-mono text-[13px] font-medium text-[#141E26]">
                            {p.component_id}
                          </td>
                          <td className="px-3 py-3.5 text-right">{formatNumber(p.input_count)}</td>
                          <td className="px-3 py-3.5 text-right">{formatNumber(p.output_count)}</td>
                          <td className="px-3 py-3.5 text-right">{formatNumber(p.rejected_count)}</td>
                          <td className="px-3 py-3.5 text-right">{formatNumber(p.backlog_count)}</td>
                          <td className="py-3.5 pl-4">
                            {evidenceChipList(p.evidence_ids)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}

            {report && (
              <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
                <section>
                  <h3 className="text-[15px] font-semibold text-[#141E26]">
                    Confidence score contributions (heuristic)
                  </h3>
                  <p className="mt-1.5 text-[13px] text-[#5A6A79]">
                    {report.confidence.explanation}
                  </p>
                  {parsedConfidence.candidates.length === 0 ? (
                    <p className="mt-3 text-[13px] text-[#5A6A79]">
                      No scored candidate hypotheses available.
                    </p>
                  ) : (
                    <div className="mt-4 space-y-3">
                      {parsedConfidence.candidates.map((cand) => (
                        <div
                          key={cand.key}
                          className="rounded-lg bg-[#F6F8F9] p-4 text-[13px]"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono font-semibold text-[#141E26]">
                              {cand.key}
                            </span>
                            <StatusMark tone={cand.score >= 80 ? "ok" : "warn"}>
                              {cand.score}/100 ({cand.band})
                            </StatusMark>
                          </div>
                          {cand.factors.length > 0 && (
                            <dl className="mt-3 space-y-2 tabular-nums">
                              {cand.factors.map((f) => (
                                <div key={f.key} className="space-y-1">
                                  <div className="flex justify-between text-[12.5px]">
                                    <dt className="text-[#3F4E5E]">{f.label}</dt>
                                    <dd
                                      className={
                                        f.isPenalty
                                          ? "font-semibold text-[#9E1C36]"
                                          : "font-medium text-[#141E26]"
                                      }
                                    >
                                      {f.displayValue}
                                      {f.max ? ` / ${f.max}` : ""}
                                    </dd>
                                  </div>
                                  {f.max && (
                                    <div className="h-1.5 overflow-hidden rounded-full bg-[#E0E6EC]">
                                      <div
                                        className="h-full rounded-full bg-[#0F6A6E]"
                                        style={{
                                          width: `${Math.min(100, Math.max(0, (f.value / f.max) * 100))}%`,
                                        }}
                                      />
                                    </div>
                                  )}
                                </div>
                              ))}
                            </dl>
                          )}
                          {cand.blocking.length > 0 && (
                            <p className="mt-3 text-[12.5px] font-medium text-[#8A4B08]">
                              Blocking gates: {cand.blocking.join(", ")}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </section>

                <section className="space-y-6">
                  <div>
                    <h3 className="text-[15px] font-semibold text-[#141E26]">
                      Missing evidence
                    </h3>
                    {report.missing_evidence.length === 0 ? (
                      <p className="mt-2 text-[13.5px] font-medium text-[#15633A]">
                        No blocking gaps reported.
                      </p>
                    ) : (
                      <ul className="mt-2 list-disc space-y-1.5 pl-5 text-[13.5px] text-[#8A4B08]">
                        {report.missing_evidence.map((m, i) => (
                          <li key={i}>{m}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                  {report.limitations.length > 0 && (
                    <div>
                      <h3 className="text-[15px] font-semibold text-[#141E26]">
                        Method limitations
                      </h3>
                      <ul className="mt-2 list-disc space-y-1.5 pl-5 text-[13.5px] leading-6 text-[#3F4E5E]">
                        {report.limitations.map((l, i) => (
                          <li key={i}>{l}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </section>
              </div>
            )}
          </div>
        )}

        {/* 6. TRACE */}
        {tab === "trace" && (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div
                role="group"
                aria-label="Filter trace events"
                className="inline-flex rounded-md bg-[#EEF2F4] p-0.5"
              >
                {(
                  [
                    { id: "all", label: "All" },
                    { id: "tools", label: "Tools" },
                    { id: "provider", label: "Provider" },
                    { id: "host", label: "Host" },
                  ] as { id: TraceFilter; label: string }[]
                ).map((f) => (
                  <button
                    key={f.id}
                    type="button"
                    aria-pressed={traceFilter === f.id}
                    onClick={() => setTraceFilter(f.id)}
                    className={cn(
                      "h-7 rounded px-3 text-[13px] font-medium transition-colors",
                      traceFilter === f.id
                        ? "bg-white text-[#141E26] shadow-[0_1px_2px_rgba(16,24,40,0.08)]"
                        : "text-[#5A6A79] hover:text-[#141E26]",
                    )}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
              <span className="text-[12.5px] text-[#5A6A79] tabular-nums">
                {traceEntries.length} events
              </span>
            </div>

            {traceEntries.length === 0 ? (
              <Notice tone="neutral">No matching trace events.</Notice>
            ) : (
              <div className="divide-y divide-[#EAEEF2] border-t border-[#EAEEF2]">
                {traceEntries.map(({ entry, meta }) => (
                  <details key={entry.seq} className="py-3 text-[13px]">
                    <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-3">
                      <div className="flex min-w-0 flex-wrap items-center gap-3">
                        <span
                          className="details-chevron text-[#758494] transition-transform duration-150"
                          aria-hidden="true"
                        >
                          {Icons.chevronRight}
                        </span>
                        <span className="w-7 shrink-0 font-mono text-[12px] text-[#5A6A79] tabular-nums">
                          #{String(entry.seq).padStart(2, "0")}
                        </span>
                        <StatusMark tone={meta.tone}>{meta.label}</StatusMark>
                        {meta.detail && (
                          <span className="truncate text-[12.5px] text-[#3F4E5E]">
                            {meta.detail}
                          </span>
                        )}
                      </div>
                      <div className="ml-auto shrink-0 text-[12px] text-[#5A6A79] tabular-nums whitespace-nowrap">
                        <span className="font-semibold text-[#141E26]">
                          {firstTraceTs
                            ? formatDeltaMs(firstTraceTs, entry.occurred_at)
                            : ""}
                        </span>{" "}
                        · {formatDateTimeUtc(entry.occurred_at).slice(11, 23)}
                      </div>
                    </summary>
                    <pre className="mt-3 ml-7 max-h-64 overflow-auto rounded-md bg-[#F4F6F8] p-3.5 text-[12px] leading-5 text-[#141E26]">
                      {JSON.stringify(entry.safe_payload, null, 2)}
                    </pre>
                  </details>
                ))}
              </div>
            )}
          </div>
        )}

        {/* 7. TECHNICAL */}
        {tab === "technical" && (
          <div className="space-y-6">
            <dl className="divide-y divide-[#EAEEF2] border-t border-b border-[#EAEEF2] text-[13.5px]">
              {[
                { label: "Investigation ID", val: data.investigation.investigation_id ?? jobId },
                { label: "Incident ID", val: data.investigation.incident_id ?? "—" },
                { label: "Latest verification ID", val: verified?.verification_id ?? "—" },
                {
                  label: "Snapshot SHA-256",
                  val:
                    verified?.snapshot_sha256 ??
                    verified?.result.snapshot_sha256 ??
                    "—",
                },
                { label: "Policy SHA-256", val: verified?.policy_sha256 ?? "—" },
                { label: "Config hash", val: data.investigation.config_hash ?? "—" },
                {
                  label: "Provider policy version",
                  val:
                    providerAcct?.provider_policy_version ??
                    data.investigation.provider_policy_version ??
                    "legacy (pre-dual-provider)",
                },
                ...(modelDiagnostics.length > 0
                  ? [
                      {
                        label: "Model diagnostics recorded",
                        val: `${modelDiagnostics.length} diagnostic record${modelDiagnostics.length === 1 ? "" : "s"}`,
                      },
                    ]
                  : []),
              ].map((row) => (
                <div
                  key={row.label}
                  className="flex flex-wrap items-center justify-between gap-3 py-3"
                >
                  <dt className="text-[#5A6A79]">{row.label}</dt>
                  <dd className="flex min-w-0 items-center gap-2">
                    <code className="truncate font-mono text-[12.5px] text-[#141E26]">
                      {row.val}
                    </code>
                    {row.val !== "—" && (
                      <Button
                        size="sm"
                        variant="ghost"
                        ariaLabel={`Copy ${row.label}`}
                        onClick={() => void copy(row.val, row.label)}
                      >
                        {copiedKey === row.label ? Icons.check : Icons.copy}
                      </Button>
                    )}
                  </dd>
                </div>
              ))}
            </dl>

            <details className="rounded-lg bg-[#F6F8F9] px-5 py-3.5 text-[13px]">
              <summary className="flex cursor-pointer items-center gap-2 font-medium text-[#3F4E5E] hover:text-[#141E26]">
                <span
                  className="details-chevron text-[#758494] transition-transform duration-150"
                  aria-hidden="true"
                >
                  {Icons.chevronRight}
                </span>
                Full exported JSON package
              </summary>
              <pre className="mt-3 max-h-[480px] overflow-auto rounded-md bg-white p-4 text-[12px] leading-5 text-[#141E26]">
                {JSON.stringify(data, null, 2)}
              </pre>
            </details>
          </div>
        )}
      </div>
    </Panel>
  );
}
