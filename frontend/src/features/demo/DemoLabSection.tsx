import { useEffect, useState } from "react";
import { fetchDataSources } from "../../api/client";
import type { DataSourcesResponse, NavSection } from "../../types/api";
import { RETAINED_DEMO_RECORDS, copyToClipboard } from "../../lib/format";
import {
  Badge,
  Button,
  Card,
  Icons,
  SectionHeader,
} from "../../components/ui/primitives";

const SIMULATOR_SCENARIOS = [
  {
    id: "v2",
    title: "T01 · SQL Transform Filter (v2)",
    effect: "Filters status <> 'delivered' at the next 30s bucket boundary. Completeness drops by ~1/3 with zero validation errors.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --transform v2",
  },
  {
    id: "contract2",
    title: "T02 · Schema Contract Mismatch (v2)",
    effect: "Sends an incompatible object status payload; strict validator rejects 100% of events and downstream output stops.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --contract 2",
  },
  {
    id: "capacity",
    title: "T03 · API Rate Limit / 429 Backlog",
    effect: "Restricts source API capacity to 2 successful requests per 30s window, triggering real HTTP 429 responses and backlog growth.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --capacity 2",
  },
  {
    id: "dups",
    title: "T04 · Duplicate Intake + Aggregate Join (v3)",
    effect: "Re-sends event IDs with new intake IDs while transform v3 executes a pre-dedup join, inflating reported window output vs. unique sink.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --duplicates --transform v3",
  },
  {
    id: "mapping",
    title: "T05 · Silent Status Mapping Regression (v4)",
    effect: "Swaps created ↔ delivered mapping; pipeline succeeds structurally while invalid sequence checks detect status regressions.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --transform v4",
  },
  {
    id: "surge",
    title: "T06 · Healthy Demand Surge Control",
    effect: "Doubles normal arrival volume with healthy rules; detector should treat it as surge rather than firing a false-positive incident.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control --volume 2",
  },
  {
    id: "recover",
    title: "Recover / Restore Normal Operation",
    effect: "Clears fault controls and restores healthy intake; allow two finalized healthy 30s windows for the detector to rearm.",
    command: "docker compose exec -T simulator python -m logiflow.simulator control",
  },
];

function CommandBlock({
  label,
  command,
}: {
  label: string;
  command: string;
}) {
  const [copied, setCopied] = useState(false);

  async function onCopy() {
    const ok = await copyToClipboard(command);
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    }
  }

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-950/80 p-2.5">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-medium text-slate-400">{label}</span>
        <button
          type="button"
          onClick={() => void onCopy()}
          className="inline-flex items-center gap-1 rounded px-2 py-0.5 text-[11px] text-sky-300 transition hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-sky-400"
        >
          {copied ? Icons.check : Icons.copy}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="mt-1.5 whitespace-pre-wrap break-words font-mono text-[11px] leading-5 text-slate-200">
        <code>{command}</code>
      </pre>
    </div>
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
        /* Policy panel gracefully falls back to unknown indicators */
      });
    return () => controller.abort();
  }, []);

  const policy = meta?.runtime_policy;

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Demo Lab"
        subtitle="Guided hackathon walkthrough separating operator simulator controls from the read-only investigator."
      />

      {/* Explicit Trust / Authority Separation */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="border-amber-800/40 bg-amber-950/15">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-amber-200">
              Operator Simulator Controls (External CLI Only)
            </h3>
            <Badge tone="warn">logiflow_writer</Badge>
          </div>
          <p className="mt-2 text-xs leading-5 text-slate-300">
            Fault injections and recovery commands run strictly inside the
            isolated <code className="text-amber-200">simulator</code> container
            via operator CLI.{" "}
            <strong>
              This dashboard intentionally provides no fault-injection or write
              buttons
            </strong>{" "}
            so the API and investigation agent never gain source-write paths.
          </p>
        </Card>

        <Card className="border-emerald-800/40 bg-emerald-950/15">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-emerald-200">
              Custodian Investigator Authority
            </h3>
            <Badge tone="ok">{Icons.shield} custodian_reader (SELECT only)</Badge>
          </div>
          <p className="mt-2 text-xs leading-5 text-slate-300">
            Custodian can only read curated{" "}
            <code className="text-emerald-200">observe.*</code> views and write
            to its own separate{" "}
            <code className="text-emerald-200">custodian</code> metadata
            database. Zero remediation execution, zero source-DB write grants,
            zero ground-truth labels in runtime context.
          </p>
        </Card>
      </div>

      {/* Live Guardrails & Auto-Dispatch Distinction */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base font-semibold text-slate-50">
            Runtime dispatch &amp; safeguard policy
          </h3>
          <Badge tone="neutral">Continuation PAUSED</Badge>
        </div>
        <p className="mt-1 text-xs text-slate-400">
          Automatic statistical monitoring and automatic AI investigations are
          explicitly decoupled. Viewing this demo consumes zero Gemini requests.
        </p>
        <dl className="mt-4 grid grid-cols-2 gap-3 text-xs sm:grid-cols-3 xl:grid-cols-6">
          <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-2.5">
            <dt className="text-slate-400">Auto Monitoring</dt>
            <dd className="mt-1 font-semibold text-emerald-300">
              {policy
                ? policy.auto_monitoring_enabled
                  ? `ON (${policy.detect_poll_sec}s)`
                  : "OFF"
                : "—"}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-2.5">
            <dt className="text-slate-400">Auto AI Dispatch</dt>
            <dd className="mt-1 font-semibold text-amber-200">
              {policy
                ? policy.auto_investigation_enabled
                  ? "ON (live)"
                  : "OFF (safe)"
                : "—"}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-2.5">
            <dt className="text-slate-400">Provider Mode</dt>
            <dd className="mt-1 font-mono text-slate-100">
              {policy ? `${policy.provider_mode} (${policy.provider_model})` : "—"}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-2.5">
            <dt className="text-slate-400">Daily Cap / Reserve</dt>
            <dd className="mt-1 text-slate-100 tabular-nums">
              {policy
                ? `${policy.daily_request_cap} / ${policy.demo_reserve} demo`
                : "—"}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-2.5">
            <dt className="text-slate-400">Job Limits</dt>
            <dd className="mt-1 text-slate-100 tabular-nums">
              {policy
                ? `${policy.job_max_requests} req · ${policy.job_max_tools} tools`
                : "—"}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-2.5">
            <dt className="text-slate-400">Timeout / Retries</dt>
            <dd className="mt-1 text-slate-100 tabular-nums">
              {policy
                ? `${policy.job_timeout_sec}s · ${policy.provider_max_retries} retry`
                : "—"}
            </dd>
          </div>
        </dl>
      </Card>

      {/* Provenance Legend */}
      <Card>
        <h3 className="text-sm font-semibold text-slate-100">
          Evidence provenance legend
        </h3>
        <div className="mt-3 grid grid-cols-1 gap-2.5 text-xs sm:grid-cols-2 xl:grid-cols-4">
          <div className="rounded-lg border border-slate-800 bg-slate-950/40 p-3">
            <Badge tone="info">Live Synthetic Source</Badge>
            <p className="mt-1.5 text-slate-400">
              Real PostgreSQL rows emitted and processed every 30s by LogiFlow
              (not mocked charts).
            </p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/40 p-3">
            <Badge tone="ok">Retained Live Gemini</Badge>
            <p className="mt-1.5 text-slate-400">
              Genuine historical tool-calling investigations persisted with
              immutable host verification (e.g., T01).
            </p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/40 p-3">
            <Badge tone="warn">Offline Portable Snapshot</Badge>
            <p className="mt-1.5 text-slate-400">
              Owner-ingested deterministic precondition assessments with zero
              external model requests.
            </p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/40 p-3">
            <Badge tone="neutral">Mock Test Mode</Badge>
            <p className="mt-1.5 text-slate-400">
              Configured local API safety mode; never produces fabricated live
              AI diagnoses.
            </p>
          </div>
        </div>
      </Card>

      {/* Quick Demo Walkthrough Jump Cards */}
      <Card>
        <h3 className="text-base font-semibold text-slate-50">
          Recommended 5-minute live judge walkthrough
        </h3>
        <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
          <div className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/50 p-4">
            <div>
              <Badge tone="ok">Step 1 · Healthy Baseline</Badge>
              <h4 className="mt-2 text-sm font-semibold text-slate-100">
                Observe live LogiFlow
              </h4>
              <p className="mt-1 text-xs leading-5 text-slate-400">
                Show real 30s ingestion, reconciliation, quality ratios, and
                storage headroom in Live Monitoring.
              </p>
            </div>
            <Button
              size="sm"
              className="mt-3 w-full"
              onClick={() => onNavigate("monitoring")}
            >
              Open Live Monitoring
            </Button>
          </div>

          <div className="flex flex-col justify-between rounded-xl border border-emerald-800/40 bg-slate-950/50 p-4">
            <div>
              <Badge tone="ok">Step 2 · Verified RCA</Badge>
              <h4 className="mt-2 text-sm font-semibold text-slate-100">
                {RETAINED_DEMO_RECORDS.t01.label}
              </h4>
              <p className="mt-1 text-xs leading-5 text-slate-400">
                {RETAINED_DEMO_RECORDS.t01.summary}
              </p>
            </div>
            <Button
              size="sm"
              variant="primary"
              className="mt-3 w-full"
              onClick={() =>
                onOpenInvestigation(RETAINED_DEMO_RECORDS.t01.jobId)
              }
            >
              Inspect T01 (100/100)
            </Button>
          </div>

          <div className="flex flex-col justify-between rounded-xl border border-amber-800/40 bg-slate-950/50 p-4">
            <div>
              <Badge tone="warn">Step 3 · Honest Uncertainty</Badge>
              <h4 className="mt-2 text-sm font-semibold text-slate-100">
                {RETAINED_DEMO_RECORDS.t02Latest.label}
              </h4>
              <p className="mt-1 text-xs leading-5 text-slate-400">
                {RETAINED_DEMO_RECORDS.t02Latest.summary}
              </p>
            </div>
            <Button
              size="sm"
              className="mt-3 w-full"
              onClick={() =>
                onOpenInvestigation(RETAINED_DEMO_RECORDS.t02Latest.jobId)
              }
            >
              Inspect T02 (0/100)
            </Button>
          </div>

          <div className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-950/50 p-4">
            <div>
              <Badge tone="info">Step 4 · Read-Only Proof</Badge>
              <h4 className="mt-2 text-sm font-semibold text-slate-100">
                Inspect DB role &amp; tools
              </h4>
              <p className="mt-1 text-xs leading-5 text-slate-400">
                Show the 15 SELECT-only observe views, 11 read-only tools, and
                explicitly unimplemented integrations.
              </p>
            </div>
            <Button
              size="sm"
              className="mt-3 w-full"
              onClick={() => onNavigate("sources")}
            >
              Open Data Sources
            </Button>
          </div>
        </div>
      </Card>

      {/* Supported Operator CLI Fault Scenarios */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-semibold text-slate-50">
              Supported simulator fault scenarios (operator terminal)
            </h3>
            <p className="mt-0.5 text-xs text-slate-400">
              Commands apply at the next aligned 30-second boundary inside the
              isolated simulator container. Wait 35–45 seconds to observe new
              finalized metrics in Live Monitoring.
            </p>
          </div>
          <Badge tone="neutral">CLI only · zero UI writes</Badge>
        </div>
        <div className="mt-4 grid grid-cols-1 gap-3 lg:grid-cols-2">
          {SIMULATOR_SCENARIOS.map((sc) => (
            <div
              key={sc.id}
              className={`space-y-2 rounded-xl border border-slate-800/80 bg-slate-950/35 p-3.5 ${sc.id === "recover" ? "lg:col-span-2" : ""}`}
            >
              <h4 className="text-xs font-semibold text-slate-100">
                {sc.title}
              </h4>
              <p className="text-[11px] leading-5 text-slate-400">
                {sc.effect}
              </p>
              <CommandBlock label="Operator shell command" command={sc.command} />
            </div>
          ))}
        </div>

        <div className="mt-4 grid grid-cols-1 gap-3 lg:grid-cols-2">
          <CommandBlock
            label="Verify source reconciliation independently (reader role)"
            command="make verify-source"
          />
          <CommandBlock
            label="Verify detector poll status"
            command="make verify-detector"
          />
        </div>
      </Card>
    </div>
  );
}
