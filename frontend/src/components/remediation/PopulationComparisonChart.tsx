import type {
  AssessedMetricDeviation,
  AssessedPopulation,
  ConditionalPrediction,
  RemediationEvidenceItem,
} from "../../types/remediation";
import { formatDateTimeUtc, shortId } from "../../lib/format";
import { StatusMark, cn } from "../ui/primitives";
import { EvidenceRefList } from "./EvidenceRefChip";
import { EpistemicBadge } from "./EpistemicBadge";
import { formatExactRatio, formatPercentagePoints } from "./epistemic";

export function PopulationComparisonChart({
  populations,
  deviations,
  predictions,
  evidenceMap,
  onInspectEvidence,
}: {
  populations: AssessedPopulation[];
  deviations: AssessedMetricDeviation[];
  predictions: ConditionalPrediction[];
  evidenceMap: Map<string, RemediationEvidenceItem>;
  onInspectEvidence: (ref: string) => void;
}) {
  if (populations.length === 0) {
    return (
      <p className="text-[13px] text-[#5A6A79]">
        No separate observed populations were recorded in this assessment.
      </p>
    );
  }

  const maxCount = Math.max(
    1,
    ...populations.flatMap((p) => [p.input_count, p.output_count]),
  );

  const predictionByPop = new Map<string, ConditionalPrediction>();
  for (const pred of predictions) {
    predictionByPop.set(pred.population_id, pred);
  }

  const shortfallCount = populations.filter((p) => p.classification === "shortfall").length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <h4 className="text-[14.5px] font-semibold text-[#141E26]">
            Observed populations ({populations.length} separate
            {shortfallCount > 0 ? ` · ${shortfallCount} with shortfall` : ""})
          </h4>
          <EpistemicBadge authority="observed" />
          <EpistemicBadge authority="host_calculation" />
        </div>
        <span className="text-[12px] font-medium text-[#5A6A79]">
          Per-population only — never summed across windows or stages
        </span>
      </div>

      {/* Grouped visual comparison bars — each population remains strictly distinct */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {populations.map((pop, idx) => {
          const inPct = Math.max(2, (pop.input_count / maxCount) * 100);
          const outPct = pop.output_count > 0 ? Math.max(2, (pop.output_count / maxCount) * 100) : 0;
          const pred = predictionByPop.get(pop.population_id);
          const isShort = pop.classification === "shortfall";
          const isExcess = pop.classification === "excess";
          const barOutColor = isShort
            ? "bg-[#C46E12]"
            : isExcess
              ? "bg-[#C82845]"
              : "bg-[#168449]";

          return (
            <div
              key={pop.population_id}
              className={cn(
                "rounded-lg border p-4 space-y-3",
                isShort
                  ? "border-[#F2D5A3] bg-[#FFFDF8]"
                  : isExcess
                    ? "border-[#F5C6CE] bg-[#FFF8F9]"
                    : "border-[#C2E5D0] bg-[#F7FCF9]",
              )}
            >
              <div className="space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-[12.5px] font-semibold text-[#141E26]">
                    Population {idx + 1}
                  </p>
                  <StatusMark tone={isShort ? "warn" : isExcess ? "error" : "ok"}>
                    {pop.classification}
                  </StatusMark>
                </div>
                <p className="font-mono text-[11.5px] font-medium text-[#3F4E5E] truncate" title={pop.component ?? "Component unscoped"}>
                  {pop.component ?? "Component unscoped"}
                </p>
                <p className="text-[11.5px] text-[#5A6A79]">
                  {pop.window_start && pop.window_end
                    ? `${formatDateTimeUtc(pop.window_start).slice(0, 19)} → ${formatDateTimeUtc(pop.window_end).slice(11, 19)} UTC`
                    : "Window bounds unrecorded"}
                </p>
              </div>

              <div className="space-y-2 tabular-nums">
                <div>
                  <div className="flex justify-between text-[12px]">
                    <span className="text-[#3F4E5E]">Input ({pop.input_basis})</span>
                    <span className="font-semibold text-[#141E26]">{pop.input_count}</span>
                  </div>
                  <div className="mt-1 h-2.5 w-full overflow-hidden rounded-sm bg-[#E6EBF0]">
                    <div
                      className="h-full rounded-sm bg-[#0F6A6E]"
                      style={{ width: `${inPct}%` }}
                    />
                  </div>
                </div>
                <div>
                  <div className="flex justify-between text-[12px]">
                    <span className="text-[#3F4E5E]">Output ({pop.output_basis})</span>
                    <span className="font-semibold text-[#141E26]">{pop.output_count}</span>
                  </div>
                  <div className="mt-1 h-2.5 w-full overflow-hidden rounded-sm bg-[#E6EBF0]">
                    <div
                      className={cn("h-full rounded-sm", barOutColor)}
                      style={{ width: `${outPct}%` }}
                    />
                  </div>
                </div>
              </div>

              <dl className="grid grid-cols-2 gap-2 border-t border-[#E6EBF0] pt-2.5 text-[12px] tabular-nums">
                <div>
                  <dt className="text-[#5A6A79]">Output / input</dt>
                  <dd className="font-semibold text-[#141E26]">
                    {formatExactRatio(pop.output_input_ratio)}
                  </dd>
                </div>
                <div>
                  <dt className="text-[#5A6A79]">
                    {isExcess ? "Excess" : "Shortfall"}
                  </dt>
                  <dd
                    className={cn(
                      "font-semibold",
                      isShort
                        ? "text-[#8A4B08]"
                        : isExcess
                          ? "text-[#9E1C36]"
                          : "text-[#15633A]",
                    )}
                  >
                    {isExcess ? `+${pop.excess}` : `${pop.shortfall} records`}
                  </dd>
                </div>
              </dl>

              {pred && (
                <div className="rounded bg-[#FFF9EE] px-2.5 py-2 text-[11.5px] text-[#7A4107]">
                  <span className="font-semibold">Conditional recovery:</span>{" "}
                  up to +{pred.value} outputs if eligible gap is closed (unverified assumptions apply).
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
                <EvidenceRefList
                  refs={pop.evidence_refs}
                  evidenceMap={evidenceMap}
                  onInspect={onInspectEvidence}
                  maxVisible={2}
                />
                <span className="font-mono text-[10.5px] text-[#758494]">
                  {shortId(pop.population_id)}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Metric Deviations Comparison Table */}
      {deviations.length > 0 && (
        <div className="space-y-2.5">
          <div className="flex flex-wrap items-center gap-2">
            <h5 className="text-[13.5px] font-semibold text-[#141E26]">
              Observed metric comparisons
            </h5>
            <EpistemicBadge authority="host_calculation" />
          </div>
          <div className="overflow-x-auto rounded-lg border border-[#E0E6EC]">
            <table className="w-full min-w-[600px] text-left text-[12.5px] tabular-nums">
              <thead className="border-b border-[#EAEEF2] bg-[#F8FAFB] text-[11.5px] font-medium text-[#5A6A79]">
                <tr>
                  <th className="py-2.5 pl-4 pr-3 font-medium">Component &amp; metric</th>
                  <th className="px-3 py-2.5 text-right font-medium">Comparison baseline</th>
                  <th className="px-3 py-2.5 text-right font-medium">Observed current</th>
                  <th className="px-3 py-2.5 text-right font-medium">Deviation</th>
                  <th className="px-3 py-2.5 font-medium">Populations</th>
                  <th className="py-2.5 pl-3 pr-4 font-medium">Evidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EAEEF2] bg-white">
                {deviations.map((dev, idx) => (
                  <tr key={`${dev.current_population}-${dev.name}-${idx}`}>
                    <td className="py-3 pl-4 pr-3">
                      <span className="font-mono text-[12px] font-semibold text-[#141E26]">
                        {dev.component}
                      </span>
                      <span className="block text-[11.5px] text-[#5A6A79]">
                        {dev.name}
                      </span>
                    </td>
                    <td className="px-3 py-3 text-right font-medium text-[#15633A]">
                      {dev.percentage_points !== null
                        ? formatExactRatio(dev.baseline)
                        : String(dev.baseline)}
                    </td>
                    <td className="px-3 py-3 text-right font-semibold text-[#8A4B08]">
                      {dev.percentage_points !== null
                        ? formatExactRatio(dev.current)
                        : String(dev.current)}
                    </td>
                    <td className="px-3 py-3 text-right font-semibold text-[#9E1C36]">
                      {dev.percentage_points !== null
                        ? formatPercentagePoints(dev.percentage_points)
                        : String(dev.delta)}
                    </td>
                    <td className="px-3 py-3 font-mono text-[11px] text-[#5A6A79]">
                      {shortId(dev.current_population)} vs {shortId(dev.baseline_population)}
                    </td>
                    <td className="py-3 pl-3 pr-4">
                      <EvidenceRefList
                        refs={dev.evidence_refs}
                        evidenceMap={evidenceMap}
                        onInspect={onInspectEvidence}
                        maxVisible={2}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Conditional Prediction Assumptions */}
      {predictions.length > 0 && (
        <details className="rounded-lg border border-[#F2D5A3] bg-[#FFFBF2] px-4 py-3 text-[12.5px]">
          <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-2 font-medium text-[#7A4107]">
            <span className="flex items-center gap-2">
              <span className="font-semibold">
                Assumptions behind conditional recovery predictions ({predictions.length} populations)
              </span>
              <EpistemicBadge authority="conditional_advice" />
            </span>
            <span className="text-[11.5px] underline">Inspect assumptions</span>
          </summary>
          <div className="mt-3 space-y-3 border-t border-[#F2D5A3] pt-3">
            {predictions.map((pred) => (
              <div key={pred.population_id} className="space-y-1">
                <p className="font-semibold text-[#141E26] tabular-nums">
                  Population <code className="font-mono text-[11.5px]">{shortId(pred.population_id)}</code>
                  {" · "}+{pred.value} conditional outputs ({pred.basis.replace(/_/g, " ")})
                </p>
                <ul className="list-disc space-y-1 pl-5 text-[#5A4B26]">
                  {pred.assumptions.map((a, i) => (
                    <li key={i}>{a}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </details>
      )}
    </div>
  );
}
