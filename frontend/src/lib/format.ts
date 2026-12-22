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

export function formatAgeSeconds(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) {
    return "Unknown";
  }
  const s = Math.max(0, seconds);
  if (s < 60) return `${s.toFixed(1)}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ${Math.floor(s % 60)}s ago`;
  return `${(s / 3600).toFixed(1)}h ago`;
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

export interface EffectiveStatus {
  key: "diagnosed" | "inconclusive" | "provider_unavailable" | "unverified" | "open" | "interrupted";
  label: string;
  tone: "ok" | "warn" | "error" | "info" | "neutral";
}

export function getEffectiveIncidentStatus(item: IncidentItem): EffectiveStatus {
  if (!item.investigation_id) {
    return { key: "open", label: "Open (uninvestigated)", tone: "neutral" };
  }
  if (item.latest_verification_outcome === "diagnosed") {
    const score = item.latest_confidence_score;
    return {
      key: "diagnosed",
      label: score !== null && score !== undefined ? `Diagnosed · ${score}/100` : "Diagnosed",
      tone: "ok",
    };
  }
  if (item.investigation_state === "interrupted") {
    return { key: "interrupted", label: "Interrupted", tone: "neutral" };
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
      tone: "warn",
    };
  }
  return {
    key: "unverified",
    label: item.investigation_state
      ? humanizeCode(item.investigation_state)
      : "Unverified",
    tone: "warn",
  };
}

export function severityTone(
  severity: string | null | undefined,
): "ok" | "warn" | "error" | "info" | "neutral" {
  switch (severity?.toLowerCase()) {
    case "critical":
    case "high":
      return "error";
    case "medium":
      return "warn";
    case "low":
      return "info";
    case "info":
    default:
      return "neutral";
  }
}

export interface ConfidenceFactor {
  key: string;
  label: string;
  value: string;
  max?: string;
  isPenalty?: boolean;
}

export function parseConfidenceBreakdown(
  breakdown: unknown,
): { selection: string | null; candidates: { key: string; score: number; band: string; blocking: string[]; factors: ConfidenceFactor[] }[] } {
  if (!breakdown || typeof breakdown !== "object") {
    return { selection: null, candidates: [] };
  }
  const obj = breakdown as Record<string, unknown>;
  const selection = typeof obj.selection === "string" ? obj.selection : null;
  const rawCandidates = Array.isArray(obj.candidates) ? obj.candidates : [];
  const labelMap: Record<string, { label: string; max?: string; penalty?: boolean }> = {
    mechanism: { label: "Mechanism proof", max: "30" },
    temporal: { label: "Temporal ordering", max: "20" },
    dependency: { label: "Dependency path", max: "15" },
    scope: { label: "Affected scope", max: "20" },
    alternatives: { label: "Rival controls", max: "15" },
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
            value: meta.penalty && val > 0 ? `-${val}` : String(val),
            max: meta.max,
            isPenalty: meta.penalty && val > 0,
          });
        }
      }
      // Also support compact M/T/D/S/A/C/U keys if emitted by verifier.
      if (factors.length === 0 && c.components && typeof c.components === "object") {
        for (const [k, v] of Object.entries(c.components as Record<string, unknown>)) {
          if (typeof v === "number") {
            factors.push({
              key: k,
              label: humanizeCode(k),
              value: String(v),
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

export const METRIC_DESCRIPTIONS: Record<string, string> = {
  ingestion_count:
    "Raw tracking events received from source_api within each 30-second UTC ingestion bucket, including duplicate event IDs.",
  output_count:
    "Normalized events emitted and committed by the pipeline into tracking_mart for that finalized window.",
  reported_window_output:
    "Aggregate output row count recorded in observe.window_stats by the active transform implementation (diverges from normalized sink under v3 duplicate-join defect).",
  rejected_count:
    "Raw events rejected by contract_validate due to schema, type, enum, or version mismatches.",
  duplicate_count:
    "Repeated event_id rows arriving under distinct intake IDs. Mitigated by unique sink deduplication unless transform v3 is active.",
  backlog_count:
    "Pending unvalidated raw rows plus the latest queued source batch snapshot recorded during the window.",
  completeness_ratio:
    "Ratio of emitted output rows to raw/eligible input rows (100% healthy). Drops when transform v2 filters valid rows or contract rejects occur.",
  rejection_rate:
    "Share of raw intake rows rejected by contract validation in the window.",
  duplicate_rate:
    "Share of raw intake rows repeating an already-seen event_id within the window.",
  source_429_rate:
    "Fraction of source API requests throttled with HTTP 429 due to configured capacity limits.",
  invalid_sequence_rate:
    "Fraction of inspected shipments with a canonical status progression regression (e.g., under mapping defect v4).",
  latency_ms:
    "Average in-process synthetic source API generation and intake latency in milliseconds (excludes transaction commit).",
  duration_ms:
    "Monotonic execution duration of the normalize_transform window batch in milliseconds.",
  freshness_sec:
    "Logical bucket end minus the newest processed event timestamp emitted in that window.",
  wall_lag:
    "Real wall-clock seconds elapsed since the simulator finished committing its latest finalized 30-second window.",
};

export const RETAINED_DEMO_RECORDS = {
  t01: {
    jobId: "8e91a12e-0989-4966-a939-47800d20dad2",
    label: "Accepted T01 (SQL Transform v2)",
    summary: "Verified diagnosed root cause at normalize_transform (100/100 retrospective host assessment; original 65/100 abstention preserved).",
  },
  t02Latest: {
    jobId: "27123048-2f20-4f2a-9ae6-f11332640988",
    label: "Latest T02 (Schema Mismatch · 503)",
    summary: "Collected 8 actual tools with v14/hybrid-v4; Gemini returned HTTP 503, persisted truthfully as inconclusive (0/100).",
  },
  t02Prior: {
    jobId: "ab83f490-e085-45b0-9125-3974d9ed0b96",
    label: "Prior T02 Attempt (503)",
    summary: "Earlier live T02 attempt where both synthesis generations returned HTTP 503; preserved as inconclusive (0/100).",
  },
} as const;
