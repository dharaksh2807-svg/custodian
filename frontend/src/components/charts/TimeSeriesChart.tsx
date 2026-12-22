import { useState } from "react";
import { InfoTooltip } from "../ui/primitives";

export interface ChartSeries {
  key: string;
  label: string;
  color: string;
  values: (number | null)[];
  type?: "line" | "bar";
  dashed?: boolean;
  area?: boolean;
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
  formatValue,
  height = 200,
}: {
  title: string;
  subtitle?: string;
  tooltip?: string;
  labels: string[];
  series: ChartSeries[];
  unit?: string;
  yMin?: number;
  yMaxFixed?: number;
  formatValue?: (value: number) => string;
  height?: number;
}) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const count = labels.length;
  const width = 560;
  const padLeft = 46;
  const padRight = 14;
  const padTop = 14;
  const padBottom = 26;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;

  const allValues = series
    .flatMap((s) => s.values)
    .filter((v): v is number => v !== null && Number.isFinite(v));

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
    if (Math.abs(v) >= 10) return v.toFixed(1);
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

  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => yMin + t * ySpan);
  const xTickIndices =
    count <= 1
      ? [0]
      : count <= 5
        ? labels.map((_, i) => i)
        : [0, Math.floor((count - 1) / 3), Math.floor(((count - 1) * 2) / 3), count - 1];

  const barSeries = series.filter((s) => s.type === "bar");
  const barWidth =
    count > 0 && barSeries.length > 0
      ? Math.max(2, Math.min(12, (plotW / Math.max(count, 1) - 2) / barSeries.length))
      : 4;

  const activeIdx = hoverIdx !== null && hoverIdx < count ? hoverIdx : null;

  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#101622] p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <h3 className="text-sm font-semibold text-slate-100">{title}</h3>
            {tooltip && <InfoTooltip text={tooltip} label={`About ${title}`} />}
          </div>
          {subtitle && (
            <p className="mt-0.5 text-xs text-slate-400">{subtitle}</p>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          {series.map((s) => (
            <span
              key={s.key}
              className="inline-flex items-center gap-1.5 text-[11px] text-slate-300"
            >
              <span
                className="inline-block h-2 w-2 rounded-sm"
                style={{ backgroundColor: s.color }}
                aria-hidden="true"
              />
              {s.label}
            </span>
          ))}
        </div>
      </div>

      {count === 0 || allValues.length === 0 ? (
        <div className="mt-4 flex h-[176px] items-center justify-center rounded-lg border border-dashed border-slate-800 bg-slate-950/40 text-xs text-slate-400">
          No observations recorded for this window range.
        </div>
      ) : (
        <div className="relative mt-3">
          <svg
            viewBox={`0 0 ${width} ${height}`}
            className="h-auto w-full overflow-visible select-none"
            role="img"
            aria-label={`${title} chart across ${count} finalized windows`}
            onMouseLeave={() => setHoverIdx(null)}
          >
            {/* Horizontal gridlines & Y labels */}
            {yTicks.map((tick, idx) => {
              const y = yFor(tick);
              return (
                <g key={idx}>
                  <line
                    x1={padLeft}
                    x2={width - padRight}
                    y1={y}
                    y2={y}
                    stroke={idx === 0 ? "#334155" : "#1e293b"}
                    strokeWidth="1"
                  />
                  <text
                    x={padLeft - 6}
                    y={y + 3.5}
                    textAnchor="end"
                    fill="#64748b"
                    fontSize="10"
                    className="tabular-nums"
                  >
                    {fmt(tick)}
                  </text>
                </g>
              );
            })}

            {/* X axis labels */}
            {xTickIndices.map((idx) => (
              <text
                key={idx}
                x={xFor(idx)}
                y={height - 6}
                textAnchor={
                  idx === 0 ? "start" : idx === count - 1 ? "end" : "middle"
                }
                fill="#64748b"
                fontSize="10"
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
                    opacity={activeIdx === i ? 1 : 0.82}
                  />
                );
              }),
            )}

            {/* Line / Area series */}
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
                  current.push(`${current.length === 0 ? "M" : "L"}${xFor(i).toFixed(1)},${yFor(v).toFixed(1)}`);
                });
                if (current.length > 0) segments.push(current.join(" "));

                const firstValid = s.values.findIndex(
                  (v) => v !== null && Number.isFinite(v),
                );
                const lastValid = s.values.reduce<number>(
                  (acc, v, i) => (v !== null && Number.isFinite(v) ? i : acc),
                  -1,
                );
                const areaPath =
                  s.area &&
                  segments.length === 1 &&
                  firstValid >= 0 &&
                  lastValid > firstValid
                    ? `${segments[0]} L${xFor(lastValid).toFixed(1)},${(padTop + plotH).toFixed(1)} L${xFor(firstValid).toFixed(1)},${(padTop + plotH).toFixed(1)} Z`
                    : null;

                return (
                  <g key={s.key}>
                    {areaPath && (
                      <path d={areaPath} fill={s.color} opacity="0.12" />
                    )}
                    {segments.map((d, segIdx) => (
                      <path
                        key={segIdx}
                        d={d}
                        fill="none"
                        stroke={s.color}
                        strokeWidth="1.9"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeDasharray={s.dashed ? "4 3" : undefined}
                      />
                    ))}
                    {activeIdx !== null &&
                      s.values[activeIdx] !== null &&
                      s.values[activeIdx] !== undefined && (
                        <circle
                          cx={xFor(activeIdx)}
                          cy={yFor(s.values[activeIdx] as number)}
                          r="3.5"
                          fill="#090d14"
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
                stroke="#475569"
                strokeWidth="1"
                strokeDasharray="3 3"
              />
            )}

            {/* Interactive hit columns */}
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
                  tabIndex={0}
                  className="focus:outline-none"
                  aria-label={`${title} at ${lbl}`}
                  onMouseEnter={() => setHoverIdx(i)}
                  onFocus={() => setHoverIdx(i)}
                  onBlur={() => setHoverIdx(null)}
                />
              );
            })}
          </svg>

          {/* Compact hover/focus readout strip (avoids clipping near edges) */}
          <div className="mt-2 flex min-h-[26px] flex-wrap items-center justify-between gap-2 rounded-lg bg-slate-950/60 px-2.5 py-1 text-[11px] tabular-nums">
            {activeIdx !== null ? (
              <>
                <span className="font-mono text-slate-400">
                  Bucket {labels[activeIdx]} UTC
                </span>
                <div className="flex flex-wrap items-center gap-3">
                  {series.map((s) => {
                    const v = s.values[activeIdx];
                    return (
                      <span key={s.key} className="inline-flex items-center gap-1">
                        <span
                          className="h-1.5 w-1.5 rounded-full"
                          style={{ backgroundColor: s.color }}
                        />
                        <span className="text-slate-400">{s.label}:</span>
                        <span className="font-medium text-slate-100">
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
                <span className="text-slate-500">
                  Hover or focus chart to inspect window values
                </span>
                <span className="font-mono text-slate-400">
                  Latest:{" "}
                  {series
                    .map((s) => {
                      const last = s.values[s.values.length - 1];
                      return `${s.label} ${last !== null && last !== undefined ? `${fmt(last)}${unit}` : "—"}`;
                    })
                    .join(" · ")}
                </span>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
