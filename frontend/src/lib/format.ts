import type { IncidentItem } from "../types/api";

export function parseUtc(value: string | null | undefined): Date | null {
  if (!value) return null;
  const normalized = value.includes("T") ? value : value.replace(" ", "T");
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? null : d;
}

export function formatTimeShort(value: string | null | undefined): string {
  const d = parseUtc(value);
  if (!d) return "—";
  return d.toISOString().slice(11, 19);
}

export function formatBucketHm(value: string | null | undefined): string {
  const d = parseUtc(value);
  if (!d) return "—";
  return d.toISOString().slice(11, 16);
}

export function formatDateTimeUtc(value: string | null | undefined): string {
  const d = parseUtc(value);
  if (!d) return "—";
  return `${d.toISOString().slice(0, 10)} ${d.toISOString().slice(11, 19)} UTC`;
}

export function formatDateShort(value: string | null | undefined): string {
  const d = parseUtc(value);
  if (!d) return "—";
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const m = months[d.getUTCMonth()] ?? "";
  return `${d.getUTCDate()} ${m} ${d.toISOString().slice(11, 16)}`;
}

export function formatAgeSeconds(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) {
    return "Unknown";
  }
  const s = Math.max(0, seconds);
  if (s < 60) return `${s.toFixed(1)}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ${Math.floor(s % 60)}s ago`;
  return `${(s / 3600).toFixed(1)}h ago`;
}

export function formatDeltaMs(fromIso: string, toIso: string): string {
  const a = parseUtc(fromIso);
  const b = parseUtc(toIso);
  if (!a || !b) return "—";
  const ms = Math.max(0, b.getTime() - a.getTime());
  if (ms < 1000) return `+${ms}ms`;
  return `+${(ms / 1000).toFixed(2)}s`;
}

export function formatBytes(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined || !Number.isFinite(bytes)) {
    return "—";
  }
  if (bytes >= 1_000_000_000) return `${(bytes / 1_000_000_000).toFixed(2)} GB`;
  if (bytes >= 1_000_000) return `${(bytes / 1_000_000).toFixed(1)} MB`;
  if (bytes >= 1_000) return `${(bytes / 1_000).toFixed(1)} KB`;
  return `${bytes} B`;
}

export function formatNumber(value: number | string | null | undefined): string {
  if (value === null || value === undefined || value === "") return "—";
  const n = typeof value === "string" ? Number(value) : value;
  if (!Number.isFinite(n)) return String(value);
  if (Number.isInteger(n)) return n.toLocaleString("en-US");
  return n.toFixed(Math.abs(n) < 10 ? 3 : 1);
}

export function formatPct(ratio: number | null | undefined, digits = 1): string {
  if (ratio === null || ratio === undefined || !Number.isFinite(ratio)) {
    return "—";
  }
  return `${(ratio * 100).toFixed(digits)}%`;
}

export function shortId(id: string | null | undefined, len = 8): string {
  if (!id) return "—";
  return id.slice(0, len);
}

export function humanizeCode(code: string | null | undefined): string {
  if (!code) return "—";
  return code
    .replace(/_/g, " ")
    .replace(/-/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

/** Human-readable incident titles while exact metric/component IDs remain visible underneath. */
export function humanIncidentTitle(item: Pick<IncidentItem, "title" | "component_id" | "metric_name">): string {
  const map: Record<string, string> = {
    rejection_rate: "Contract rejection spike",
    completeness_ratio: "Pipeline completeness drop",
    output_count: "Downstream output drop",
    distinct_shipments: "Distinct shipment count drop",
    freshness_lag_s: "Data freshness delay",
    duplicate_rate: "Duplicate event spike",
    source_429_rate: "Source API throttling (429)",
    invalid_sequence_rate: "Status sequence violations",
    pipeline_error_rate: "Pipeline execution errors",
    backlog_count: "Ingestion backlog buildup",
  };
  return map[item.metric_name] ?? item.title;
}

export interface EffectiveStatus {
  key: "diagnosed" | "inconclusive" | "provider_unavailable" | "unverified" | "open" | "interrupted";
  label: string;
  shortLabel: string;
  tone: "ok" | "warn" | "error" | "accent" | "neutral";
}

export function getEffectiveIncidentStatus(item: IncidentItem): EffectiveStatus {
  if (!item.investigation_id) {
    return { key: "open", label: "Uninvestigated", shortLabel: "Open", tone: "neutral" };
  }
  if (item.latest_verification_outcome === "diagnosed") {
    const score = item.latest_confidence_score;
    return {
      key: "diagnosed",
      label: score !== null && score !== undefined ? `Verified · ${score}/100` : "Verified",
      shortLabel: "Verified",
      tone: "ok",
    };
  }
  if (item.investigation_state === "interrupted") {
    return { key: "interrupted", label: "Interrupted", shortLabel: "Interrupted", tone: "neutral" };
  }
  if (
    item.latest_verification_outcome === "inconclusive" ||
    item.investigation_state === "inconclusive"
  ) {
    const score = item.latest_confidence_score;
    return {
      key: "inconclusive",
      label:
        score !== null && score !== undefined ? `Inconclusive · ${score}/100` : "Inconclusive",
      shortLabel: "Inconclusive",
      tone: "warn",
    };
  }
  return {
    key: "unverified",
    label: item.investigation_state
      ? humanizeCode(item.investigation_state)
      : "Unverified",
    shortLabel: "Unverified",
    tone: "warn",
  };
}

export function severityTone(
  severity: string | null | undefined,
): "ok" | "warn" | "error" | "accent" | "neutral" {
  switch (severity?.toLowerCase()) {
    case "critical":
    case "high":
      return "error";
    case "medium":
      return "warn";
    case "low":
      return "accent";
    case "info":
    default:
      return "neutral";
  }
}

export function severityRank(severity: string | null | undefined): number {
  switch (severity?.toLowerCase()) {
    case "critical":
      return 5;
    case "high":
      return 4;
    case "medium":
      return 3;
    case "low":
      return 2;
    case "info":
      return 1;
    default:
      return 0;
  }
}

export interface ConfidenceFactor {
  key: string;
  label: string;
  value: number;
  displayValue: string;
  max?: number;
  isPenalty?: boolean;
}

export function parseConfidenceBreakdown(
  breakdown: unknown,
): {
  selection: string | null;
  candidates: {
    key: string;
    score: number;
    band: string;
    blocking: string[];
    factors: ConfidenceFactor[];
  }[];
} {
  if (!breakdown || typeof breakdown !== "object") {
    return { selection: null, candidates: [] };
  }
  const obj = breakdown as Record<string, unknown>;
  const selection = typeof obj.selection === "string" ? obj.selection : null;
  const rawCandidates = Array.isArray(obj.candidates) ? obj.candidates : [];
  const labelMap: Record<string, { label: string; max?: number; penalty?: boolean }> = {
    mechanism: { label: "Mechanism proof", max: 30 },
    temporal: { label: "Temporal ordering", max: 20 },
    dependency: { label: "Dependency path", max: 15 },
    scope: { label: "Affected scope", max: 20 },
    alternatives: { label: "Rival controls", max: 15 },
    contradiction_penalty: { label: "Contradiction penalty", penalty: true },
    uncertainty_penalty: { label: "Uncertainty penalty", penalty: true },
  };
  const candidates = rawCandidates
    .filter((c): c is Record<string, unknown> => Boolean(c && typeof c === "object"))
    .map((c) => {
      const score = typeof c.score === "number" ? c.score : 0;
      const band = typeof c.band === "string" ? c.band : "low";
      const key = typeof c.key === "string" ? c.key : "candidate";
      const blocking = Array.isArray(c.blocking_gates)
        ? c.blocking_gates.filter((g): g is string => typeof g === "string")
        : [];
      const factors: ConfidenceFactor[] = [];
      const contrib =
        c.contributions && typeof c.contributions === "object"
          ? (c.contributions as Record<string, unknown>)
          : c;
      for (const [k, meta] of Object.entries(labelMap)) {
        const val = contrib[k];
        if (typeof val === "number") {
          factors.push({
            key: k,
            label: meta.label,
            value: val,
            displayValue: meta.penalty && val > 0 ? `−${val}` : String(val),
            max: meta.max,
            isPenalty: meta.penalty && val > 0,
          });
        }
      }
      if (factors.length === 0 && c.components && typeof c.components === "object") {
        for (const [k, v] of Object.entries(c.components as Record<string, unknown>)) {
          if (typeof v === "number") {
            factors.push({
              key: k,
              label: humanizeCode(k),
              value: v,
              displayValue: String(v),
            });
          }
        }
      }
      return { key, score, band, blocking, factors };
    });
  return { selection, candidates };
}

export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

export const METRIC_DESCRIPTIONS = {
  ingestion_count:
    "Raw tracking events received from source_api within each 30-second UTC ingestion bucket, including duplicate event IDs.",
  output_count:
    "Normalized events committed by the pipeline into tracking_mart for the finalized window.",
  reported_window_output:
    "Aggregate output row count written to observe.window_stats by the active transform (diverges from normalized sink under v3 duplicate-join defect).",
  rejected_count:
    "Raw events rejected by contract_validate due to schema, type, enum, or version mismatch.",
  duplicate_count:
    "Repeated event_id rows arriving under distinct intake IDs. Deduplicated at the unique sink unless transform v3 is active.",
  backlog_count:
    "Unvalidated raw rows plus the latest queued source batch snapshot recorded during the window.",
  completeness_ratio:
    "Ratio of emitted output rows to eligible input rows (100% healthy). Drops when valid rows are filtered or rejected.",
  rejection_rate:
    "Fraction of raw intake rows rejected by contract validation in the window.",
  duplicate_rate:
    "Fraction of raw intake rows repeating an already-seen event_id within the window.",
  source_429_rate:
    "Fraction of source API requests throttled with HTTP 429 due to capacity limits.",
  invalid_sequence_rate:
    "Fraction of inspected shipments with a canonical status progression regression.",
  latency_ms:
    "Mean in-process synthetic source API generation and intake latency in milliseconds (excludes commit).",
  duration_ms:
    "Monotonic wall duration of the normalize_transform window batch in milliseconds.",
  freshness_sec:
    "Logical bucket end minus the newest processed event timestamp emitted in that window.",
  wall_lag:
    "Wall-clock seconds elapsed since the simulator finished committing its latest finalized 30-second window.",
};

/**
 * Known retained historical investigation IDs used only as tie-breakers when
 * selecting the accepted T01 reference or locating historical records.
 * All displayed status, score, provider, and error details MUST come from live API data.
 */
export const RETAINED_DEMO_RECORDS = {
  t01: {
    jobId: "8e91a12e-0989-4966-a939-47800d20dad2",
    label: "T01 · Transform filter (v2)",
  },
  t02Historical: {
    jobId: "27123048-2f20-4f2a-9ae6-f11332640988",
  },
} as const;

/** Select live T01 and latest T02 investigations from actual backend incident items. */
export function selectKeyIncidents(items: IncidentItem[] | null | undefined): {
  acceptedT01: IncidentItem | null;
  latestT02: IncidentItem | null;
} {
  if (!items || items.length === 0) {
    return { acceptedT01: null, latestT02: null };
  }
  const acceptedT01 =
    items.find((i) => i.investigation_id === RETAINED_DEMO_RECORDS.t01.jobId) ??
    items.find(
      (i) =>
        i.investigation_id &&
        i.metric_name === "completeness_ratio" &&
        i.latest_verification_outcome === "diagnosed",
    ) ??
    items.find((i) => i.investigation_id && i.metric_name === "completeness_ratio") ??
    null;

  const t02Candidates = items
    .filter(
      (i) =>
        Boolean(i.investigation_id) &&
        i.component_id === "contract_validate" &&
        i.metric_name === "rejection_rate",
    )
    .sort((a, b) => {
      const ta = parseUtc(a.opened_at)?.getTime() ?? 0;
      const tb = parseUtc(b.opened_at)?.getTime() ?? 0;
      return tb - ta;
    });

  return {
    acceptedT01,
    latestT02: t02Candidates[0] ?? null,
  };
}

/** Build a truthful shortcut label derived strictly from live backend incident metadata. */
export function formatIncidentShortcutLabel(
  prefix: string,
  item: IncidentItem | null,
): string {
  if (!item) return prefix;
  const eff = getEffectiveIncidentStatus(item);
  const provider =
    item.actual_provider ?? item.requested_provider ?? null;
  return [prefix, eff.label, provider].filter(Boolean).join(" · ");
}
