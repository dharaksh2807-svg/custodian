import { useState } from "react";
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
  tooltip,
  labels,
  series,
  unit = "",
  yMin = 0,
  yMaxFixed,
  referenceLine,
  formatValue,
  height = 196,
  compact = false,
}: {
  title: string;
  subtitle?: string;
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
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const count = labels.length;
  const width = compact ? 420 : 560;
  const padLeft = compact ? 34 : 44;
  const padRight = 12;
  const padTop = 12;
  const padBottom = 24;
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
          ? [0, count - 1]
          : [0, Math.floor((count - 1) / 3), Math.floor(((count - 1) * 2) / 3), count - 1];

  const barSeries = series.filter((s) => s.type === "bar");
  const barWidth =
    count > 0 && barSeries.length > 0
      ? Math.max(2, Math.min(10, (plotW / Math.max(count, 1) - 2) / barSeries.length))
      : 4;

  const activeIdx = hoverIdx !== null && hoverIdx < count ? hoverIdx : null;

  return (
    <div className={compact ? "space-y-2" : "rounded-lg border border-[#E3E6EA] bg-white p-4"}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <h3 className={compact ? "text-xs font-semibold text-[#111318]" : "text-[13px] font-semibold text-[#111318]"}>
              {title}
            </h3>
            {tooltip && <InfoTooltip text={tooltip} label={`About ${title}`} />}
          </div>
          {subtitle && (
            <p className="mt-0.5 text-[11px] text-[#5D6673]">{subtitle}</p>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          {series.map((s) => (
            <span
              key={s.key}
              className="inline-flex items-center gap-1.5 text-[11px] text-[#434B56]"
            >
              <span
                className="inline-block h-[2px] w-3 rounded-full"
                style={{
                  backgroundColor: s.color,
                  height: s.type === "bar" ? "6px" : "2px",
                  width: s.type === "bar" ? "6px" : "12px",
                }}
                aria-hidden="true"
              />
              {s.label}
            </span>
          ))}
        </div>
      </div>

      {count === 0 || allValues.length === 0 ? (
        <div
          className="mt-2 flex items-center justify-center rounded-md border border-dashed border-[#D5DAE0] bg-[#FAFBFB] text-xs text-[#5D6673]"
          style={{ height: `${height - 20}px` }}
        >
          No observations in this window range.
        </div>
      ) : (
        <div className="mt-2">
          <svg
            viewBox={`0 0 ${width} ${height}`}
            className="h-auto w-full select-none"
            role="img"
            aria-label={`${title} across ${count} finalized windows`}
            onMouseLeave={() => setHoverIdx(null)}
          >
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
                    stroke={idx === 0 ? "#D5DAE0" : "#ECEFF2"}
                    strokeWidth="1"
                  />
                  <text
                    x={padLeft - 6}
                    y={y + 3}
                    textAnchor="end"
                    fill="#5D6673"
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
                  stroke={referenceLine.color ?? "#B45309"}
                  strokeWidth="1"
                  strokeDasharray="3 3"
                  opacity="0.7"
                />
                <text
                  x={width - padRight - 2}
                  y={yFor(referenceLine.value) - 4}
                  textAnchor="end"
                  fill={referenceLine.color ?? "#92400E"}
                  fontSize="9"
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
                fill="#5D6673"
                fontSize="9.5"
                className="tabular-nums"
              >
                {labels[idx] ?? ""}
              </text>
            ))}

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
            {series
              .filter((s) => s.type !== "bar")
              .map((s) => {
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

                return (
                  <g key={s.key}>
                    {segments.map((d, segIdx) => (
                      <path
                        key={segIdx}
                        d={d}
                        fill="none"
                        stroke={s.color}
                        strokeWidth={compact ? "1.6" : "1.75"}
                        strokeLinejoin="miter"
                        strokeLinecap="butt"
                        strokeDasharray={s.dashed ? "4 3" : undefined}
                      />
                    ))}
                    {activeIdx !== null &&
                      s.values[activeIdx] !== null &&
                      s.values[activeIdx] !== undefined && (
                        <circle
                          cx={xFor(activeIdx)}
                          cy={yFor(s.values[activeIdx] as number)}
                          r="3.2"
                          fill="#FFFFFF"
                          stroke={s.color}
                          strokeWidth="1.8"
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

          {!compact && (
            <div className="mt-1.5 flex min-h-[24px] flex-wrap items-center justify-between gap-2 border-t border-[#ECEFF2] pt-2 text-[11px] tabular-nums">
              {activeIdx !== null ? (
                <>
                  <span className="font-mono text-[#434B56]">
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
                          <span className="text-[#5D6673]">{s.label}</span>
                          <span className="font-medium text-[#111318]">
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
                  <span className="text-[#5D6673]">
                    Hover or focus to inspect window values
                  </span>
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[#434B56]">
                    {series.map((s) => {
                      const last = s.values[s.values.length - 1];
                      return (
                        <span key={s.key}>
                          {s.label}{" "}
                          <strong className="font-medium text-[#111318]">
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
