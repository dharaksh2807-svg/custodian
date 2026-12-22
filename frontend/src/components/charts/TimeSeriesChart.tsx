import { useId, useState } from "react";
import { InfoTooltip } from "../ui/primitives";

export interface ChartSeries {
  key: string;
  label: string;
  color: string;
  values: (number | null)[];
  type?: "line" | "bar";
  dashed?: boolean;
}

export interface ReferenceLine {
  value: number;
  label: string;
  color?: string;
}

export function TimeSeriesChart({
  title,
  subtitle,
  headerValue,
  tooltip,
  labels,
  series,
  unit = "",
  yMin = 0,
  yMaxFixed,
  referenceLine,
  formatValue,
  height = 204,
  compact = false,
  fillPrimary = false,
}: {
  title: string;
  subtitle?: string;
  headerValue?: string;
  tooltip?: string;
  labels: string[];
  series: ChartSeries[];
  unit?: string;
  yMin?: number;
  yMaxFixed?: number;
  referenceLine?: ReferenceLine;
  formatValue?: (value: number) => string;
  height?: number;
  compact?: boolean;
  fillPrimary?: boolean;
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const gradId = useId().replace(/:/g, "");
  const count = labels.length;
  const width = compact ? 420 : 560;
  const padLeft = compact ? 36 : 44;
  const padRight = 14;
  const padTop = 14;
  const padBottom = 26;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const allValues = series
    .flatMap((s) => s.values)
    .filter((v): v is number => v !== null && Number.isFinite(v));

  if (referenceLine) allValues.push(referenceLine.value);

  const rawMax =
    yMaxFixed !== undefined
      ? yMaxFixed
      : allValues.length > 0
        ? Math.max(...allValues)
        : 10;
  const yMax =
    yMaxFixed !== undefined
      ? yMaxFixed
      : rawMax <= yMin
        ? yMin + 10
        : rawMax * 1.15;
  const ySpan = Math.max(0.0001, yMax - yMin);

  const fmt = (v: number): string => {
    if (formatValue) return formatValue(v);
    if (Math.abs(v) >= 100) return Math.round(v).toString();
    if (Math.abs(v) >= 10) return Number.isInteger(v) ? String(v) : v.toFixed(1);
    return Number.isInteger(v) ? String(v) : v.toFixed(2);
  };

  const xFor = (i: number): number => {
    if (count <= 1) return padLeft + plotW / 2;
    return padLeft + (i / (count - 1)) * plotW;
  };
  const yFor = (v: number): number => {
    const clamped = Math.max(yMin, Math.min(yMax, v));
    return padTop + plotH - ((clamped - yMin) / ySpan) * plotH;
  };

  const yTicks = compact
    ? [yMin, yMin + ySpan / 2, yMax]
    : [0, 0.25, 0.5, 0.75, 1].map((t) => yMin + t * ySpan);
  const xTickIndices =
    count <= 1
      ? [0]
      : count <= 5
        ? labels.map((_, i) => i)
        : compact
          ? [0, Math.floor((count - 1) / 2), count - 1]
          : [
              0,
              Math.floor((count - 1) / 3),
              Math.floor(((count - 1) * 2) / 3),
              count - 1,
            ];

  const barSeries = series.filter((s) => s.type === "bar");
  const lineSeries = series.filter((s) => s.type !== "bar");
  const primaryLine = fillPrimary ? lineSeries[0] : undefined;

  const barWidth =
    count > 0 && barSeries.length > 0
      ? Math.max(
          2,
          Math.min(10, (plotW / Math.max(count, 1) - 2) / barSeries.length),
        )
      : 4;

  const activeIdx = hoverIdx !== null && hoverIdx < count ? hoverIdx : null;
  const activePct = activeIdx !== null ? (xFor(activeIdx) / width) * 100 : 0;

  return (
    <div className="rounded-lg border border-[#DDE3EA] bg-white p-4 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <h3
              className={
                compact
                  ? "text-[13px] font-semibold tracking-[-0.01em] text-[#17212B]"
                  : "text-[13.5px] font-semibold tracking-[-0.01em] text-[#17212B]"
              }
            >
              {title}
            </h3>
            {tooltip && <InfoTooltip text={tooltip} label={`About ${title}`} />}
          </div>
          {subtitle && (
            <p className="mt-0.5 text-[11px] text-[#576675]">{subtitle}</p>
          )}
        </div>
        <div className="flex flex-col items-end gap-1">
          {headerValue && (
            <span className="text-[13.5px] font-semibold text-[#17212B] tabular-nums whitespace-nowrap">
              {headerValue}
            </span>
          )}
          <div className="flex flex-wrap items-center justify-end gap-x-3 gap-y-1">
            {series.map((s) => (
              <span
                key={s.key}
                className="inline-flex items-center gap-1.5 text-[11px] text-[#455464]"
              >
                <span
                  className="inline-block rounded-full"
                  style={{
                    backgroundColor: s.color,
                    height: s.type === "bar" ? "6px" : "2.5px",
                    width: s.type === "bar" ? "6px" : "10px",
                  }}
                  aria-hidden="true"
                />
                {s.label}
              </span>
            ))}
          </div>
        </div>
      </div>

      {count === 0 || allValues.length === 0 ? (
        <div
          className="mt-3 flex items-center justify-center rounded-md border border-dashed border-[#CFD7E0] bg-[#F8FAFB] text-xs text-[#576675]"
          style={{ height: `${height - 20}px` }}
        >
          No observations in this window range.
        </div>
      ) : (
        <div className="mt-2.5">
          <div className="relative">
            <svg
              viewBox={`0 0 ${width} ${height}`}
              className="h-auto w-full select-none"
              role="img"
              aria-label={`${title} across ${count} finalized windows`}
              onMouseLeave={() => setHoverIdx(null)}
            >
              {primaryLine && (
                <defs>
                  <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={primaryLine.color} stopOpacity="0.11" />
                    <stop offset="100%" stopColor={primaryLine.color} stopOpacity="0.0" />
                  </linearGradient>
                </defs>
              )}

              {/* Horizontal gridlines */}
              {yTicks.map((tick, idx) => {
                const y = yFor(tick);
                return (
                  <g key={idx}>
                    <line
                      x1={padLeft}
                      x2={width - padRight}
                      y1={y}
                      y2={y}
                      stroke={idx === 0 ? "#CFD7E0" : "#E8EDF2"}
                      strokeWidth="1"
                    />
                    <text
                      x={padLeft - 7}
                      y={y + 3.2}
                      textAnchor="end"
                      fill="#576675"
                      fontSize="9.5"
                      className="tabular-nums"
                    >
                      {fmt(tick)}
                    </text>
                  </g>
                );
              })}

              {/* Optional horizontal threshold reference line */}
              {referenceLine && (
                <g>
                  <line
                    x1={padLeft}
                    x2={width - padRight}
                    y1={yFor(referenceLine.value)}
                    y2={yFor(referenceLine.value)}
                    stroke={referenceLine.color ?? "#C46E12"}
                    strokeWidth="1.1"
                    strokeDasharray="4 3"
                    opacity="0.8"
                  />
                  <text
                    x={width - padRight - 2}
                    y={yFor(referenceLine.value) + 11}
                    textAnchor="end"
                    fill="#8A4B08"
                    fontSize="9"
                    fontWeight="500"
                    className="tabular-nums"
                  >
                    {referenceLine.label}
                  </text>
                </g>
              )}

              {/* X axis labels */}
              {xTickIndices.map((idx) => (
                <text
                  key={idx}
                  x={xFor(idx)}
                  y={height - 6}
                  textAnchor={
                    idx === 0 ? "start" : idx === count - 1 ? "end" : "middle"
                  }
                  fill="#576675"
                  fontSize="9.5"
                  className="tabular-nums"
                >
                  {labels[idx] ?? ""}
                </text>
              ))}

              {/* Subtle unsmoothed area under primary line when requested */}
              {primaryLine &&
                (() => {
                  const baseY = padTop + plotH;
                  const areaPaths: string[] = [];
                  let run: { x: number; y: number }[] = [];
                  primaryLine.values.forEach((v, i) => {
                    if (v === null || !Number.isFinite(v)) {
                      if (run.length > 1) {
                        const first = run[0]!;
                        const last = run[run.length - 1]!;
                        areaPaths.push(
                          `M${first.x.toFixed(1)},${baseY.toFixed(1)} ` +
                            run.map((p) => `L${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ") +
                            ` L${last.x.toFixed(1)},${baseY.toFixed(1)} Z`,
                        );
                      }
                      run = [];
                      return;
                    }
                    run.push({ x: xFor(i), y: yFor(v) });
                  });
                  if (run.length > 1) {
                    const first = run[0]!;
                    const last = run[run.length - 1]!;
                    areaPaths.push(
                      `M${first.x.toFixed(1)},${baseY.toFixed(1)} ` +
                        run.map((p) => `L${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ") +
                        ` L${last.x.toFixed(1)},${baseY.toFixed(1)} Z`,
                    );
                  }
                  return areaPaths.map((d, i) => (
                    <path key={`area-${i}`} d={d} fill={`url(#${gradId})`} />
                  ));
                })()}

              {/* Bar series */}
              {barSeries.map((s, si) =>
                s.values.map((v, i) => {
                  if (v === null || !Number.isFinite(v) || v <= yMin) return null;
                  const cx = xFor(i);
                  const offset = (si - (barSeries.length - 1) / 2) * (barWidth + 1);
                  const y = yFor(v);
                  const h = Math.max(1.5, padTop + plotH - y);
                  return (
                    <rect
                      key={`${s.key}-${i}`}
                      x={cx + offset - barWidth / 2}
                      y={y}
                      width={barWidth}
                      height={h}
                      rx="1"
                      fill={s.color}
                      opacity={activeIdx === i ? 1 : 0.85}
                    />
                  );
                }),
              )}

              {/* Unsmoothed linear measured line series (gaps remain broken on null) */}
              {lineSeries.map((s) => {
                const segments: string[] = [];
                let current: string[] = [];
                s.values.forEach((v, i) => {
                  if (v === null || !Number.isFinite(v)) {
                    if (current.length > 0) {
                      segments.push(current.join(" "));
                      current = [];
                    }
                    return;
                  }
                  current.push(
                    `${current.length === 0 ? "M" : "L"}${xFor(i).toFixed(1)},${yFor(v).toFixed(1)}`,
                  );
                });
                if (current.length > 0) segments.push(current.join(" "));

                // Terminal point marker on non-dashed primary lines
                let lastValidIdx = -1;
                for (let i = s.values.length - 1; i >= 0; i--) {
                  const v = s.values[i];
                  if (v !== null && v !== undefined && Number.isFinite(v)) {
                    lastValidIdx = i;
                    break;
                  }
                }

                return (
                  <g key={s.key}>
                    {segments.map((d, segIdx) => (
                      <path
                        key={segIdx}
                        d={d}
                        fill="none"
                        stroke={s.color}
                        strokeWidth={compact ? "1.65" : "1.8"}
                        strokeLinejoin="miter"
                        strokeLinecap="butt"
                        strokeDasharray={s.dashed ? "4 3" : undefined}
                      />
                    ))}
                    {!compact &&
                      !s.dashed &&
                      activeIdx === null &&
                      lastValidIdx >= 0 && (
                        <circle
                          cx={xFor(lastValidIdx)}
                          cy={yFor(s.values[lastValidIdx] as number)}
                          r="2.6"
                          fill={s.color}
                        />
                      )}
                    {activeIdx !== null &&
                      s.values[activeIdx] !== null &&
                      s.values[activeIdx] !== undefined && (
                        <circle
                          cx={xFor(activeIdx)}
                          cy={yFor(s.values[activeIdx] as number)}
                          r="3.4"
                          fill="#FFFFFF"
                          stroke={s.color}
                          strokeWidth="2"
                        />
                      )}
                  </g>
                );
              })}

              {/* Active crosshair */}
              {activeIdx !== null && (
                <line
                  x1={xFor(activeIdx)}
                  x2={xFor(activeIdx)}
                  y1={padTop}
                  y2={padTop + plotH}
                  stroke="#94A3B8"
                  strokeWidth="1"
                  strokeDasharray="2 2"
                />
              )}

              {/* Keyboard & pointer hit columns */}
              {labels.map((lbl, i) => {
                const colW = count > 1 ? plotW / (count - 1) : plotW;
                return (
                  <rect
                    key={`hit-${i}`}
                    x={Math.max(padLeft, xFor(i) - colW / 2)}
                    y={padTop}
                    width={Math.min(colW, width - padRight - padLeft)}
                    height={plotH}
                    fill="transparent"
                    tabIndex={compact ? -1 : 0}
                    className="focus:outline-none"
                    aria-label={`${title} at ${lbl} UTC`}
                    onMouseEnter={() => setHoverIdx(i)}
                    onFocus={() => setHoverIdx(i)}
                    onBlur={() => setHoverIdx(null)}
                  />
                );
              })}
            </svg>

            {/* Dark-slate floating popover tooltip anchored inside the plot bounds */}
            {activeIdx !== null && (
              <div
                aria-hidden="true"
                className="pointer-events-none absolute top-2 z-20 min-w-[144px] rounded-md border border-[#2B3744] bg-[#17212B]/96 px-3 py-2 text-[11px] text-[#F1F5F9] shadow-[0_8px_24px_rgba(17,24,32,0.24)] tabular-nums"
                style={
                  activePct > 62
                    ? { right: `${Math.max(2, 100 - activePct + 2)}%` }
                    : { left: `${Math.max(2, activePct + 2)}%` }
                }
              >
                <p className="mb-1 border-b border-[#2B3744] pb-1 font-mono text-[10px] font-medium text-[#B2C0CE]">
                  {labels[activeIdx]} UTC (logical)
                </p>
                <div className="space-y-0.5">
                  {series.map((s) => {
                    const v = s.values[activeIdx];
                    return (
                      <div
                        key={s.key}
                        className="flex items-center justify-between gap-3"
                      >
                        <span className="inline-flex items-center gap-1.5 text-[#CBD5E1]">
                          <span
                            className="h-1.5 w-1.5 shrink-0 rounded-full"
                            style={{ backgroundColor: s.color }}
                          />
                          {s.label}
                        </span>
                        <span className="font-semibold text-white">
                          {v !== null && v !== undefined
                            ? `${fmt(v)}${unit}`
                            : "—"}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          {!compact && (
            <div className="mt-1.5 flex min-h-[24px] flex-wrap items-center justify-between gap-2 border-t border-[#E6EBF0] pt-2 text-[11px] tabular-nums">
              {activeIdx !== null ? (
                <>
                  <span className="font-mono text-[#455464]">
                    {labels[activeIdx]} UTC (logical)
                  </span>
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5">
                    {series.map((s) => {
                      const v = s.values[activeIdx];
                      return (
                        <span key={s.key} className="inline-flex items-center gap-1">
                          <span
                            className="h-1.5 w-1.5 rounded-full"
                            style={{ backgroundColor: s.color }}
                          />
                          <span className="text-[#576675]">{s.label}</span>
                          <span className="font-medium text-[#17212B]">
                            {v !== null && v !== undefined
                              ? `${fmt(v)}${unit}`
                              : "—"}
                          </span>
                        </span>
                      );
                    })}
                  </div>
                </>
              ) : (
                <>
                  <span className="text-[#576675]">
                    Hover or focus to inspect window values
                  </span>
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[#455464]">
                    {series.map((s) => {
                      const last = s.values[s.values.length - 1];
                      return (
                        <span key={s.key}>
                          {s.label}{" "}
                          <strong className="font-semibold text-[#17212B]">
                            {last !== null && last !== undefined
                              ? `${fmt(last)}${unit}`
                              : "—"}
                          </strong>
                        </span>
                      );
                    })}
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
