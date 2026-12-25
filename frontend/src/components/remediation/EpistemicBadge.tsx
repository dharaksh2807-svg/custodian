import { StatusMark, cn, type Tone } from "../ui/primitives";
import type {
  EffectiveReviewStatus,
  EngineeringReadiness,
  EpistemicAuthority,
} from "../../types/remediation";
import { AUTHORITY_META, READINESS_META, REVIEW_STATUS_META } from "./epistemic";

export function EpistemicBadge({
  authority,
  className,
}: {
  authority:
    | EpistemicAuthority
    | "selected_host_verification"
    | "historical_or_model_proposed";
  className?: string;
}) {
  const meta = AUTHORITY_META[authority];
  const style: Record<Tone, string> = {
    ok: "bg-[#F1FAF5] text-[#15633A] ring-[#C2E5D0]",
    accent: "bg-[#ECF6F6] text-[#0F6A6E] ring-[#B4D6D8]",
    warn: "bg-[#FFF9EE] text-[#8A4B08] ring-[#F2D5A3]",
    error: "bg-[#FFF4F5] text-[#9E1C36] ring-[#F5C6CE]",
    neutral: "bg-[#F2F5F8] text-[#3F4E5E] ring-[#D9E1E8]",
  };
  return (
    <span
      title={meta.description}
      className={cn(
        "inline-flex items-center rounded px-1.5 py-0.5 text-[11.5px] font-medium ring-1 ring-inset whitespace-nowrap",
        style[meta.tone],
        className,
      )}
    >
      {meta.label}
    </span>
  );
}

export function ReadinessBadge({ readiness }: { readiness: EngineeringReadiness }) {
  const meta = READINESS_META[readiness];
  return (
    <StatusMark variant="tag" tone={meta.tone}>
      {meta.label}
    </StatusMark>
  );
}

export function ReviewStatusBadge({ status }: { status: EffectiveReviewStatus }) {
  const meta = REVIEW_STATUS_META[status];
  return (
    <StatusMark variant="tag" tone={meta.tone}>
      {meta.label}
    </StatusMark>
  );
}

export function NotAppliedBadge({ className }: { className?: string }) {
  return (
    <span
      title="Advisory workflow only. Approval never executes remediation or modifies source systems."
      className={cn(
        "inline-flex items-center gap-1 rounded border border-[#CFD7E0] bg-[#F8FAFB] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#3F4E5E] whitespace-nowrap",
        className,
      )}
    >
      not_applied
    </span>
  );
}
