import { useEffect, useState } from "react";
import { fetchDataSources } from "../../api/client";
import type { DataSourcesResponse, NavSection } from "../../types/api";
import { RETAINED_DEMO_RECORDS, copyToClipboard } from "../../lib/format";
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
  onOpenInvestigation: (jobId: string) => void;
}) {
  const [meta, setMeta] = useState<DataSourcesResponse | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    void fetchDataSources(controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) setMeta(res);
      })
      .catch(() => {
        /* Gracefully show unknown dashes if metadata unavailable */
      });
    return () => controller.abort();
  }, []);

  const policy = meta?.runtime_policy;

  return (
    <div className="space-y-6">
      <PageTitle
        title="Demo Lab"
        description="Controlled evaluation workspace separated from operational monitoring. Viewing or inspecting records consumes zero model quota."
      />

      <Notice tone="neutral" role="note" title="Evaluation boundary.">
        Fault injections are not exposed as UI buttons or API endpoints. Run
        simulator controls strictly from an operator shell inside the isolated{" "}
        <code className="font-mono">simulator</code> container; Custodian itself
        holds SELECT-only access.
      </Notice>

      {/* Authority Separation & Safeguards */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        <Panel className="overflow-hidden">
          <div className="border-b border-[#ECEFF2] px-4 py-3">
            <h2 className="text-[14px] font-semibold text-[#111318]">
              Role &amp; authority boundary
            </h2>
          </div>
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#ECEFF2] bg-[#FAFBFB] text-[11px] font-medium text-[#5D6673]">
              <tr>
                <th className="py-2 pl-4 pr-3 font-medium">Actor</th>
                <th className="px-3 py-2 font-medium">DB Role</th>
                <th className="py-2 pl-3 pr-4 font-medium">Permitted scope</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECEFF2]">
              <tr>
                <td className="py-2.5 pl-4 pr-3 font-medium text-[#111318]">
                  Operator CLI (external)
                </td>
                <td className="px-3 py-2.5 font-mono text-[11px] text-[#92400E]">
                  logiflow_writer
                </td>
                <td className="py-2.5 pl-3 pr-4 text-[#434B56]">
                  Runs synthetic ticks &amp; controlled scenario commands inside
                  the isolated simulator container.
                </td>
              </tr>
              <tr>
                <td className="py-2.5 pl-4 pr-3 font-medium text-[#111318]">
                  Custodian investigator
                </td>
                <td className="px-3 py-2.5 font-mono text-[11px] text-[#166534]">
                  custodian_reader
                </td>
                <td className="py-2.5 pl-3 pr-4 text-[#434B56]">
                  SELECT on 15 curated <code className="font-mono">observe.*</code>{" "}
                  views only. Zero write, DDL, or ground-truth label access.
                </td>
              </tr>
            </tbody>
          </table>
        </Panel>

        <Panel className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-[#ECEFF2] px-4 py-3">
            <h2 className="text-[14px] font-semibold text-[#111318]">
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
                  "px-3.5 py-2.5",
                  idx >= 2 ? "border-t border-[#ECEFF2]" : "",
                  idx === 2 ? "sm:border-t-0" : "",
                  idx % 2 === 1 ? "border-l border-[#ECEFF2] sm:border-l-0" : "",
                  idx % 3 !== 0 ? "sm:border-l sm:border-[#ECEFF2]" : "",
                ].join(" ")}
              >
                <dt className="text-[11px] text-[#5D6673]">{item.label}</dt>
                <dd className="mt-0.5 font-medium text-[#111318] tabular-nums">
                  {item.value}
                </dd>
              </div>
            ))}
          </dl>
        </Panel>
      </div>

      {/* Recommended Guided Live Walkthrough */}
      <Panel className="overflow-hidden">
        <div className="border-b border-[#ECEFF2] px-4 py-3">
          <h2 className="text-[14px] font-semibold text-[#111318]">
            Recommended live evaluation sequence
          </h2>
        </div>
        <ol className="divide-y divide-[#ECEFF2]">
          {[
            {
              step: "1",
              title: "Healthy baseline telemetry",
              tag: "Live synthetic",
              tone: "ok" as const,
              desc: "Inspect real 30-second LogiFlow windows, reconciliation, quality ratios, and capacity headroom.",
              cta: "Open Live Monitoring",
              onClick: () => onNavigate("monitoring"),
            },
            {
              step: "2",
              title: RETAINED_DEMO_RECORDS.t01.label,
              tag: "Retained live Gemini",
              tone: "ok" as const,
              desc: RETAINED_DEMO_RECORDS.t01.summary,
              cta: "Inspect T01 (100/100)",
              primary: true,
              onClick: () =>
                onOpenInvestigation(RETAINED_DEMO_RECORDS.t01.jobId),
            },
            {
              step: "3",
              title: RETAINED_DEMO_RECORDS.t02Latest.label,
              tag: "Provider unavailable",
              tone: "warn" as const,
              desc: RETAINED_DEMO_RECORDS.t02Latest.summary,
              cta: "Inspect T02 (0/100)",
              onClick: () =>
                onOpenInvestigation(RETAINED_DEMO_RECORDS.t02Latest.jobId),
            },
            {
              step: "4",
              title: "Read-only boundary & unimplemented integrations",
              tag: "Security proof",
              tone: "neutral" as const,
              desc: "Verify dynamic SELECT-only PostgreSQL grants, closed 11-tool registry, and honest integration limits.",
              cta: "Open Data Sources",
              onClick: () => onNavigate("sources"),
            },
          ].map((row) => (
            <li
              key={row.step}
              className="flex flex-wrap items-center justify-between gap-4 px-4 py-3"
            >
              <div className="flex min-w-0 flex-1 items-start gap-3">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-[#D5DAE0] bg-[#F7F8F9] text-[11px] font-semibold text-[#111318] tabular-nums">
                  {row.step}
                </span>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[13px] font-medium text-[#111318]">
                      {row.title}
                    </span>
                    <StatusMark tone={row.tone}>{row.tag}</StatusMark>
                  </div>
                  <p className="mt-0.5 text-xs text-[#5D6673]">{row.desc}</p>
                </div>
              </div>
              <Button
                size="sm"
                variant={row.primary ? "primary" : "default"}
                onClick={row.onClick}
                className="shrink-0"
              >
                {row.cta}
              </Button>
            </li>
          ))}
        </ol>
      </Panel>

      {/* Supported Operator CLI Scenarios */}
      <Panel className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#ECEFF2] px-4 py-3">
          <div>
            <h2 className="text-[14px] font-semibold text-[#111318]">
              Supported simulator fault scenarios
            </h2>
            <p className="text-[11px] text-[#5D6673]">
              Changes apply at the next aligned 30s bucket boundary. Wait
              35–45 seconds to observe new finalized windows in Live Monitoring.
            </p>
          </div>
          <Tag>Operator shell only</Tag>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[780px] text-left text-xs">
            <thead className="border-b border-[#ECEFF2] bg-[#FAFBFB] text-[11px] font-medium text-[#5D6673]">
              <tr>
                <th className="py-2 pl-4 pr-3 font-medium">ID</th>
                <th className="px-3 py-2 font-medium">Mechanism &amp; observed signal</th>
                <th className="py-2 pl-3 pr-4 font-medium">Operator command</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECEFF2]">
              {SIMULATOR_SCENARIOS.map((sc) => (
                <tr key={sc.id}>
                  <td className="py-3 pl-4 pr-3 align-top font-mono text-[11px] font-semibold text-[#111318] whitespace-nowrap">
                    {sc.code}
                  </td>
                  <td className="px-3 py-3 align-top max-w-[300px]">
                    <p className="font-medium text-[#111318]">{sc.name}</p>
                    <p className="mt-0.5 text-[11px] leading-4 text-[#5D6673]">
                      {sc.signal}
                    </p>
                  </td>
                  <td className="py-3 pl-3 pr-4 align-top">
                    <div className="flex items-start justify-between gap-2 rounded-md border border-[#E3E6EA] bg-[#F6F8FA] px-2.5 py-2">
                      <code className="whitespace-pre-wrap break-words font-mono text-[11px] leading-4 text-[#111318]">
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
        <div className="grid grid-cols-1 gap-3 border-t border-[#ECEFF2] bg-[#FAFBFB] px-4 py-3 md:grid-cols-2">
          <div className="flex items-center justify-between gap-2 rounded-md border border-[#E3E6EA] bg-white px-3 py-2 text-xs">
            <div className="min-w-0">
              <p className="text-[10px] font-medium uppercase tracking-[0.04em] text-[#5D6673]">
                Independent reader reconciliation
              </p>
              <code className="font-mono text-[11px] text-[#111318]">
                make verify-source
              </code>
            </div>
            <CopyCommandButton command="make verify-source" />
          </div>
          <div className="flex items-center justify-between gap-2 rounded-md border border-[#E3E6EA] bg-white px-3 py-2 text-xs">
            <div className="min-w-0">
              <p className="text-[10px] font-medium uppercase tracking-[0.04em] text-[#5D6673]">
                Detector poll status
              </p>
              <code className="font-mono text-[11px] text-[#111318]">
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
