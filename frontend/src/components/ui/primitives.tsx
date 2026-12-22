import { useId, useState, type ReactNode } from "react";
import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: Array<string | undefined | false | null>): string {
  return twMerge(clsx(inputs));
}

export function Card({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={cn(
        "rounded-xl border border-slate-800/90 bg-[#101622] p-5",
        className,
      )}
    >
      {children}
    </section>
  );
}

export type BadgeTone = "ok" | "warn" | "error" | "info" | "neutral";

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: ReactNode;
  tone?: BadgeTone;
  className?: string;
}) {
  const toneClasses: Record<BadgeTone, string> = {
    ok: "border-emerald-700/50 bg-emerald-950/50 text-emerald-300",
    warn: "border-amber-700/50 bg-amber-950/50 text-amber-200",
    error: "border-rose-700/50 bg-rose-950/50 text-rose-200",
    info: "border-sky-700/50 bg-sky-950/50 text-sky-200",
    neutral: "border-slate-700/80 bg-slate-800/80 text-slate-300",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium leading-4 whitespace-nowrap",
        toneClasses[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

export function StatusDot({
  tone = "neutral",
  pulse = false,
}: {
  tone?: BadgeTone;
  pulse?: boolean;
}) {
  const color: Record<BadgeTone, string> = {
    ok: "bg-emerald-400",
    warn: "bg-amber-400",
    error: "bg-rose-400",
    info: "bg-sky-400",
    neutral: "bg-slate-400",
  };
  return (
    <span className="relative inline-flex h-2 w-2 shrink-0" aria-hidden="true">
      {pulse && (
        <span
          className={cn(
            "absolute inline-flex h-full w-full animate-ping rounded-full opacity-60",
            color[tone],
          )}
        />
      )}
      <span
        className={cn("relative inline-flex h-2 w-2 rounded-full", color[tone])}
      />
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
}: {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  variant?: "default" | "primary" | "ghost";
  size?: "sm" | "md";
  className?: string;
  type?: "button" | "submit" | "reset";
  ariaLabel?: string;
}) {
  const variants = {
    default:
      "border border-slate-700 bg-slate-800/90 text-slate-100 hover:bg-slate-700/90",
    primary:
      "border border-sky-600/70 bg-sky-600/20 text-sky-200 hover:bg-sky-600/30",
    ghost:
      "border border-transparent bg-transparent text-slate-300 hover:bg-slate-800/70 hover:text-slate-100",
  };
  const sizes = {
    sm: "px-2.5 py-1 text-xs",
    md: "px-3 py-1.5 text-sm",
  };
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      aria-label={ariaLabel}
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-lg font-medium transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400 disabled:cursor-not-allowed disabled:opacity-50",
        variants[variant],
        sizes[size],
        className,
      )}
    >
      {children}
    </button>
  );
}

export function SectionHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0">
        <h2 className="text-lg font-semibold tracking-tight text-slate-50">
          {title}
        </h2>
        {subtitle && (
          <p className="mt-0.5 text-sm text-slate-400">{subtitle}</p>
        )}
      </div>
      {action && <div className="flex flex-wrap items-center gap-2">{action}</div>}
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
  return (
    <span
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
        onClick={() => setOpen((prev) => !prev)}
        onKeyDown={(e) => {
          if (e.key === "Escape") setOpen(false);
        }}
        className="inline-flex h-4 w-4 items-center justify-center rounded-full border border-slate-700 text-[10px] font-semibold text-slate-400 transition hover:border-slate-500 hover:text-slate-200 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400"
      >
        ?
      </button>
      {open && (
        <span
          id={id}
          role="tooltip"
          className="absolute bottom-full left-1/2 z-40 mb-2 w-60 -translate-x-1/2 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-left text-[11px] font-normal leading-4 text-slate-200 shadow-xl"
        >
          {text}
        </span>
      )}
    </span>
  );
}

export function StatCard({
  label,
  value,
  sublabel,
  tooltip,
  tone = "neutral",
}: {
  label: string;
  value: ReactNode;
  sublabel?: ReactNode;
  tooltip?: string;
  tone?: BadgeTone;
}) {
  const accent: Record<BadgeTone, string> = {
    ok: "border-l-emerald-500/70",
    warn: "border-l-amber-500/70",
    error: "border-l-rose-500/70",
    info: "border-l-sky-500/70",
    neutral: "border-l-slate-700",
  };
  return (
    <div
      className={cn(
        "rounded-xl border border-slate-800/90 border-l-2 bg-[#101622] px-4 py-3.5",
        accent[tone],
      )}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-slate-400">{label}</span>
        {tooltip && <InfoTooltip text={tooltip} label={`About ${label}`} />}
      </div>
      <div className="mt-1.5 text-xl font-semibold tracking-tight text-slate-50 tabular-nums">
        {value}
      </div>
      {sublabel && (
        <div className="mt-1 text-xs text-slate-400 leading-4">{sublabel}</div>
      )}
    </div>
  );
}

export function MeterBar({
  label,
  value,
  max,
  display,
  reservePct,
  tone = "info",
}: {
  label: string;
  value: number;
  max: number;
  display: string;
  reservePct?: number;
  tone?: BadgeTone;
}) {
  const pct = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0;
  const derivedTone: BadgeTone =
    pct >= 90 ? "error" : pct >= 80 ? "warn" : tone;
  const barColor: Record<BadgeTone, string> = {
    ok: "bg-emerald-500",
    warn: "bg-amber-500",
    error: "bg-rose-500",
    info: "bg-sky-500",
    neutral: "bg-slate-500",
  };
  return (
    <div>
      <div className="flex items-baseline justify-between gap-2 text-xs">
        <span className="text-slate-400">{label}</span>
        <span className="font-medium text-slate-200 tabular-nums">
          {display} <span className="text-slate-500">({pct.toFixed(1)}%)</span>
        </span>
      </div>
      <div className="relative mt-1.5 h-2 overflow-hidden rounded-full bg-slate-800/90">
        <div
          className={cn("h-full rounded-full transition-all", barColor[derivedTone])}
          style={{ width: `${Math.max(pct > 0 ? 1.5 : 0, pct)}%` }}
        />
        {reservePct !== undefined && (
          <div
            className="absolute inset-y-0 w-px bg-amber-400/70"
            style={{ left: `${Math.min(100, Math.max(0, 100 - reservePct))}%` }}
            title="Admission reserve boundary"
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
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 bg-slate-950/40 px-6 py-10 text-center">
      <p className="text-sm font-medium text-slate-200">{title}</p>
      <p className="mt-1 max-w-md text-xs leading-5 text-slate-400">
        {description}
      </p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorBanner({
  message,
  detail,
}: {
  message: string;
  detail?: string | null;
}) {
  return (
    <div
      role="alert"
      className="rounded-lg border border-rose-800/60 bg-rose-950/35 px-4 py-3 text-sm text-rose-200"
    >
      <p className="font-medium">{message}</p>
      {detail && (
        <p className="mt-1 font-mono text-xs text-rose-300/80">{detail}</p>
      )}
    </div>
  );
}

export function LoadingBlock({ label }: { label: string }) {
  return (
    <div
      role="status"
      className="flex items-center gap-3 rounded-xl border border-slate-800 bg-[#101622] px-5 py-6 text-sm text-slate-400"
    >
      <span
        className="h-4 w-4 animate-spin rounded-full border-2 border-slate-700 border-t-sky-400"
        aria-hidden="true"
      />
      <span>{label}</span>
    </div>
  );
}

/* Minimal inline crisp stroke icons (16x16) — zero icon-library dependency */
export const Icons = {
  overview: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="3" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="14" width="7" height="7" rx="1.5" />
      <rect x="3" y="14" width="7" height="7" rx="1.5" />
    </svg>
  ),
  monitoring: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M3 12h4l3-7 4 14 3-7h4" />
    </svg>
  ),
  incidents: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 9v4" />
      <path d="M12 17h.01" />
      <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
    </svg>
  ),
  sources: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <ellipse cx="12" cy="5" rx="9" ry="3" />
      <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5" />
      <path d="M3 12c0 1.66 4 3 9 3s9-1.34 9-3" />
    </svg>
  ),
  demo: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M9 3h6" />
      <path d="M10 3v6.5L5.2 18a2 2 0 0 0 1.7 3h10.2a2 2 0 0 0 1.7-3L14 9.5V3" />
    </svg>
  ),
  shield: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
      <path d="m9 12 2 2 4-4" />
    </svg>
  ),
  refresh: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M21 12a9 9 0 1 1-2.64-6.36L21 8" />
      <path d="M21 3v5h-5" />
    </svg>
  ),
  copy: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="9" y="9" width="13" height="13" rx="2" />
      <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
    </svg>
  ),
  check: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="m5 12 5 5L20 7" />
    </svg>
  ),
  external: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
      <polyline points="15 3 21 3 21 9" />
      <line x1="10" y1="14" x2="21" y2="3" />
    </svg>
  ),
};
