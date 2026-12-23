import {
  useCallback,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { createPortal } from "react-dom";
import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: Array<string | undefined | false | null>): string {
  return twMerge(clsx(inputs));
}

export type Tone = "ok" | "warn" | "error" | "accent" | "neutral";

/** Calm elevated white surface sitting softly on the #F6F8F9 canvas. */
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
        "rounded-[10px] border border-[#E0E6EC] bg-white shadow-[0_1px_2px_rgba(16,24,40,0.03)]",
        className,
      )}
    >
      {children}
    </section>
  );
}

/** Semantic status indicator with dot + crisp ink (never relies on color alone). */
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
    ok: "bg-[#168449]",
    warn: "bg-[#C46E12]",
    error: "bg-[#C82845]",
    accent: "bg-[#0F6A6E]",
    neutral: "bg-[#758494]",
  };
  const inkColor: Record<Tone, string> = {
    ok: "text-[#15633A]",
    warn: "text-[#8A4B08]",
    error: "text-[#9E1C36]",
    accent: "text-[#0F6A6E]",
    neutral: "text-[#3F4E5E]",
  };
  const tagBg: Record<Tone, string> = {
    ok: "border-[#C2E5D0] bg-[#F1FAF5]",
    warn: "border-[#F2D5A3] bg-[#FFF9EE]",
    error: "border-[#F5C6CE] bg-[#FFF4F5]",
    accent: "border-[#B4D6D8] bg-[#ECF6F6]",
    neutral: "border-[#D9E1E8] bg-[#F2F5F8]",
  };

  if (variant === "tag") {
    return (
      <span
        className={cn(
          "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[12px] font-medium leading-4 whitespace-nowrap",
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
        "inline-flex items-center gap-1.5 text-[12.5px] font-medium whitespace-nowrap",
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

/** Severity marker using distinct geometric shape + readable label. */
export function SeverityMark({ severity }: { severity: string }) {
  const s = severity.toLowerCase();
  if (s === "critical" || s === "high") {
    return (
      <span className="inline-flex items-center gap-1.5 text-[12px] font-semibold text-[#9E1C36] whitespace-nowrap">
        <svg className="h-2.5 w-2.5 shrink-0" viewBox="0 0 10 10" fill="currentColor" aria-hidden="true">
          <polygon points="5,1 9,8.5 1,8.5" />
        </svg>
        <span className="capitalize">{s}</span>
      </span>
    );
  }
  if (s === "medium") {
    return (
      <span className="inline-flex items-center gap-1.5 text-[12px] font-medium text-[#8A4B08] whitespace-nowrap">
        <svg className="h-2.5 w-2.5 shrink-0" viewBox="0 0 10 10" fill="currentColor" aria-hidden="true">
          <rect x="2" y="2" width="6" height="6" transform="rotate(45 5 5)" />
        </svg>
        <span>Medium</span>
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 text-[12px] font-medium text-[#3F4E5E] whitespace-nowrap">
      <svg className="h-2.5 w-2.5 shrink-0" viewBox="0 0 10 10" fill="currentColor" aria-hidden="true">
        <circle cx="5" cy="5" r="3" />
      </svg>
      <span className="capitalize">{s}</span>
    </span>
  );
}

/** Quiet neutral metadata tag — never fights status pills for attention. */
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
        "inline-flex items-center rounded bg-[#EEF2F4] px-2 py-0.5 text-[12px] font-medium leading-4 text-[#3F4E5E] whitespace-nowrap",
        className,
      )}
    >
      {children}
    </span>
  );
}

/**
 * 10-segment heuristic evidence score meter.
 * Explicitly represents an uncalibrated host verification score, never a probability.
 */
export function ConfidenceMeter({
  score,
  label = "Host verification heuristic score",
}: {
  score: number;
  label?: string;
}) {
  const clamped = Math.max(0, Math.min(100, score));
  const filledSegments = clamped === 0 ? 0 : Math.ceil(clamped / 10);
  const fillColor =
    clamped >= 80
      ? "bg-[#168449]"
      : clamped >= 40
        ? "bg-[#C46E12]"
        : "bg-[#8A99A8]";

  return (
    <div
      role="meter"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={clamped}
      className="grid max-w-[168px] grid-cols-10 gap-1"
    >
      {Array.from({ length: 10 }, (_, idx) => (
        <span
          key={idx}
          className={cn(
            "h-2 rounded-[2px]",
            idx < filledSegments ? fillColor : "bg-[#E6EBF0]",
          )}
          aria-hidden="true"
        />
      ))}
    </div>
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
      "border border-[#CFD7E0] bg-white text-[#141E26] hover:bg-[#F6F8F9] hover:border-[#AEBAC6]",
    primary:
      "border border-[#0F6A6E] bg-[#0F6A6E] text-white hover:bg-[#0B5356]",
    ghost:
      "border border-transparent bg-transparent text-[#3F4E5E] hover:bg-[#ECF0F3] hover:text-[#141E26]",
    link:
      "border border-transparent bg-transparent p-0 text-[#0F6A6E] hover:text-[#0B5356] hover:underline",
  };
  const sizes = {
    sm: variant === "link" ? "text-[13px]" : "h-8 px-3 text-[13px]",
    md: variant === "link" ? "text-[14px]" : "h-9 px-3.5 text-[14px]",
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
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        <h1 className="text-[26px] font-semibold tracking-[-0.02em] text-[#141E26] leading-8">
          {title}
        </h1>
        {description && (
          <p className="mt-1.5 text-[14px] text-[#5A6A79] leading-5">
            {description}
          </p>
        )}
      </div>
      {actions && (
        <div className="flex flex-wrap items-center gap-2.5">{actions}</div>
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
  const [pos, setPos] = useState<{ top: number; left: number } | null>(null);
  const id = useId();
  const wrapRef = useRef<HTMLSpanElement>(null);
  const btnRef = useRef<HTMLButtonElement>(null);
  const tooltipRef = useRef<HTMLSpanElement>(null);

  const updatePosition = useCallback(() => {
    const trigger = btnRef.current;
    if (!trigger) return;
    const viewportPadding = 8;
    const gap = 8;
    const rect = trigger.getBoundingClientRect();
    const tooltipWidth = Math.min(
      tooltipRef.current?.offsetWidth || 256,
      Math.max(0, window.innerWidth - viewportPadding * 2),
    );
    const tooltipHeight = tooltipRef.current?.offsetHeight || 64;
    const centerX = rect.left + rect.width / 2;
    const maxLeft = Math.max(
      viewportPadding,
      window.innerWidth - tooltipWidth - viewportPadding,
    );
    const left = Math.min(
      Math.max(viewportPadding, centerX - tooltipWidth / 2),
      maxLeft,
    );
    const placeBelow = rect.top - gap - tooltipHeight < viewportPadding;
    const top = placeBelow
      ? Math.min(
          rect.bottom + gap,
          Math.max(
            viewportPadding,
            window.innerHeight - tooltipHeight - viewportPadding,
          ),
        )
      : rect.top - gap - tooltipHeight;
    setPos({ top, left });
  }, []);

  useLayoutEffect(() => {
    if (!open) return;
    updatePosition();
    window.addEventListener("scroll", updatePosition, true);
    window.addEventListener("resize", updatePosition);
    return () => {
      window.removeEventListener("scroll", updatePosition, true);
      window.removeEventListener("resize", updatePosition);
    };
  }, [open, updatePosition, text]);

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
        ref={btnRef}
        type="button"
        aria-label={label}
        aria-describedby={open ? id : undefined}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onClick={() => setOpen((p) => !p)}
        className="inline-flex h-4 w-4 items-center justify-center rounded-full border border-[#CFD7E0] text-[10px] font-semibold text-[#5A6A79] transition-colors hover:border-[#0F6A6E] hover:text-[#0F6A6E]"
      >
        ?
      </button>
      {open &&
        typeof document !== "undefined" &&
        createPortal(
          <span
            ref={tooltipRef}
            id={id}
            role="tooltip"
            style={{
              top: pos ? `${pos.top}px` : "-9999px",
              left: pos ? `${pos.left}px` : "-9999px",
              visibility: pos ? "visible" : "hidden",
            }}
            className="pointer-events-none fixed z-50 w-64 max-w-[calc(100vw-16px)] rounded-md bg-[#141E26] px-3 py-2 text-left text-[12px] font-normal leading-4 text-[#F4F7F7] shadow-[0_8px_24px_rgba(17,24,32,0.22)]"
          >
            {text}
          </span>,
          document.body,
        )}
    </span>
  );
}

/** Clean horizontal capacity meter with optional reserve tick. */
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
    pct >= 90 ? "bg-[#C82845]" : pct >= 80 ? "bg-[#C46E12]" : "bg-[#0F6A6E]";
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-0.5 text-[13px]">
        <span className="text-[#3F4E5E]">{label}</span>
        <span className="shrink-0 font-semibold text-[#141E26] tabular-nums whitespace-nowrap">
          {display}{" "}
          <span className="font-normal text-[#5A6A79]">({pct.toFixed(1)}%)</span>
        </span>
      </div>
      <div className="relative h-1.5 overflow-hidden rounded-full bg-[#E6EBF0]">
        <div
          className={cn("h-full rounded-full transition-all duration-300", fill)}
          style={{ width: `${Math.max(pct > 0 ? 1 : 0, pct)}%` }}
        />
        {reservePct !== undefined && (
          <span
            className="absolute inset-y-0 w-[1.5px] bg-[#C46E12]"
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
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-[#CFD7E0] bg-[#F8FAFB] px-6 py-12 text-center">
      <p className="text-[14px] font-semibold text-[#141E26]">{title}</p>
      <p className="mt-1.5 max-w-md text-[13px] leading-5 text-[#5A6A79]">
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
    warn: "border-l-[#C46E12] bg-[#FFF9EE] text-[#7A4107]",
    error: "border-l-[#C82845] bg-[#FFF4F5] text-[#8A182E]",
    ok: "border-l-[#168449] bg-[#F1FAF5] text-[#14532D]",
    neutral: "border-l-[#758494] bg-[#F2F5F8] text-[#3F4E5E]",
  };
  return (
    <div
      role={role}
      className={cn(
        "rounded-md border-l-[3px] px-4 py-2.5 text-[13px] leading-5",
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
      className="flex items-center gap-2.5 py-8 text-[13px] text-[#5A6A79]"
    >
      <span
        className="h-4 w-4 animate-spin rounded-full border-2 border-[#DDE3EA] border-t-[#0F6A6E]"
        aria-hidden="true"
      />
      <span>{label}</span>
    </div>
  );
}

/* Unified crisp stroke iconography */
export const Icons = {
  brand: (
    <svg className="h-6 w-6 shrink-0" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="2" y="2" width="20" height="20" rx="5" fill="#0F6A6E" />
      <path d="M12 6L17.2 8.2V12.2C17.2 15.2 14.9 17.6 12 18.6C9.1 17.6 6.8 15.2 6.8 12.2V8.2L12 6Z" stroke="#FFFFFF" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M9.6 12.3L11.2 13.9L14.5 10.5" stroke="#FFFFFF" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  overview: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="3" y="3" width="7" height="7" rx="1.2" />
      <rect x="14" y="3" width="7" height="7" rx="1.2" />
      <rect x="3" y="14" width="7" height="7" rx="1.2" />
      <rect x="14" y="14" width="7" height="7" rx="1.2" />
    </svg>
  ),
  monitoring: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M3 12h4l3-7 4 14 3-7h4" />
    </svg>
  ),
  incidents: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z" />
      <path d="M12 9v4" />
      <circle cx="12" cy="17" r="0.6" fill="currentColor" />
    </svg>
  ),
  sources: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <ellipse cx="12" cy="5.5" rx="8" ry="2.8" />
      <path d="M4 5.5v13c0 1.55 3.58 2.8 8 2.8s8-1.25 8-2.8v-13" />
      <path d="M4 12c0 1.55 3.58 2.8 8 2.8s8-1.25 8-2.8" />
    </svg>
  ),
  demo: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M9 3h6" />
      <path d="M10 3v6.5L5.5 18a2 2 0 0 0 1.8 3h9.4a2 2 0 0 0 1.8-3L14 9.5V3" />
    </svg>
  ),
  search: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="11" cy="11" r="7" />
      <path d="m20 20-3.5-3.5" />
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
  filter: (
    <svg className="h-3.5 w-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M4 6h16M7 12h10M10 18h4" />
    </svg>
  ),
  code: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="m8 7-5 5 5 5" />
      <path d="m16 7 5 5-5 5" />
    </svg>
  ),
  shieldCheck: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 3l8 3.5V12c0 4.8-3.4 8.2-8 9.5C7.4 20.2 4 16.8 4 12V6.5L12 3Z" />
      <path d="m9 12 2 2 4-4" />
    </svg>
  ),
  shuffle: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M16 3h5v5" />
      <path d="M4 20 21 3" />
      <path d="M21 16v5h-5" />
      <path d="m15 15 6 6" />
      <path d="m4 4 5 5" />
    </svg>
  ),
  table: (
    <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <rect x="3" y="4" width="18" height="16" rx="2" />
      <path d="M3 10h18" />
      <path d="M9 10v10" />
    </svg>
  ),
};
