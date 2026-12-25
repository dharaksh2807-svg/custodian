import { useEffect, useState } from "react";
import { fetchDataSources, fetchIncidents } from "../../api/client";
import type { DataSourcesResponse, IncidentItem, NavSection } from "../../types/api";
import {
  copyToClipboard,
  getEffectiveIncidentStatus,
  selectKeyIncidents,
} from "../../lib/format";
import {
  Button,
  Icons,
  Notice,
  PageTitle,
  Panel,
  StatusMark,
  Tag,
} from "../../components/ui/primitives";

const SIMULATOR_SCENARIOS = [
  {
    id: "v2",
    code: "T01",
    name: "SQL transform filter (v2)",
    signal: "Filters status <> 'delivered' at the next boundary. Completeness drops by ~1/3 with zero validation errors.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --transform v2",
  },
  {
    id: "contract2",
    code: "T02",
    name: "Schema contract mismatch (v2)",
    signal: "Emits object status payload; strict validator rejects 100% of events and output halts.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --contract 2",
  },
  {
    id: "capacity",
    code: "T03",
    name: "API rate limit / 429 backlog",
    signal: "Limits source capacity to 2 successful requests/window, producing HTTP 429 responses and queue backlog.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --capacity 2",
  },
  {
    id: "dups",
    code: "T04",
    name: "Duplicate intake + aggregate join (v3)",
    signal: "Resends event IDs while v3 joins before dedup, inflating reported window_stats above the unique sink.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --duplicates --transform v3",
  },
  {
    id: "mapping",
    code: "T05",
    name: "Silent status mapping regression (v4)",
    signal: "Swaps created ↔ delivered; pipeline succeeds while sequence invariant checks catch status regressions.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --transform v4",
  },
  {
    id: "surge",
    code: "T06",
    name: "Healthy demand surge control",
    signal: "Doubles arrival volume with valid rules; negative control should avoid false-positive incidents.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --volume 2",
  },
  {
    id: "recover",
    code: "Reset",
    name: "Restore normal operation",
    signal: "Clears fault controls and restores healthy intake; wait two finalized 30s windows for detector rearm.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control",
  },
];

function CopyCommandButton({ command }: { command: string }) {
  const [copied, setCopied] = useState(false);

  async function onCopy() {
    if (await copyToClipboard(command)) {
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    }
  }

  return (
    <Button
      size="sm"
      onClick={() => void onCopy()}
      ariaLabel={`Copy command: ${command}`}
      className="shrink-0"
    >
      {copied ? Icons.check : Icons.copy}
      <span>{copied ? "Copied" : "Copy"}</span>
    </Button>
  );
}

export function DemoLabSection({
  onNavigate,
  onOpenInvestigation,
}: {
  onNavigate: (section: NavSection) => void;
  onOpenInvestigation: (jobId: string, tab?: "summary" | "remediation") => void;
}) {
  const [meta, setMeta] = useState<DataSourcesResponse | null>(null);
  const [recentIncidents, setRecentIncidents] = useState<IncidentItem[] | null>(
    null,
  );

  useEffect(() => {
    const controller = new AbortController();
    void fetchDataSources(controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) setMeta(res);
      })
      .catch(() => {
        /* Gracefully show unknown dashes if metadata unavailable */
      });
    void fetchIncidents({ limit: 50 }, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) setRecentIncidents(res.items);
      })
      .catch(() => {
        if (!controller.signal.aborted) setRecentIncidents([]);
      });
    return () => controller.abort();
  }, []);

  const policy = meta?.runtime_policy;
  const { acceptedT01, latestT02 } = selectKeyIncidents(recentIncidents);
  const t01Eff = acceptedT01 ? getEffectiveIncidentStatus(acceptedT01) : null;
  const t02Eff = latestT02 ? getEffectiveIncidentStatus(latestT02) : null;
  const t01Provider =
    acceptedT01?.actual_provider ?? acceptedT01?.requested_provider ?? null;
  const t02Provider =
    latestT02?.actual_provider ?? latestT02?.requested_provider ?? null;

  const steps = [
    {
      step: "1",
      stage: "Healthy baseline",
      title: "Healthy baseline telemetry",
      tag: "Live synthetic",
      tone: "ok" as const,
      desc: "Inspect real 30-second LogiFlow windows, reconciliation, quality ratios, and capacity headroom.",
      cta: "Open Live Monitoring",
      onClick: () => onNavigate("monitoring"),
    },
    {
      step: "2",
      stage: "T01 reference",
      title: "T01 · Transform filter (v2)",
      tag: t01Eff
        ? `${t01Eff.label}${t01Provider ? ` · ${t01Provider}` : ""}`
        : recentIncidents === null
          ? "Loading…"
          : "Unavailable",
      tone: t01Eff?.tone ?? ("neutral" as const),
      desc: acceptedT01
        ? `Latest backend status for ${acceptedT01.component_id} (${acceptedT01.metric_name}): ${t01Eff?.label}${acceptedT01.verification_count ? ` across ${acceptedT01.verification_count} verification${acceptedT01.verification_count === 1 ? "" : "s"}` : ""}.`
        : recentIncidents === null
          ? "Loading latest T01 status from the backend API."
          : "No T01 completeness investigation returned by the backend.",
      cta: acceptedT01?.investigation_id
        ? `Inspect T01 (${t01Eff?.shortLabel ?? "open"})`
        : "Open Incidents",
      primary: Boolean(acceptedT01?.investigation_id),
      onClick: () =>
        acceptedT01?.investigation_id
          ? onOpenInvestigation(acceptedT01.investigation_id)
          : onNavigate("incidents"),
    },
    {
      step: "3",
      stage: "Latest T02",
      title: "T02 · Schema mismatch (v2)",
      tag: t02Eff
        ? `${t02Eff.label}${t02Provider ? ` · ${t02Provider}` : ""}`
        : recentIncidents === null
          ? "Loading…"
          : "Unavailable",
      tone: t02Eff?.tone ?? ("neutral" as const),
      desc: latestT02
        ? `Most recent backend run on ${latestT02.component_id} (${latestT02.metric_name}): ${t02Eff?.label}${latestT02.prompt_version ? ` under ${latestT02.prompt_version}` : ""}${latestT02.termination_code ? ` (${latestT02.termination_code})` : ""}.`
        : recentIncidents === null
          ? "Loading latest T02 status from the backend API."
          : "No T02 contract rejection investigation returned by the backend.",
      cta: latestT02?.investigation_id
        ? `Inspect T02 (${t02Eff?.shortLabel ?? "open"})`
        : "Open Incidents",
      onClick: () =>
        latestT02?.investigation_id
          ? onOpenInvestigation(latestT02.investigation_id)
          : onNavigate("incidents"),
    },
    {
      step: "4",
      stage: "Level 2 review",
      title: "Recommendation, assessment & approval package",
      tag: "not_applied · 0 AI",
      tone: "accent" as const,
      desc: "Inspect the retained genuine recommendation, risk/impact assessment (separate 90→60 populations), immutable approval package, test-only decision history, and JSON/Markdown exports.",
      cta: acceptedT01?.investigation_id
        ? "Open Approval Package"
        : "Open Incidents",
      onClick: () =>
        acceptedT01?.investigation_id
          ? onOpenInvestigation(acceptedT01.investigation_id, "remediation")
          : onNavigate("incidents"),
    },
    {
      step: "5",
      stage: "Judge workspace",
      title: "Sample & custom incident imports",
      tag: "Session-isolated",
      tone: "neutral" as const,
      desc: "Discover credential-free sample evaluation and isolated custom-bundle import with session-scoped recommendation and review APIs.",
      cta: "Open Import Incident",
      onClick: () => onNavigate("import"),
    },
    {
      step: "6",
      stage: "Security boundary",
      title: "Read-only boundary & unimplemented integrations",
      tag: "Security proof",
      tone: "neutral" as const,
      desc: "Verify dynamic SELECT-only PostgreSQL grants, closed read-only tool registry, and honest integration limits.",
      cta: "Open Data Sources",
      onClick: () => onNavigate("sources"),
    },
  ];

  return (
    <div className="space-y-7">
      <PageTitle
        title="Demo Lab"
        description="Structured evaluation guide separated from operational monitoring. Inspecting retained records consumes zero model quota."
      />

      <Notice tone="neutral" role="note" title="Evaluation boundary.">
        Fault injections are not exposed as UI buttons or API endpoints. Run
        simulator controls strictly from an operator shell inside the isolated{" "}
        <code className="font-mono">simulator</code> container; Custodian itself
        holds SELECT-only access.
      </Notice>

      {/* Recommended Guided Live Walkthrough — 4-Stage Grid */}
      <Panel className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E6EBF0] px-4 py-3.5">
          <div>
            <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
              Recommended live evaluation sequence
            </h2>
            <p className="text-[11.5px] text-[#576675]">
              Follow these four stages to demonstrate baseline telemetry, verified RCA, truthful abstention, and least-privilege access.
            </p>
          </div>
          <Tag>Read-only walkthrough</Tag>
        </div>

        <ol className="grid grid-cols-1 divide-y divide-[#E6EBF0] md:grid-cols-2 md:divide-y-0 xl:grid-cols-3">
          {steps.map((row, idx) => (
            <li
              key={row.step}
              className={[
                "flex flex-col justify-between gap-4 p-4",
                idx % 2 === 1 ? "md:border-l md:border-[#E6EBF0] xl:border-l-0" : "",
                idx >= 2 ? "md:border-t md:border-[#E6EBF0]" : "",
                idx === 2 ? "xl:border-t-0" : "",
                idx % 3 !== 0 ? "xl:border-l xl:border-[#E6EBF0]" : "",
              ].join(" ")}
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-[#0F6A6E] text-[11px] font-semibold text-white tabular-nums">
                    {row.step}
                  </span>
                  <StatusMark variant="tag" tone={row.tone}>
                    {row.tag}
                  </StatusMark>
                </div>
                <div>
                  <p className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-[#576675]">
                    {row.stage}
                  </p>
                  <p className="mt-0.5 text-[13.5px] font-semibold text-[#17212B] leading-5">
                    {row.title}
                  </p>
                </div>
                <p className="text-xs leading-5 text-[#455464]">{row.desc}</p>
              </div>
              <Button
                size="sm"
                variant={row.primary ? "primary" : "default"}
                onClick={row.onClick}
                className="w-full"
              >
                {row.cta}
              </Button>
            </li>
          ))}
        </ol>
      </Panel>

      {/* Authority Separation & Safeguards */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        <Panel className="overflow-hidden">
          <div className="border-b border-[#E6EBF0] px-4 py-3.5">
            <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
              Role &amp; authority boundary
            </h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[460px] text-left text-xs">
              <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
                <tr>
                  <th className="py-2 pl-4 pr-3 font-medium">Actor</th>
                  <th className="px-3 py-2 font-medium">DB Role</th>
                  <th className="py-2 pl-3 pr-4 font-medium">Permitted scope</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E6EBF0]">
                <tr>
                  <td className="py-3 pl-4 pr-3 font-semibold text-[#17212B]">
                    Operator CLI (external)
                  </td>
                  <td className="px-3 py-3 font-mono text-[11px] font-medium text-[#8A4B08]">
                    logiflow_writer
                  </td>
                  <td className="py-3 pl-3 pr-4 text-[#455464]">
                    Runs synthetic ticks &amp; controlled scenario commands inside
                    the isolated simulator container.
                  </td>
                </tr>
                <tr>
                  <td className="py-3 pl-4 pr-3 font-semibold text-[#17212B]">
                    Custodian investigator
                  </td>
                  <td className="px-3 py-3 font-mono text-[11px] font-medium text-[#15633A]">
                    custodian_reader
                  </td>
                  <td className="py-3 pl-3 pr-4 text-[#455464]">
                    SELECT on 15 curated <code className="font-mono">observe.*</code>{" "}
                    views only. Zero write, DDL, or ground-truth label access.
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </Panel>

        <Panel className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-[#E6EBF0] px-4 py-3.5">
            <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
              Active runtime safeguards
            </h2>
            <Tag>Continuation paused</Tag>
          </div>
          <dl className="grid grid-cols-2 text-xs sm:grid-cols-3">
            {[
              {
                label: "Auto monitoring",
                value: policy
                  ? policy.auto_monitoring_enabled
                    ? `On (${policy.detect_poll_sec}s)`
                    : "Off"
                  : "—",
              },
              {
                label: "Auto-AI dispatch",
                value: policy
                  ? policy.auto_investigation_enabled
                    ? "On (live)"
                    : "Off"
                  : "—",
              },
              {
                label: "Provider mode",
                value: policy ? policy.provider_mode : "—",
              },
              {
                label: "Daily cap / reserve",
                value: policy
                  ? `${policy.daily_request_cap} / ${policy.demo_reserve} demo`
                  : "—",
              },
              {
                label: "Job limits",
                value: policy
                  ? `${policy.job_max_requests} req · ${policy.job_max_tools} tools`
                  : "—",
              },
              {
                label: "Timeout / retries",
                value: policy
                  ? `${policy.job_timeout_sec}s · ${policy.provider_max_retries}`
                  : "—",
              },
            ].map((item, idx) => (
              <div
                key={item.label}
                className={[
                  "px-3.5 py-3",
                  idx >= 2 ? "border-t border-[#E6EBF0]" : "",
                  idx === 2 ? "sm:border-t-0" : "",
                  idx % 2 === 1 ? "border-l border-[#E6EBF0] sm:border-l-0" : "",
                  idx % 3 !== 0 ? "sm:border-l sm:border-[#E6EBF0]" : "",
                ].join(" ")}
              >
                <dt className="text-[11px] text-[#576675]">{item.label}</dt>
                <dd className="mt-1 font-semibold text-[#17212B] tabular-nums">
                  {item.value}
                </dd>
              </div>
            ))}
          </dl>
        </Panel>
      </div>

      {/* Supported Operator CLI Scenarios */}
      <Panel className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E6EBF0] px-4 py-3.5">
          <div>
            <h2 className="text-[14.5px] font-semibold tracking-[-0.01em] text-[#17212B]">
              Supported simulator fault scenarios
            </h2>
            <p className="text-[11.5px] text-[#576675]">
              Changes apply at the next aligned 30s bucket boundary. Wait
              35–45 seconds to observe new finalized windows in Live Monitoring.
            </p>
          </div>
          <Tag>Operator shell only</Tag>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[780px] text-left text-xs">
            <thead className="border-b border-[#E6EBF0] bg-[#F8FAFB] text-[11px] font-medium text-[#576675]">
              <tr>
                <th className="py-2 pl-4 pr-3 font-medium">ID</th>
                <th className="px-3 py-2 font-medium">Mechanism &amp; observed signal</th>
                <th className="py-2 pl-3 pr-4 font-medium">Operator command</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E6EBF0]">
              {SIMULATOR_SCENARIOS.map((sc) => (
                <tr key={sc.id} className="hover:bg-[#F8FAFB]">
                  <td className="py-3 pl-4 pr-3 align-top whitespace-nowrap">
                    <span
                      className={
                        sc.code === "Reset"
                          ? "inline-flex rounded border border-[#BCE3CC] bg-[#F1FAF5] px-1.5 py-0.5 font-mono text-[10.5px] font-semibold text-[#15633A]"
                          : "inline-flex rounded border border-[#DDE3EA] bg-[#F4F6F8] px-1.5 py-0.5 font-mono text-[10.5px] font-semibold text-[#17212B]"
                      }
                    >
                      {sc.code}
                    </span>
                  </td>
                  <td className="max-w-[300px] px-3 py-3 align-top">
                    <p className="font-semibold text-[#17212B]">{sc.name}</p>
                    <p className="mt-0.5 text-[11px] leading-4 text-[#576675]">
                      {sc.signal}
                    </p>
                  </td>
                  <td className="py-3 pl-3 pr-4 align-top">
                    <div className="flex items-start justify-between gap-2 rounded-md border border-[#DDE3EA] bg-[#F4F6F8] px-3 py-2">
                      <code className="whitespace-pre-wrap break-words font-mono text-[11px] leading-4 text-[#17212B]">
                        {sc.command}
                      </code>
                      <CopyCommandButton command={sc.command} />
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="grid grid-cols-1 gap-3 border-t border-[#E6EBF0] bg-[#F8FAFB] px-4 py-3 md:grid-cols-2">
          <div className="flex items-center justify-between gap-2 rounded-md border border-[#DDE3EA] bg-white px-3.5 py-2.5 text-xs">
            <div className="min-w-0">
              <p className="text-[10px] font-semibold uppercase tracking-[0.05em] text-[#576675]">
                Independent reader reconciliation
              </p>
              <code className="font-mono text-[11.5px] font-medium text-[#17212B]">
                make verify-source
              </code>
            </div>
            <CopyCommandButton command="make verify-source" />
          </div>
          <div className="flex items-center justify-between gap-2 rounded-md border border-[#DDE3EA] bg-white px-3.5 py-2.5 text-xs">
            <div className="min-w-0">
              <p className="text-[10px] font-semibold uppercase tracking-[0.05em] text-[#576675]">
                Detector poll status
              </p>
              <code className="font-mono text-[11.5px] font-medium text-[#17212B]">
                make verify-detector
              </code>
            </div>
            <CopyCommandButton command="make verify-detector" />
          </div>
        </div>
      </Panel>
    </div>
  );
}
