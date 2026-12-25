import { cn } from "../ui/primitives";

export type StageState =
  | "done"
  | "conditional"
  | "current"
  | "blocked"
  | "test_only"
  | "pending";

export interface WorkflowStage {
  id: string;
  label: string;
  state: StageState;
  detail: string;
  onClick?: () => void;
}

const STATE_DOT: Record<StageState, string> = {
  done: "bg-[#168449] text-white",
  conditional: "bg-[#C46E12] text-white",
  current: "bg-[#0F6A6E] text-white",
  blocked: "bg-[#C82845] text-white",
  test_only: "bg-[#0F6A6E] text-white ring-2 ring-[#B4D6D8]",
  pending: "bg-[#E6EBF0] text-[#5A6A79]",
};

const STATE_SURFACE: Record<StageState, string> = {
  done: "border-[#D5EADB] bg-[#F7FCF9]",
  conditional: "border-[#F2D5A3] bg-[#FFFBF2]",
  current: "border-[#0F6A6E] bg-[#F2F8F8]",
  blocked: "border-[#F5C6CE] bg-[#FFF7F8]",
  test_only: "border-[#B4D6D8] bg-[#F2F8F8]",
  pending: "border-[#E0E6EC] bg-white",
};

const STATE_LABEL: Record<StageState, string> = {
  done: "Complete",
  conditional: "Conditional",
  current: "Next action",
  blocked: "Action needed",
  test_only: "Test only",
  pending: "Pending",
};

export function WorkflowPipelineBar({ stages }: { stages: WorkflowStage[] }) {
  return (
    <nav aria-label="End-to-end Level 2 workflow progress">
      <ol className="grid grid-cols-1 gap-2 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
        {stages.map((stage, idx) => {
          const inner = (
            <div className="flex h-full flex-col justify-between gap-2">
              <div className="flex items-center justify-between gap-2">
                <span
                  className={cn(
                    "inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold tabular-nums",
                    STATE_DOT[stage.state],
                  )}
                  aria-hidden="true"
                >
                  {stage.state === "done" ? "✓" : idx + 1}
                </span>
                <span className="truncate text-[11px] font-medium text-[#5A6A79]">
                  {STATE_LABEL[stage.state]}
                </span>
              </div>
              <div>
                <p className="text-[12.5px] font-semibold leading-4 text-[#141E26]">
                  {stage.label}
                </p>
                <p className="mt-1 text-[11.5px] leading-4 text-[#5A6A79] line-clamp-2">
                  {stage.detail}
                </p>
              </div>
            </div>
          );

          const baseClass = cn(
            "h-full w-full rounded-lg border p-3 text-left transition-colors",
            STATE_SURFACE[stage.state],
            stage.onClick && "cursor-pointer hover:border-[#0F6A6E]",
          );

          return (
            <li key={stage.id} className="min-w-0">
              {stage.onClick ? (
                <button
                  type="button"
                  onClick={stage.onClick}
                  className={baseClass}
                >
                  {inner}
                </button>
              ) : (
                <div className={baseClass}>{inner}</div>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
