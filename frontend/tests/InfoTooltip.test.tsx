import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { InfoTooltip } from "../src/components/ui/primitives";

afterEach(() => {
  vi.restoreAllMocks();
});

function mockGeometry(
  triggerRect: Partial<DOMRect>,
  tooltipWidth = 256,
  tooltipHeight = 64,
) {
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(
    () =>
      ({
        x: triggerRect.left ?? 0,
        y: triggerRect.top ?? 0,
        top: triggerRect.top ?? 0,
        left: triggerRect.left ?? 0,
        right: (triggerRect.left ?? 0) + (triggerRect.width ?? 16),
        bottom: (triggerRect.top ?? 0) + (triggerRect.height ?? 16),
        width: triggerRect.width ?? 16,
        height: triggerRect.height ?? 16,
        toJSON: () => ({}),
      }) as DOMRect,
  );
  vi.spyOn(HTMLElement.prototype, "offsetWidth", "get").mockReturnValue(
    tooltipWidth,
  );
  vi.spyOn(HTMLElement.prototype, "offsetHeight", "get").mockReturnValue(
    tooltipHeight,
  );
}

describe("InfoTooltip", () => {
  it("portals tooltip to document.body outside overflow-hidden ancestors", () => {
    render(
      <div className="overflow-hidden" data-testid="clipped-panel">
        <InfoTooltip
          text="Wall-clock seconds elapsed since the simulator finished committing its latest finalized 30-second window."
          label="About data freshness"
        />
      </div>,
    );

    const panel = screen.getByTestId("clipped-panel");
    const trigger = screen.getByRole("button", { name: "About data freshness" });
    fireEvent.mouseEnter(trigger);

    const tooltip = screen.getByRole("tooltip");
    expect(tooltip).toHaveTextContent(/finalized 30-second window/i);
    expect(panel.contains(tooltip)).toBe(false);
    expect(tooltip.parentElement).toBe(document.body);
    expect(trigger).toHaveAttribute("aria-describedby", tooltip.id);
    expect(tooltip).toHaveClass("fixed");
  });

  it("clamps horizontal position inside the viewport near the right edge", () => {
    Object.defineProperty(window, "innerWidth", {
      configurable: true,
      value: 1024,
    });
    Object.defineProperty(window, "innerHeight", {
      configurable: true,
      value: 768,
    });
    mockGeometry({ left: 990, top: 240, width: 16, height: 16 }, 256, 64);

    render(<InfoTooltip text="Right-edge tooltip text." label="About monitoring" />);
    fireEvent.click(screen.getByRole("button", { name: "About monitoring" }));

    const tooltip = screen.getByRole("tooltip");
    const left = Number.parseFloat(tooltip.style.left);
    const top = Number.parseFloat(tooltip.style.top);
    expect(left).toBeLessThanOrEqual(1024 - 256 - 8);
    expect(left).toBeGreaterThanOrEqual(8);
    expect(top).toBe(240 - 8 - 64);
  });

  it("flips below the trigger when there is insufficient space above", () => {
    Object.defineProperty(window, "innerWidth", {
      configurable: true,
      value: 1024,
    });
    Object.defineProperty(window, "innerHeight", {
      configurable: true,
      value: 768,
    });
    mockGeometry({ left: 300, top: 20, width: 16, height: 16 }, 256, 64);

    render(<InfoTooltip text="Top-edge tooltip text." label="About freshness" />);
    fireEvent.click(screen.getByRole("button", { name: "About freshness" }));

    const tooltip = screen.getByRole("tooltip");
    const top = Number.parseFloat(tooltip.style.top);
    expect(top).toBeGreaterThanOrEqual(36 + 8);
  });

  it("closes on Escape and outside click", () => {
    render(<InfoTooltip text="Dismissable tooltip." label="About metric" />);
    const trigger = screen.getByRole("button", { name: "About metric" });

    fireEvent.click(trigger);
    expect(screen.getByRole("tooltip")).toBeInTheDocument();

    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();

    fireEvent.click(trigger);
    expect(screen.getByRole("tooltip")).toBeInTheDocument();

    fireEvent.mouseDown(document.body);
    expect(screen.queryByRole("tooltip")).not.toBeInTheDocument();
  });
});
