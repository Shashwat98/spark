import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import { formatValue } from "../lib/format";
import { TOAST_MS, currentToast, dismissToast, showToast } from "../lib/toast";
import { AIAction, Button, IconButton } from "./Button";
import { Chip, ChipGroup } from "./Chip";
import { MoonScale } from "./MoonScale";
import { activeTab } from "./tabs";

// The attribute, not the `disabled:` Tailwind variants in the class list.
const DISABLED_ATTRIBUTE = /<button[^>]*\sdisabled=""/;

describe("tabs", () => {
  it.each([
    ["/", "/"],
    ["/calendar", "/calendar"],
    ["/track", "/track"],
    ["/brain", "/brain"],
    ["/note/abc", "/brain"],
    ["/settings/suggestions", "/more"],
    ["/journal", "/journal"],
    ["/more", "/more"],
    ["/goals", "/more"],
    ["/review", "/more"],
    ["/settings", "/more"],
    ["/styleguide", "/"],
  ])("%s belongs to %s", (path, tab) => {
    expect(activeTab(path)).toBe(tab);
  });
});

describe("formatValue", () => {
  it.each([
    [7.5, "7½"],
    [7, "7"],
    [0.5, "0½"],
    [12.25, "12.25"],
    [-3, "−3"],
  ])("%s → %s", (value, text) => {
    expect(formatValue(value)).toBe(text);
  });
});

describe("toast", () => {
  afterEach(() => {
    dismissToast();
    vi.useRealTimers();
  });

  it("stays for the 5 s Undo window, then goes", () => {
    vi.useFakeTimers();
    showToast("Saved", () => {});
    vi.advanceTimersByTime(TOAST_MS - 1);
    expect(currentToast()?.text).toBe("Saved");
    vi.advanceTimersByTime(1);
    expect(currentToast()).toBeNull();
  });

  it("a new toast replaces the current one and restarts the window", () => {
    vi.useFakeTimers();
    showToast("Saved");
    vi.advanceTimersByTime(4_000);
    showToast("Done");
    vi.advanceTimersByTime(4_000);
    expect(currentToast()?.text).toBe("Done");
  });

  it("is 5 seconds (D-036)", () => {
    expect(TOAST_MS).toBe(5_000);
  });
});

describe("accessible markup", () => {
  it("the moon scale is a labelled group of five pressable moons", () => {
    const html = renderToStaticMarkup(<MoonScale label="Sleep quality" value={3} onChange={() => {}} />);
    expect(html).toContain('role="group" aria-label="Sleep quality, 3 of 5"');
    expect(html.match(/aria-label="Quality \d"/g)).toHaveLength(5);
    expect(html).toContain('aria-label="Quality 3" aria-pressed="true"');
  });

  it("an unavailable AI action stays visible, disabled, with its reason", () => {
    const html = renderToStaticMarkup(<AIAction unavailable="Needs the laptop">Sketch it</AIAction>);
    expect(html).toMatch(DISABLED_ATTRIBUTE);
    expect(html).toContain("border-dashed");
    expect(html).toContain("Needs the laptop");
    expect(html).toContain("Sketch it");
  });

  it("an available AI action is an ordinary secondary button", () => {
    const html = renderToStaticMarkup(<AIAction>Sketch it</AIAction>);
    expect(html).not.toMatch(DISABLED_ATTRIBUTE);
    expect(html).not.toContain("Needs the laptop");
  });

  it("chips report their pressed state; suggestions don't", () => {
    const html = renderToStaticMarkup(
      <ChipGroup label="Lunch">
        <Chip selected>Home-cooked</Chip>
        <Chip>Outside</Chip>
        <Chip suggested>+ Solar wind</Chip>
      </ChipGroup>,
    );
    expect(html).toContain('role="group" aria-label="Lunch"');
    expect(html.match(/aria-pressed="true"/g)).toHaveLength(1);
    expect(html.match(/aria-pressed="false"/g)).toHaveLength(1);
    expect(html).toContain("border-dashed border-accent");
  });

  it("icon buttons carry an accessible name; buttons default to type=button", () => {
    expect(renderToStaticMarkup(<IconButton icon="plus" label="Capture" />)).toContain('aria-label="Capture"');
    expect(renderToStaticMarkup(<Button>Save</Button>)).toContain('type="button"');
  });

  it("nothing uses red or a sparkle", () => {
    const html = renderToStaticMarkup(<AIAction unavailable="Needs the laptop">Sketch it</AIAction>);
    expect(html).not.toMatch(/red|sparkle|wand/i);
  });
});
