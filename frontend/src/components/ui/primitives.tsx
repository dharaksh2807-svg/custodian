import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: Array<string | undefined | false | null>): string {
  return twMerge(clsx(inputs));
}

export type Tone = "ok" | "warn" | "error" | "accent" | "neutral";

/** Subtle architectural panel — used sparingly, never deeply nested. */
export function Panel({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={cn(
        "rounded-lg border border-[#E3E6EA] bg-white",
        className,
      )}
    >
      {children}
    </section>
  );
}

/** Semantic status text with geometric marker (never color alone). */
export function StatusMark({
  tone = "neutral",
  children,
  className,
  variant = "inline",
}: {
  tone?: Tone;
  children: ReactNode;
  className?: string;
  variant?: "inline" | "tag";
}) {
  const dotColor: Record<Tone, string> = {
    ok: "bg-[#15803D]",
    warn: "bg-[#B45309]",
    error: "bg-[#BE123C]",
    accent: "bg-[#0F6A6E]",
    neutral: "bg-[#64748B]",
  };
  const inkColor: Record<Tone, string> = {
    ok: "text-[#166534]",
    warn: "text-[#92400E]",
    error: "text-[#9F1239]",
    accent: "text-[#0F6A6E]",
    neutral: "text-[#434B56]",
  };
  const tagBg: Record<Tone, string> = {
    ok: "border-[#BBF7D0] bg-[#F0FDF4]",
    warn: "border-[#FDE68A] bg-[#FFFBEB]",
    error: "border-[#FECDD3] bg-[#FFF1F2]",
    accent: "border-[#BDDADD] bg-[#EFF7F7]",
    neutral: "border-[#E3E6EA] bg-[#F7F8F9]",
  };

  if (variant === "tag") {
    return (
      <span
        className={cn(
          "inline-flex items-center gap-1.5 rounded border px-1.5 py-0.5 text-[11px] font-medium leading-4 whitespace-nowrap",
          tagBg[tone],
          inkColor[tone],
          className,
        )}
      >
        <span
          className={cn("h-1.5 w-1.5 shrink-0 rounded-full", dotColor[tone])}
          aria-hidden="true"
        />
        {children}
      </span>
    );
  }

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 text-xs font-medium whitespace-nowrap",
        inkColor[tone],
        className,
      )}
    >
      <span
        className={cn("h-1.5 w-1.5 shrink-0 rounded-full", dotColor[tone])}
        aria-hidden="true"
      />
      {children}
    </span>
  );
}

/** Severity marker using distinct geometric shape + label for WCAG non-color clarity. */
export function SeverityMark({ severity }: { severity: string }) {
  const s = severity.toLowerCase();
  if (s === "critical" || s === "high") {
    return (
      <span className="inline-flex items-center gap-1 text-[11px] font-medium text-[#9F1239] whitespace-nowrap">
        <svg className="h-2.5 w-2.5 shrink-0" viewBox="0 0 10 10" fill="currentColor" aria-hidden="true">
          <polygon points="5,1 9,8.5 1,8.5" />
        </svg>
        <span className="capitalize">{s}</span>
      </span>
    );
  }
  if (s === "medium") {
    return (
      <span className="inline-flex items-center gap-1 text-[11px] font-medium text-[#92400E] whitespace-nowrap">
        <svg className="h-2.5 w-2.5 shrink-0" viewBox="0 0 10 10" fill="currentColor" aria-hidden="true">
          <rect x="2" y="2" width="6" height="6" transform="rotate(45 5 5)" />
        </svg>
        <span>Medium</span>
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 text-[11px] font-medium text-[#434B56] whitespace-nowrap">
      <svg className="h-2.5 w-2.5 shrink-0" viewBox="0 0 10 10" fill="currentColor" aria-hidden="true">
        <circle cx="5" cy="5" r="3" />
      </svg>
      <span className="capitalize">{s}</span>
    </span>
  );
}

export function Tag({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded border border-[#E3E6EA] bg-[#F7F8F9] px-1.5 py-0.5 text-[11px] font-medium leading-4 text-[#434B56] whitespace-nowrap",
        className,
      )}
    >
      {children}
    </span>
  );
}

export function Button({
  children,
  onClick,
  disabled = false,
  variant = "default",
  size = "md",
  className,
  type = "button",
  ariaLabel,
  title,
}: {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  variant?: "default" | "primary" | "ghost" | "link";
  size?: "sm" | "md";
  className?: string;
  type?: "button" | "submit" | "reset";
  ariaLabel?: string;
  title?: string;
}) {
  const variants = {
    default:
      "border border-[#D5DAE0] bg-white text-[#111318] hover:bg-[#F7F8F9] hover:border-[#B8C0CA] shadow-[0_1px_2px_rgba(16,24,40,0.04)]",
    primary:
      "border border-[#0F6A6E] bg-[#0F6A6E] text-white hover:bg-[#0B5356] shadow-[0_1px_2px_rgba(16,24,40,0.08)]",
    ghost:
      "border border-transparent bg-transparent text-[#434B56] hover:bg-[#F1F3F5] hover:text-[#111318]",
    link:
      "border border-transparent bg-transparent p-0 text-[#0F6A6E] hover:text-[#0B5356] hover:underline",
  };
  const sizes = {
    sm: variant === "link" ? "text-xs" : "h-7 px-2.5 text-xs",
    md: variant === "link" ? "text-[13px]" : "h-8 px-3 text-[13px]",
  };
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      aria-label={ariaLabel}
      title={title}
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-md font-medium transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-50",
        variants[variant],
        sizes[size],
        className,
      )}
    >
      {children}
    </button>
  );
}

export function PageTitle({
  title,
  description,
  actions,
}: {
  title: string;
  description?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-3 border-b border-[#E3E6EA] pb-4">
      <div className="min-w-0">
        <h1 className="text-[22px] font-semibold tracking-[-0.02em] text-[#111318] leading-7">
          {title}
        </h1>
        {description && (
          <p className="mt-1 text-[13px] text-[#5D6673] leading-5">
            {description}
          </p>
        )}
      </div>
      {actions && (
        <div className="flex flex-wrap items-center gap-2">{actions}</div>
      )}
    </div>
  );
}

export function InfoTooltip({
  text,
  label = "Metric explanation",
}: {
  text: string;
  label?: string;
}) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const wrapRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    const onDown = (e: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onDown);
    };
  }, [open]);

  return (
    <span
      ref={wrapRef}
      className="relative inline-flex items-center"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        type="button"
        aria-label={label}
        aria-describedby={open ? id : undefined}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onClick={() => setOpen((p) => !p)}
        className="inline-flex h-3.5 w-3.5 items-center justify-center rounded-full border border-[#CBD1D8] text-[9px] font-semibold text-[#5D6673] transition-colors hover:border-[#0F6A6E] hover:text-[#0F6A6E]"
      >
        ?
      </button>
      {open && (
        <span
          id={id}
          role="tooltip"
          className="absolute bottom-full left-1/2 z-50 mb-2 w-60 -translate-x-1/2 rounded-md border border-[#D5DAE0] bg-white px-2.5 py-2 text-left text-[11px] font-normal leading-4 text-[#111318] shadow-[0_6px_18px_rgba(16,24,40,0.12)]"
        >
          {text}
        </span>
      )}
    </span>
  );
}

/** Crisp horizontal progress meter with optional reserve line marker. */
export function CapacityBar({
  label,
  value,
  max,
  display,
  reservePct,
}: {
  label: string;
  value: number;
  max: number;
  display: string;
  reservePct?: number;
}) {
  const pct = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0;
  const fill =
    pct >= 90 ? "bg-[#BE123C]" : pct >= 80 ? "bg-[#B45309]" : "bg-[#0F6A6E]";
  return (
    <div className="space-y-1.5">
      <div className="flex items-baseline justify-between gap-2 text-xs">
        <span className="text-[#434B56]">{label}</span>
        <span className="font-medium text-[#111318] tabular-nums">
          {display}{" "}
          <span className="font-normal text-[#5D6673]">({pct.toFixed(1)}%)</span>
        </span>
      </div>
      <div className="relative h-1.5 overflow-hidden rounded-full bg-[#EAEDF0]">
        <div
          className={cn("h-full rounded-full transition-all duration-300", fill)}
          style={{ width: `${Math.max(pct > 0 ? 1 : 0, pct)}%` }}
        />
        {reservePct !== undefined && (
          <span
            className="absolute inset-y-0 w-[1.5px] bg-[#B45309]"
            style={{ left: `${Math.min(100, Math.max(0, 100 - reservePct))}%` }}
            title="Admission reserve boundary (64 MiB)"
            aria-hidden="true"
          />
        )}
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-[#D5DAE0] bg-[#FAFBFB] px-6 py-10 text-center">
      <p className="text-[13px] font-medium text-[#111318]">{title}</p>
      <p className="mt-1 max-w-md text-xs leading-5 text-[#5D6673]">
        {description}
      </p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function Notice({
  tone = "neutral",
  title,
  children,
  role,
}: {
  tone?: "warn" | "error" | "ok" | "neutral";
  title?: string;
  children: ReactNode;
  role?: "alert" | "status" | "note";
}) {
  const styles = {
    warn: "border-[#FDE68A] bg-[#FFFBEB] text-[#78350F]",
    error: "border-[#FECDD3] bg-[#FFF1F2] text-[#881337]",
    ok: "border-[#BBF7D0] bg-[#F0FDF4] text-[#14532D]",
    neutral: "border-[#E3E6EA] bg-[#F7F8F9] text-[#434B56]",
  };
  return (
    <div
      role={role}
      className={cn(
        "rounded-md border px-3.5 py-2.5 text-xs leading-5",
        styles[tone],
      )}
    >
      {title && <span className="font-semibold">{title} </span>}
      {children}
    </div>
  );
}

export function LoadingRow({ label }: { label: string }) {
  return (
    <div
      role="status"
      className="flex items-center gap-2.5 py-8 text-xs text-[#5D6673]"
    >
      <span
        className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-[#E3E6EA] border-t-[#0F6A6E]"
        aria-hidden="true"
      />
      <span>{label}</span>
    </div>
  );
}

/* Unified 16x16 / 14x14 stroke iconography — consistent 1.6 stroke weight */
export const Icons = {
  brand: (
    <svg className="h-5 w-5 shrink-0" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="2" y="2" width="20" height="20" rx="5" fill="#0F6A6E" />
      <path d="M12 6.5L17 8.5V12.2C17 15.1 14.8 17.5 12 18.5C9.2 17.5 7 15.1 7 12.2V8.5L12 6.5Z" stroke="white" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M9.6 12.4L11.2 14L14.5 10.6" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  overview: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="3" y="3" width="7" height="7" rx="1" />
      <rect x="14" y="3" width="7" height="7" rx="1" />
      <rect x="3" y="14" width="7" height="7" rx="1" />
      <rect x="14" y="14" width="7" height="7" rx="1" />
    </svg>
  ),
  monitoring: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M3 12h4l3-7 4 14 3-7h4" />
    </svg>
  ),
  incidents: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="9" />
      <path d="M12 8v4.5" />
      <circle cx="12" cy="16" r="0.6" fill="currentColor" />
    </svg>
  ),
  sources: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <ellipse cx="12" cy="5.5" rx="8" ry="2.8" />
      <path d="M4 5.5v13c0 1.55 3.58 2.8 8 2.8s8-1.25 8-2.8v-13" />
      <path d="M4 12c0 1.55 3.58 2.8 8 2.8s8-1.25 8-2.8" />
    </svg>
  ),
  demo: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M9 3h6" />
      <path d="M10 3v6.5L5.5 18a2 2 0 0 0 1.8 3h9.4a2 2 0 0 0 1.8-3L14 9.5V3" />
    </svg>
  ),
  refresh: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M21 12a9 9 0 1 1-2.64-6.36L21 8" />
      <path d="M21 3v5h-5" />
    </svg>
  ),
  copy: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="9" y="9" width="12" height="12" rx="1.5" />
      <path d="M5 15H4a1.5 1.5 0 0 1-1.5-1.5V4A1.5 1.5 0 0 1 4 2.5h9.5A1.5 1.5 0 0 1 15 4v1" />
    </svg>
  ),
  check: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="m5 12 5 5L20 7" />
    </svg>
  ),
  download: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 4v11" />
      <path d="m7 11 5 5 5-5" />
      <path d="M5 20h14" />
    </svg>
  ),
  lock: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="5" y="11" width="14" height="9" rx="1.5" />
      <path d="M8 11V7.5a4 4 0 0 1 8 0V11" />
    </svg>
  ),
  chevronRight: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="m9 6 6 6-6 6" />
    </svg>
  ),
};
