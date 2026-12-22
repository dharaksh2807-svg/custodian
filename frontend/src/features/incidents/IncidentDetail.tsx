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

export function IncidentDetail({ jobId }: { jobId: string }) {
  const [data, setData] = useState<InvestigationExport | null>(null);
  const [impact, setImpact] = useState<ImpactContext | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<DetailTab>("summary");
  const [traceFilter, setTraceFilter] = useState<TraceFilter>("all");
  const [highlightEvidence, setHighlightEvidence] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setData(null);
    setImpact(null);
    setError(null);
    setTab("summary");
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
      <Panel className="p-5">
        <Notice tone="error" role="alert">
          {error}
        </Notice>
      </Panel>
    );
  }
  if (!data) {
    return (
      <Panel className="px-5">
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
  const failedProviderLabel = failedStatusCode
    ? `HTTP ${failedStatusCode}`
    : failedProviderRecord?.error_code
      ? humanizeCode(failedProviderRecord.error_code)
      : "provider error";
  const usageBuckets = Object.values(providerAcct?.usage_by_provider ?? {});

  const confidenceScore = report?.confidence.score ?? 0;
  const parsedConfidence = parseConfidenceBreakdown(report?.confidence.breakdown);

  const tabs: { id: DetailTab; label: string; count?: number }[] = [
    { id: "summary", label: "Summary" },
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
          className="inline-flex items-center rounded border border-[#B4D6D8] bg-[#ECF6F6] px-1.5 py-0.5 font-mono text-[10px] font-medium text-[#0F6A6E] transition-colors hover:border-[#0F6A6E] hover:bg-[#DCEEEF]"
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
      {/* Executive Investigation Summary Header */}
      <div className="px-5 py-4 sm:px-6 sm:py-5">
        <div className="flex flex-col gap-3 2xl:flex-row 2xl:items-start 2xl:justify-between">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-[15.5px] font-semibold tracking-[-0.015em] text-[#17212B]">
                Investigation summary
              </h2>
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
                  Provider unavailable
                </StatusMark>
              )}
              {isRetrospective && <Tag>Retrospective</Tag>}
            </div>
            <p className="mt-1.5 text-[11.5px] text-[#576675]">
              Original execution:{" "}
              <span className="font-mono font-medium text-[#455464]">
                {data.investigation.state}
              </span>
              {data.investigation.termination_code
                ? ` (${data.investigation.termination_code})`
                : ""}
              {" · "}
              {data.verification.length}{" "}
              {data.verification.length === 1 ? "verification" : "verifications"}{" "}
              recorded · Read-only advisory (no remediation applied)
            </p>
          </div>

          <nav
            aria-label="Investigation exports"
            className="flex shrink-0 flex-wrap items-center gap-1.5"
          >
            <Button
              size="sm"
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
              className="inline-flex h-7 items-center gap-1 rounded-md border border-[#C9D2DC] bg-white px-2.5 text-xs font-medium text-[#17212B] shadow-[0_1px_2px_rgba(16,24,40,0.04)] transition-colors hover:border-[#A8B4C2] hover:bg-[#F5F7F9]"
              href={`${API_BASE}/investigations/${jobId}/export`}
              download={`${jobId}.json`}
            >
              {Icons.download}
              JSON
            </a>
            {report && (
              <a
                className="inline-flex h-7 items-center gap-1 rounded-md border border-[#C9D2DC] bg-white px-2.5 text-xs font-medium text-[#17212B] shadow-[0_1px_2px_rgba(16,24,40,0.04)] transition-colors hover:border-[#A8B4C2] hover:bg-[#F5F7F9]"
                href={`${API_BASE}/investigations/${jobId}/report.txt`}
                download={`${jobId}.txt`}
              >
                Readable report
              </a>
            )}
            <a
              className="inline-flex h-7 items-center gap-1 rounded-md border border-[#C9D2DC] bg-white px-2.5 text-xs font-medium text-[#17212B] shadow-[0_1px_2px_rgba(16,24,40,0.04)] transition-colors hover:border-[#A8B4C2] hover:bg-[#F5F7F9]"
              href={`${API_BASE}/investigations/${jobId}/trace`}
              download={`${jobId}-trace.json`}
            >
              Trace
            </a>
          </nav>
        </div>

        {/* Truthful 3-stage separation for Provider-Unavailable (HTTP 503) investigations */}
        {providerFailed && !diagnosed && (
          <div className="mt-4 grid grid-cols-1 divide-y divide-[#F5C2CA] overflow-hidden rounded-md border border-[#F5C2CA] bg-[#FFF8F8] text-xs sm:grid-cols-3 sm:divide-x sm:divide-y-0">
            <div className="px-3.5 py-2.5">
              <p className="text-[10px] font-semibold uppercase tracking-[0.06em] text-[#15633A]">
                1. Evidence collected
              </p>
              <p className="mt-0.5 font-medium text-[#17212B]">
                {data.evidence.length} tool snapshots captured
              </p>
            </div>
            <div className="px-3.5 py-2.5">
              <p className="text-[10px] font-semibold uppercase tracking-[0.06em] text-[#9E1C36]">
                2. AI synthesis unavailable
              </p>
              <p className="mt-0.5 font-medium text-[#17212B]">
                External model returned an error ({failedProviderLabel})
              </p>
            </div>
            <div className="px-3.5 py-2.5">
              <p className="text-[10px] font-semibold uppercase tracking-[0.06em] text-[#8A4B08]">
                3. Verdict
              </p>
              <p className="mt-0.5 font-medium text-[#17212B]">
                Abstained truthfully — not a root cause
              </p>
            </div>
          </div>
        )}

        {/* Headline Diagnosis Statement */}
        <div className="mt-4 rounded-md border border-[#E6EBF0] bg-[#F8FAFB] px-4 py-3.5">
          <p className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
            What happened &amp; why
          </p>
          <p className="mt-1.5 text-[16px] sm:text-[17px] font-semibold tracking-[-0.015em] leading-6 text-[#17212B]">
            {diagnosed
              ? report?.root_cause?.statement
              : "No selected verified root cause."}
          </p>
        </div>

        {/* 4-Column Executive Telemetry Strip */}
        <dl className="mt-4 grid grid-cols-1 gap-4 border-t border-[#E6EBF0] pt-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="min-w-0">
            <dt className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
              Where
            </dt>
            <dd className="mt-1 truncate font-mono text-[13.5px] font-semibold text-[#17212B]">
              {diagnosed ? report?.root_cause?.component_id : "Unestablished"}
            </dd>
            <p className="mt-0.5 text-[11.5px] text-[#576675]">
              {report?.domain
                ? `Domain: ${humanizeCode(report.domain)}`
                : "Domain unestablished"}
            </p>
          </div>

          <div className="min-w-0">
            <dt className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
              Host confidence
            </dt>
            <dd className="mt-1.5">
              {report ? (
                <div className="space-y-1.5">
                  <ConfidenceMeter
                    score={confidenceScore}
                    label="Host-verified heuristic evidence score"
                  />
                  <div className="flex items-baseline justify-between gap-2">
                    <span className="text-[13px] font-semibold text-[#17212B] tabular-nums">
                      {report.confidence.score}/100 · heuristic
                    </span>
                  </div>
                  <p className="text-[10.5px] text-[#576675]">
                    Uncalibrated evidence score
                  </p>
                </div>
              ) : (
                <span className="text-[13px] font-semibold text-[#576675]">
                  Unverified
                </span>
              )}
            </dd>
          </div>

          <div className="min-w-0">
            <dt className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
              Observed impact
            </dt>
            <dd className="mt-1 text-[13.5px] font-semibold text-[#17212B] tabular-nums">
              {impact?.observed_populations?.[0]
                ? `${impact.observed_populations[0].input_count} in → ${impact.observed_populations[0].output_count} out`
                : "See Evidence"}
            </dd>
            <p className="mt-0.5 text-[11.5px] text-[#576675]">
              Business / SLA policy: Unknown
            </p>
          </div>

          <div className="min-w-0">
            <dt className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
              Execution
            </dt>
            <dd className="mt-1 font-mono text-[12.5px] font-medium text-[#17212B] tabular-nums">
              {report
                ? `${actualProvider ?? report.usage.provider_mode} · ${report.usage.requests} req / ${report.usage.tool_calls} tools`
                : `${actualProvider ?? data.investigation.provider_mode ?? "—"} · ${data.investigation.tool_count ?? 0} tools`}
            </dd>
            <p className="mt-0.5 font-mono text-[11px] text-[#576675] tabular-nums">
              {report
                ? `${(report.usage.time_ms / 1000).toFixed(2)}s · ${report.usage.input_tokens ?? "unk"}/${report.usage.output_tokens ?? "unk"} tok`
                : "No verified report usage"}
            </p>
          </div>
        </dl>
      </div>

      {/* 7 Single-Row Investigation Tabs */}
      <div
        role="tablist"
        aria-label="Investigation sections"
        className="flex gap-1 overflow-x-auto border-y border-[#DDE3EA] bg-[#F8FAFB] px-3 sm:px-5"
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
                "-mb-px inline-flex h-10 shrink-0 items-center gap-1.5 border-b-2 px-2.5 text-[12.5px] font-medium whitespace-nowrap transition-colors",
                active
                  ? "border-[#0F6A6E] text-[#0F6A6E]"
                  : "border-transparent text-[#576675] hover:text-[#17212B]",
              )}
            >
              <span>{item.label}</span>
              {item.count !== undefined && (
                <span
                  className={cn(
                    "rounded px-1.5 py-px text-[10px] font-medium tabular-nums",
                    active
                      ? "bg-[#ECF6F6] text-[#0F6A6E]"
                      : "bg-[#E6EBF0] text-[#576675]",
                  )}
                >
                  {item.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Tab Content Area */}
      <div className="p-5 sm:p-6">
        {/* 1. SUMMARY */}
        {tab === "summary" && (
          <div className="space-y-6">
            {!report ? (
              <Notice tone="neutral" role="note" title="No host verification record.">
                This investigation does not have a persisted host verification.
                Unverified proposals are never displayed as confirmed root causes.
              </Notice>
            ) : (
              <>
                {/* Side-by-side Dual-Verification Comparison when both original & retrospective exist */}
                {hasDualVerification && originalVerification && verified && (
                  <section aria-label="Verification comparison">
                    <div className="flex flex-wrap items-baseline justify-between gap-2">
                      <h3 className="text-[13px] font-semibold text-[#17212B]">
                        Dual-verification comparison
                      </h3>
                      <span className="text-[11px] text-[#576675]">
                        Immutable audit history · Original abstention preserved
                      </span>
                    </div>
                    <div className="mt-2.5 grid grid-cols-1 gap-3 md:grid-cols-2">
                      {[
                        {
                          rec: originalVerification,
                          heading: `Original execution (${shortId(originalVerification.verification_id)})`,
                          highlight: false,
                        },
                        {
                          rec: verified,
                          heading: `${verified.result.retrospective ? "Retrospective host verification" : "Latest verification"} (${shortId(verified.verification_id)})`,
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
                              "rounded-lg border p-4 text-xs",
                              highlight
                                ? "border-[#BCE3CC] bg-[#F6FCF8]"
                                : "border-[#DDE3EA] bg-[#F8FAFB]",
                            )}
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="font-semibold text-[#17212B]">
                                {heading}
                              </span>
                              <StatusMark
                                variant="tag"
                                tone={ok ? "ok" : "warn"}
                              >
                                {r.outcome} · {r.confidence.score}/100
                              </StatusMark>
                            </div>
                            <dl className="mt-3 space-y-1.5 border-t border-[#DDE3EA]/70 pt-3">
                              <div className="flex justify-between gap-3">
                                <dt className="text-[#576675]">Root component</dt>
                                <dd className="font-mono font-medium text-[#17212B]">
                                  {r.root_cause?.component_id ?? "Unestablished"}
                                </dd>
                              </div>
                              <div className="flex justify-between gap-3">
                                <dt className="text-[#576675]">Mechanism</dt>
                                <dd className="text-[#17212B]">
                                  {r.root_cause?.mechanism_code
                                    ? humanizeCode(r.root_cause.mechanism_code)
                                    : "None selected"}
                                </dd>
                              </div>
                              <div className="flex justify-between gap-3">
                                <dt className="text-[#576675]">Evidence gaps</dt>
                                <dd className="text-right text-[#455464] tabular-nums">
                                  {r.missing_evidence.length === 0
                                    ? "None reported"
                                    : `${r.missing_evidence.length} gap${r.missing_evidence.length === 1 ? "" : "s"}`}
                                </dd>
                              </div>
                              {rec.created_at && (
                                <div className="flex justify-between gap-3">
                                  <dt className="text-[#576675]">Verified at</dt>
                                  <dd className="font-mono text-[11px] text-[#576675] tabular-nums">
                                    {formatDateTimeUtc(rec.created_at)}
                                  </dd>
                                </div>
                              )}
                            </dl>
                          </div>
                        );
                      })}
                    </div>
                  </section>
                )}

                <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                  <div>
                    <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                      Assessment metadata
                    </h3>
                    <dl className="mt-2 divide-y divide-[#E6EBF0] rounded-lg border border-[#DDE3EA] bg-white text-xs">
                      <div className="flex justify-between gap-3 px-3.5 py-2.5">
                        <dt className="text-[#576675]">Provider &amp; model</dt>
                        <dd className="text-right font-mono font-medium text-[#17212B]">
                          {actualProvider ? `${actualProvider} · ` : ""}
                          {actualModelId ?? "—"}
                        </dd>
                      </div>
                      {requestedProvider && (
                        <div className="flex justify-between gap-3 px-3.5 py-2.5">
                          <dt className="text-[#576675]">Requested / fallback</dt>
                          <dd className="text-right font-mono text-[#17212B]">
                            {requestedProvider}
                            {providerAcct?.fallback_enabled &&
                            providerAcct.fallback_provider
                              ? ` → ${providerAcct.fallback_provider} (authorized)`
                              : " (fallback disabled)"}
                          </dd>
                        </div>
                      )}
                      <div className="flex justify-between gap-3 px-3.5 py-2.5">
                        <dt className="text-[#576675]">Prompt version</dt>
                        <dd className="font-mono text-[#17212B]">
                          {report.usage.prompt_version}
                        </dd>
                      </div>
                      <div className="flex justify-between gap-3 px-3.5 py-2.5">
                        <dt className="text-[#576675]">Tokens (input / output)</dt>
                        <dd className="font-medium text-[#17212B] tabular-nums">
                          {report.usage.input_tokens ?? "unknown"} /{" "}
                          {report.usage.output_tokens ?? "unknown"}
                        </dd>
                      </div>
                      <div className="flex justify-between gap-3 px-3.5 py-2.5">
                        <dt className="text-[#576675]">Root mechanism</dt>
                        <dd className="font-medium text-[#17212B]">
                          {diagnosed && report.root_cause?.mechanism_code
                            ? humanizeCode(report.root_cause.mechanism_code)
                            : "Unestablished"}
                        </dd>
                      </div>
                    </dl>
                  </div>

                  <div>
                    <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                      Remaining uncertainty
                    </h3>
                    <div
                      className={cn(
                        "mt-2 rounded-lg border border-l-[3px] p-4",
                        report.missing_evidence.length === 0
                          ? "border-[#BCE3CC] border-l-[#168449] bg-[#F6FCF8]"
                          : "border-[#F2D29B] border-l-[#C46E12] bg-[#FFF9EE]",
                      )}
                    >
                      {report.missing_evidence.length === 0 ? (
                        <p className="text-xs font-medium text-[#15633A]">
                          No blocking evidence gaps reported by the host verifier.
                        </p>
                      ) : (
                        <ul className="list-disc space-y-1 pl-4 text-xs text-[#8A4B08]">
                          {report.missing_evidence.map((m, i) => (
                            <li key={i}>{m}</li>
                          ))}
                        </ul>
                      )}
                      <div className="mt-3.5 flex flex-wrap gap-2">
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
                    <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                      Provider transition history ({transitions.length})
                    </h3>
                    <div className="mt-2 overflow-x-auto rounded-lg border border-[#DDE3EA]">
                      <table className="w-full text-left text-xs">
                        <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                          <tr>
                            <th className="py-2 pl-3.5 pr-3 font-medium">Transition</th>
                            <th className="px-2.5 py-2 font-medium">Reason</th>
                            <th className="px-2.5 py-2 font-medium">Stage</th>
                            <th className="py-2 pl-2.5 pr-3.5 font-medium text-right">Time (UTC)</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#E6EBF0]">
                          {transitions.map((tr, i) => (
                            <tr key={`${tr.request_id ?? i}`}>
                              <td className="py-2.5 pl-3.5 pr-3 font-mono text-[11px] text-[#17212B]">
                                {tr.from_provider} ({tr.from_model}) → {tr.to_provider} ({tr.to_model})
                              </td>
                              <td className="px-2.5 py-2.5 font-medium text-[#8A4B08]">
                                {humanizeCode(tr.error_code)}
                                {tr.status_code ? ` (HTTP ${tr.status_code})` : ""}
                              </td>
                              <td className="px-2.5 py-2.5 text-[#455464]">
                                {tr.stage ?? "—"}
                              </td>
                              <td className="py-2.5 pl-2.5 pr-3.5 text-right font-mono text-[11px] text-[#576675]">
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
                    <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                      Provider usage accounting
                    </h3>
                    <div className="mt-2 overflow-x-auto rounded-lg border border-[#DDE3EA]">
                      <table className="w-full min-w-[540px] text-left text-xs tabular-nums">
                        <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                          <tr>
                            <th className="py-2 pl-3.5 pr-3 font-medium">Provider</th>
                            <th className="px-2.5 py-2 font-medium text-right">Req (ok/err)</th>
                            <th className="px-2.5 py-2 font-medium text-right">Measured / est / unk</th>
                            <th className="px-2.5 py-2 font-medium text-right">In / out / cached / rsn</th>
                            <th className="py-2 pl-2.5 pr-3.5 font-medium text-right">Cost (USD)</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#E6EBF0]">
                          {usageBuckets.map((b) => (
                            <tr key={b.provider_id}>
                              <td className="py-2.5 pl-3.5 pr-3 font-mono text-[11px] font-medium text-[#17212B]">
                                {b.provider_id}
                              </td>
                              <td className="px-2.5 py-2.5 text-right text-[#455464]">
                                {b.requests} ({b.ok_requests}/{b.error_requests})
                              </td>
                              <td className="px-2.5 py-2.5 text-right text-[#455464]">
                                {b.measured_requests}/{b.estimated_requests}/{b.unknown_requests}
                              </td>
                              <td className="px-2.5 py-2.5 text-right font-mono text-[11px] text-[#17212B]">
                                {b.input_tokens ?? "unk"} / {b.output_tokens ?? "unk"} /{" "}
                                {b.cached_tokens ?? "—"} / {b.reasoning_tokens ?? "—"}
                              </td>
                              <td className="py-2.5 pl-2.5 pr-3.5 text-right font-mono text-[11px] text-[#17212B]">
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
                    <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                      Immutable verification history ({data.verification.length})
                    </h3>
                    <div className="mt-2 overflow-x-auto rounded-lg border border-[#DDE3EA]">
                      <table className="w-full text-left text-xs">
                        <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                          <tr>
                            <th className="hidden py-2 pl-3.5 pr-3 font-medium sm:table-cell">Verification ID</th>
                            <th className="py-2 pl-3.5 pr-3 font-medium">Kind</th>
                            <th className="px-2.5 py-2 font-medium">Outcome</th>
                            <th className="px-2.5 py-2 font-medium text-right">Score</th>
                            <th className="hidden py-2 pl-3 pr-3.5 font-medium text-right sm:table-cell">Root component</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#E6EBF0] tabular-nums">
                          {data.verification.map((v) => (
                            <tr key={v.verification_id}>
                              <td className="hidden py-2.5 pl-3.5 pr-3 font-mono text-[11px] text-[#455464] sm:table-cell">
                                {shortId(v.verification_id)}
                              </td>
                              <td className="py-2.5 pl-3.5 pr-3 text-[#455464]">
                                {v.result.retrospective ? "Retrospective" : "Original"}
                              </td>
                              <td className="px-2.5 py-2.5">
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
                              <td className="py-2.5 pl-2.5 pr-3.5 text-right font-semibold text-[#17212B] sm:pr-2.5">
                                {v.result.report.confidence.score}/100
                              </td>
                              <td className="hidden py-2.5 pl-3 pr-3.5 text-right font-mono text-[11px] text-[#17212B] sm:table-cell">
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

        {/* 2. CAUSAL CHAIN */}
        {tab === "causal" && (
          <div className="space-y-6">
            {!report || report.causal_chain.length === 0 ? (
              <Notice tone="neutral" title="No qualified causal chain.">
                Host verification did not establish a verified cause-to-symptom
                chain for this investigation. Unverified links are withheld.
              </Notice>
            ) : (
              <ol className="relative space-y-3 border-l-2 border-[#B4D6D8] pl-6">
                {diagnosed && report.root_cause && (
                  <li className="relative">
                    <span className="absolute -left-[31px] top-3 h-3 w-3 rounded-full border-2 border-white bg-[#168449] ring-1 ring-[#168449]" />
                    <div className="rounded-lg border border-[#BCE3CC] border-l-[3px] border-l-[#168449] bg-[#F6FCF8] px-4 py-3.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-[10px] font-semibold uppercase tracking-[0.06em] text-[#15633A]">
                          Selected root cause
                        </span>
                        <span className="font-mono text-[12.5px] font-semibold text-[#17212B]">
                          {report.root_cause.component_id}
                        </span>
                        {report.root_cause.mechanism_code && (
                          <Tag>{humanizeCode(report.root_cause.mechanism_code)}</Tag>
                        )}
                      </div>
                      <p className="mt-1.5 text-[12.5px] leading-5 text-[#14532D]">
                        {report.root_cause.statement}
                      </p>
                    </div>
                  </li>
                )}
                {report.causal_chain.map((step, i) => (
                  <li key={i} className="relative">
                    <span className="absolute -left-[30px] top-3.5 h-2.5 w-2.5 rounded-full border-2 border-white bg-[#0F6A6E] ring-1 ring-[#0F6A6E]" />
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#DDE3EA] border-l-[3px] border-l-[#0F6A6E] bg-white px-4 py-3 text-xs">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-[12.5px] font-semibold text-[#17212B]">
                          {step.from_component}
                        </span>
                        <span className="text-[#758494]" aria-hidden="true">→</span>
                        <span className="font-mono text-[12.5px] font-semibold text-[#17212B]">
                          {step.to_component}
                        </span>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <Tag>{humanizeCode(step.relation)}</Tag>
                        <StatusMark variant="tag" tone="neutral">
                          {humanizeCode(step.status ?? "inferred")}
                        </StatusMark>
                      </div>
                    </div>
                  </li>
                ))}
                {impact?.symptom_component && (
                  <li className="relative">
                    <span className="absolute -left-[30px] top-3.5 h-2.5 w-2.5 rounded-full border-2 border-white bg-[#C46E12] ring-1 ring-[#C46E12]" />
                    <div className="rounded-lg border border-[#F2D29B] border-l-[3px] border-l-[#C46E12] bg-[#FFF9EE] px-4 py-3 text-xs">
                      <span className="text-[10px] font-semibold uppercase tracking-[0.06em] text-[#8A4B08]">
                        Observed symptom component
                      </span>
                      <p className="mt-1 font-mono text-[12.5px] font-semibold text-[#17212B]">
                        {impact.symptom_component}
                      </p>
                    </div>
                  </li>
                )}
              </ol>
            )}

            {report && report.alternatives.length > 0 && (
              <div>
                <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                  Rejected / rival hypotheses evaluated
                </h3>
                <ul className="mt-2 divide-y divide-[#E6EBF0] rounded-lg border border-[#DDE3EA] bg-white">
                  {report.alternatives.map((a) => (
                    <li
                      key={a.hypothesis_id}
                      className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-xs"
                    >
                      <span className="text-[#455464]">{a.statement}</span>
                      <StatusMark
                        variant="tag"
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
          <div className="space-y-3">
            {data.evidence.length === 0 ? (
              <Notice tone="neutral">
                No sanitized evidence snapshots were captured.
              </Notice>
            ) : (
              <div className="divide-y divide-[#DDE3EA] overflow-hidden rounded-lg border border-[#DDE3EA]">
                {data.evidence.map((e) => {
                  const isTarget = highlightEvidence === e.evidence_id;
                  return (
                    <details
                      key={e.evidence_id}
                      id={`evidence-${e.evidence_id}`}
                      open={isTarget || undefined}
                      className={cn(
                        "px-4 py-3 text-xs transition-colors",
                        isTarget ? "bg-[#ECF6F6]/60" : "bg-white hover:bg-[#F8FAFB]",
                      )}
                    >
                      <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2">
                        <div className="flex min-w-0 flex-1 items-start gap-2.5">
                          <span
                            className="details-chevron mt-0.5 text-[#758494] transition-transform duration-150"
                            aria-hidden="true"
                          >
                            {Icons.chevronRight}
                          </span>
                          <div className="min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="font-mono text-[12.5px] font-semibold text-[#0F6A6E]">
                                {e.fact_kind}
                              </span>
                              <StatusMark
                                variant="tag"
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
                            <p className="mt-1 text-[11.5px] text-[#455464]">
                              {previewEvidenceFacts(e)}
                            </p>
                          </div>
                        </div>
                        <div className="shrink-0 text-right font-mono text-[10.5px] text-[#576675] tabular-nums">
                          <div className="font-medium text-[#455464]">
                            {shortId(e.evidence_id)}
                          </div>
                          <div>{formatDateTimeUtc(e.retrieved_at).slice(11, 23)}</div>
                        </div>
                      </summary>

                      <div className="mt-3 space-y-2 border-t border-[#E6EBF0] pl-6 pt-3">
                        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#576675]">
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
                        <pre className="max-h-80 overflow-auto rounded-md border border-[#DDE3EA] bg-[#F4F6F8] p-3 text-[11px] text-[#17212B]">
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
          <div className="space-y-6">
            <section>
              <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                Alternative hypotheses
              </h3>
              {!report || report.alternatives.length === 0 ? (
                <p className="mt-2 text-xs text-[#576675]">
                  No alternative hypotheses recorded.
                </p>
              ) : (
                <ul className="mt-2 space-y-2">
                  {report.alternatives.map((a) => {
                    const tone: Tone =
                      a.status === "contradicted"
                        ? "error"
                        : a.status === "supported"
                          ? "ok"
                          : a.status === "insufficient_evidence"
                            ? "neutral"
                            : "warn";
                    const leftBorder =
                      tone === "error"
                        ? "border-l-[#C82845]"
                        : tone === "ok"
                          ? "border-l-[#168449]"
                          : tone === "warn"
                            ? "border-l-[#C46E12]"
                            : "border-l-[#758494]";
                    return (
                      <li
                        key={a.hypothesis_id}
                        className={cn(
                          "flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#DDE3EA] border-l-[3px] bg-white px-4 py-3 text-xs",
                          leftBorder,
                        )}
                      >
                        <span className="font-medium text-[#17212B]">
                          {a.statement}
                        </span>
                        <StatusMark variant="tag" tone={tone}>
                          {humanizeCode(a.status)}
                        </StatusMark>
                      </li>
                    );
                  })}
                </ul>
              )}
            </section>

            <section>
              <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                Material claim decisions ({verified?.result.claims.length ?? 0})
              </h3>
              {!verified || verified.result.claims.length === 0 ? (
                <p className="mt-2 text-xs text-[#576675]">
                  No claim decisions recorded.
                </p>
              ) : (
                <div className="mt-2 overflow-x-auto rounded-lg border border-[#DDE3EA]">
                  <table className="w-full min-w-[600px] text-left text-xs">
                    <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                      <tr>
                        <th className="py-2 pl-4 pr-3 font-medium">State</th>
                        <th className="px-3 py-2 font-medium">Claim statement &amp; reason</th>
                        <th className="py-2 pl-3 pr-4 font-medium">Evidence</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E6EBF0]">
                      {verified.result.claims.map((claim) => (
                        <tr key={claim.claim_id} className="hover:bg-[#F8FAFB]">
                          <td className="py-2.5 pl-4 pr-3 align-top">
                            <StatusMark
                              variant="tag"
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
                          <td className="px-3 py-2.5 align-top">
                            <p className="font-medium text-[#17212B]">
                              {claim.statement}
                            </p>
                            <p className="mt-0.5 text-[11px] text-[#576675]">
                              {humanizeCode(claim.reason)}
                            </p>
                          </td>
                          <td className="py-2.5 pl-3 pr-4 align-top">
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
          <div className="space-y-6">
            <div className="grid grid-cols-1 divide-y divide-[#E6EBF0] overflow-hidden rounded-lg border border-[#DDE3EA] bg-[#F8FAFB] text-xs sm:grid-cols-3 sm:divide-x sm:divide-y-0">
              <div className="p-4">
                <p className="text-[10.5px] font-semibold uppercase tracking-[0.05em] text-[#576675]">
                  Business cost
                </p>
                <p className="mt-1 font-medium text-[#17212B]">
                  Unknown (no cost policy)
                </p>
              </div>
              <div className="p-4">
                <p className="text-[10.5px] font-semibold uppercase tracking-[0.05em] text-[#576675]">
                  SLA breach / owner
                </p>
                <p className="mt-1 font-medium text-[#17212B]">
                  Unknown (no SLA record)
                </p>
              </div>
              <div className="p-4">
                <p className="text-[10.5px] font-semibold uppercase tracking-[0.05em] text-[#576675]">
                  Potential downstream
                </p>
                <p className="mt-1 font-mono font-medium text-[#17212B]">
                  {impact?.potential_downstream.join(" → ") ||
                    "No downstream path retrieved"}
                </p>
              </div>
            </div>

            {impact && Array.isArray(impact.observed_populations) && impact.observed_populations.length > 0 && (
              <section>
                <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                  Observed populations
                </h3>
                <div className="mt-2 overflow-x-auto rounded-lg border border-[#DDE3EA]">
                  <table className="w-full min-w-[540px] text-left text-xs tabular-nums">
                    <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                      <tr>
                        <th className="py-2 pl-4 pr-3 font-medium">Component</th>
                        <th className="px-2.5 py-2 font-medium text-right">Input</th>
                        <th className="px-2.5 py-2 font-medium text-right">Output</th>
                        <th className="px-2.5 py-2 font-medium text-right">Rejected</th>
                        <th className="px-2.5 py-2 font-medium text-right">Backlog</th>
                        <th className="py-2 pl-3 pr-4 font-medium">Evidence</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E6EBF0]">
                      {impact.observed_populations.map((p, idx) => (
                        <tr key={idx}>
                          <td className="py-2.5 pl-4 pr-3 font-mono text-[11px] font-medium text-[#17212B]">
                            {p.component_id}
                          </td>
                          <td className="px-2.5 py-2.5 text-right">{formatNumber(p.input_count)}</td>
                          <td className="px-2.5 py-2.5 text-right">{formatNumber(p.output_count)}</td>
                          <td className="px-2.5 py-2.5 text-right">{formatNumber(p.rejected_count)}</td>
                          <td className="px-2.5 py-2.5 text-right">{formatNumber(p.backlog_count)}</td>
                          <td className="py-2.5 pl-3 pr-4">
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
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <section>
                  <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                    Confidence score contributions (heuristic)
                  </h3>
                  <p className="mt-1 text-xs text-[#576675]">
                    {report.confidence.explanation}
                  </p>
                  {parsedConfidence.candidates.length === 0 ? (
                    <p className="mt-2 text-xs text-[#576675]">
                      No scored candidate hypotheses available.
                    </p>
                  ) : (
                    <div className="mt-3 space-y-3">
                      {parsedConfidence.candidates.map((cand) => (
                        <div
                          key={cand.key}
                          className="rounded-lg border border-[#DDE3EA] bg-white p-4 text-xs"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono font-semibold text-[#17212B]">
                              {cand.key}
                            </span>
                            <StatusMark
                              variant="tag"
                              tone={cand.score >= 80 ? "ok" : "warn"}
                            >
                              {cand.score}/100 ({cand.band})
                            </StatusMark>
                          </div>
                          {cand.factors.length > 0 && (
                            <dl className="mt-3 space-y-2 tabular-nums">
                              {cand.factors.map((f) => (
                                <div key={f.key} className="space-y-1">
                                  <div className="flex justify-between text-[11px]">
                                    <dt className="text-[#455464]">{f.label}</dt>
                                    <dd
                                      className={
                                        f.isPenalty
                                          ? "font-semibold text-[#9E1C36]"
                                          : "font-medium text-[#17212B]"
                                      }
                                    >
                                      {f.displayValue}
                                      {f.max ? ` / ${f.max}` : ""}
                                    </dd>
                                  </div>
                                  {f.max && (
                                    <div className="h-1.5 overflow-hidden rounded-full bg-[#E6EBF0]">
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
                            <p className="mt-2.5 text-[11px] font-medium text-[#8A4B08]">
                              Blocking gates: {cand.blocking.join(", ")}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </section>

                <section className="space-y-4">
                  <div>
                    <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                      Missing evidence
                    </h3>
                    {report.missing_evidence.length === 0 ? (
                      <p className="mt-1.5 text-xs font-medium text-[#15633A]">
                        No blocking gaps reported.
                      </p>
                    ) : (
                      <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-[#8A4B08]">
                        {report.missing_evidence.map((m, i) => (
                          <li key={i}>{m}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                  {report.limitations.length > 0 && (
                    <div>
                      <h3 className="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                        Method limitations
                      </h3>
                      <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-[#455464]">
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
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div
                role="group"
                aria-label="Filter trace events"
                className="inline-flex rounded-md border border-[#CFD7E0] bg-[#F4F6F8] p-0.5"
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
                      "h-6 rounded px-2.5 text-xs font-medium transition-colors",
                      traceFilter === f.id
                        ? "bg-white text-[#17212B] shadow-[0_1px_2px_rgba(16,24,40,0.08)]"
                        : "text-[#576675] hover:text-[#17212B]",
                    )}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
              <span className="text-[11px] font-medium text-[#576675] tabular-nums">
                {traceEntries.length} events
              </span>
            </div>

            {traceEntries.length === 0 ? (
              <Notice tone="neutral">No matching trace events.</Notice>
            ) : (
              <div className="divide-y divide-[#E6EBF0] overflow-hidden rounded-lg border border-[#DDE3EA]">
                {traceEntries.map(({ entry, meta }) => (
                  <details
                    key={entry.seq}
                    className="bg-white px-3.5 py-2.5 text-xs transition-colors hover:bg-[#F8FAFB]"
                  >
                    <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2">
                      <div className="flex min-w-0 flex-wrap items-center gap-2.5">
                        <span
                          className="details-chevron text-[#758494] transition-transform duration-150"
                          aria-hidden="true"
                        >
                          {Icons.chevronRight}
                        </span>
                        <span className="w-6 shrink-0 font-mono text-[10.5px] text-[#576675] tabular-nums">
                          #{String(entry.seq).padStart(2, "0")}
                        </span>
                        <StatusMark tone={meta.tone}>{meta.label}</StatusMark>
                        {meta.detail && (
                          <span className="truncate font-mono text-[11px] text-[#455464]">
                            {meta.detail}
                          </span>
                        )}
                      </div>
                      <div className="ml-auto shrink-0 font-mono text-[10.5px] text-[#576675] tabular-nums whitespace-nowrap">
                        <span className="font-medium text-[#17212B]">
                          {firstTraceTs
                            ? formatDeltaMs(firstTraceTs, entry.occurred_at)
                            : ""}
                        </span>{" "}
                        · {formatDateTimeUtc(entry.occurred_at).slice(11, 23)}
                      </div>
                    </summary>
                    <pre className="mt-2.5 ml-6 max-h-64 overflow-auto rounded-md border border-[#DDE3EA] bg-[#F4F6F8] p-2.5 text-[11px] text-[#17212B]">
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
          <div className="space-y-4">
            <dl className="divide-y divide-[#E6EBF0] rounded-lg border border-[#DDE3EA] bg-white text-xs">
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
              ].map((row) => (
                <div
                  key={row.label}
                  className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5"
                >
                  <dt className="text-[#576675]">{row.label}</dt>
                  <dd className="flex min-w-0 items-center gap-2">
                    <code className="truncate font-mono text-[11px] text-[#17212B]">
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

            <details className="rounded-lg border border-[#DDE3EA] bg-[#F8FAFB] px-4 py-3 text-xs">
              <summary className="flex cursor-pointer items-center gap-2 font-medium text-[#455464] hover:text-[#17212B]">
                <span
                  className="details-chevron text-[#758494] transition-transform duration-150"
                  aria-hidden="true"
                >
                  {Icons.chevronRight}
                </span>
                Full exported JSON package
              </summary>
              <pre className="mt-2.5 max-h-[480px] overflow-auto rounded-md border border-[#DDE3EA] bg-white p-3 text-[11px] text-[#17212B]">
                {JSON.stringify(data, null, 2)}
              </pre>
            </details>
          </div>
        )}
      </div>
    </Panel>
  );
}
