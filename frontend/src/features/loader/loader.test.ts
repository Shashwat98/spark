import { describe, expect, it } from "vitest";

import frame1 from "../../assets/sisyphus/sisyphus-frame-1-contact.svg?raw";
import frame2 from "../../assets/sisyphus/sisyphus-frame-2-drive.svg?raw";
import frame3 from "../../assets/sisyphus/sisyphus-frame-3-switch.svg?raw";
import frame4 from "../../assets/sisyphus/sisyphus-frame-4-recover.svg?raw";
import planetLayer from "../../assets/sisyphus/sisyphus-layer-planet.svg?raw";
import data from "../../content/quotes.json";
import { type Clock, LoadingGate, MIN_VISIBLE_MS, SHOW_AFTER_MS } from "./gate";
import { GROUND_SPEED, SHRUBS_PATH, STRIDE_S, legPoints, poseAt } from "./geometry";
import { COLD_START_HOLD_MS } from "../../lib/splash";
import { AVOID_LAST, type Quote, QUOTES, pickQuote } from "./quotes";
import { splashSvg } from "./splashMarkup";

const attr = (svg: string, id: string, name: string) =>
  svg.match(new RegExp(`id="${id}"[^>]*?\\s${name}="([^"]+)"`))?.[1];

describe("the treadmill matches the drawn key frames", () => {
  it.each([
    // Drawn at exact quarter strides (labelled 0, 683, 1365 and 2048 ms in the README).
    [frame1, 0],
    [frame2, 1],
    [frame3, 2],
    [frame4, 3],
  ])("frame %#", (svg, quarter) => {
    const pose = poseAt((quarter * STRIDE_S) / 4);
    expect(pose.nearLeg).toBe(attr(svg, "leg-near", "d"));
    expect(pose.farLeg).toBe(attr(svg, "leg-far", "d"));
    const drawnAngle = Number(attr(svg, "planet-layer", "transform")?.match(/rotate\(([-\d.]+)/)?.[1]);
    expect(pose.planetAngle).toBeCloseTo(drawnAngle, 1);
  });

  it("uses the shrubs exactly as placed in the planet layer", () => {
    expect(attr(planetLayer, "shrubs", "d")).toBe(SHRUBS_PATH);
  });
});

describe("no foot-skate (D-017)", () => {
  // Stance is 0–60% of the stride: the ankle is on the ground and must move back at
  // exactly the ground's speed, in the figure's own frame (ground is y = 0.6 there).
  const dt = 0.001;
  const stance = Array.from({ length: 59 }, (_, i) => (i + 0.5) / 100);

  it("the planted ankle stays on the ground", () => {
    for (const phase of stance) expect(legPoints(phase)[3]).toBeCloseTo(0.6, 6);
  });

  it("the planted ankle moves back at ground speed (within 0.5%)", () => {
    for (const phase of stance) {
      const x0 = legPoints(phase)[2]!;
      const x1 = legPoints(phase + dt / STRIDE_S)[2]!;
      const speed = (x0 - x1) / dt;
      expect(Math.abs(speed - GROUND_SPEED) / GROUND_SPEED).toBeLessThan(0.005);
    }
  });

  it("ground speed is 2π · 420 / 90", () => {
    expect(GROUND_SPEED).toBeCloseTo(29.32, 2);
  });

  it("the planet turns right to left, once every 90 s", () => {
    expect(poseAt(45).planetAngle).toBeCloseTo(-180, 6);
    expect(poseAt(22.5).planetAngle).toBeLessThan(0);
  });

  it("the body bobs between 0 and 1 px, once per step", () => {
    expect(poseAt(0).bob).toBeCloseTo(0, 6);
    expect(poseAt(STRIDE_S / 4).bob).toBeCloseTo(1, 6);
    expect(poseAt(STRIDE_S / 2).bob).toBeCloseTo(0, 6);
  });
});

describe("when the loader shows (D-035)", () => {
  function fakeClock() {
    let now = 0;
    let timers: { at: number; fn: () => void; id: number }[] = [];
    let next = 1;
    const clock: Clock = {
      now: () => now,
      setTimeout: (fn, ms) => {
        timers.push({ at: now + ms, fn, id: next });
        return next++;
      },
      clearTimeout: (id) => {
        timers = timers.filter((t) => t.id !== id);
      },
    };
    const advance = (to: number) => {
      for (;;) {
        const due = timers.filter((t) => t.at <= to).sort((a, b) => a.at - b.at)[0];
        if (!due) break;
        timers = timers.filter((t) => t !== due);
        now = due.at;
        due.fn();
      }
      now = to;
    };
    return { clock, advance };
  }

  function run(readyAt: number | null, dismissAt: number | null = null) {
    const { clock, advance } = fakeClock();
    const log: [number, boolean][] = [];
    const gate = new LoadingGate((visible) => log.push([clock.now(), visible]), clock);
    gate.start();
    const events = [
      ...(readyAt === null ? [] : [[readyAt, () => gate.ready()] as const]),
      ...(dismissAt === null ? [] : [[dismissAt, () => gate.dismiss()] as const]),
    ].sort((a, b) => a[0] - b[0]);
    for (const [at, fn] of events) {
      advance(at);
      fn();
    }
    advance(20_000);
    return log;
  }

  it("never shows when ready within 400 ms", () => {
    expect(run(SHOW_AFTER_MS - 1)).toEqual([]);
  });

  it("shows at 400 ms and stays at least 2.5 s", () => {
    expect(run(1_000)).toEqual([
      [SHOW_AFTER_MS, true],
      [SHOW_AFTER_MS + MIN_VISIBLE_MS, false],
    ]);
  });

  it("hides as soon as ready once 2.5 s have passed", () => {
    expect(run(5_000)).toEqual([
      [SHOW_AFTER_MS, true],
      [5_000, false],
    ]);
  });

  it("a tap hides it at once and it doesn't come back for that wait", () => {
    expect(run(9_000, 1_200)).toEqual([
      [SHOW_AFTER_MS, true],
      [1_200, false],
    ]);
  });

  it("a tap before it shows means it never shows", () => {
    expect(run(9_000, 100)).toEqual([]);
  });

  describe("on a cold start (D-058)", () => {
    function coldStart(shownAt: number, readyAt: number, dismissAt: number | null = null) {
      const { clock, advance } = fakeClock();
      const log: [number, boolean][] = [];
      const gate = new LoadingGate((visible) => log.push([clock.now(), visible]), clock, COLD_START_HOLD_MS);
      advance(shownAt + 150); // the app mounts a moment after index.html painted the frame
      gate.showNow(shownAt);
      if (dismissAt !== null && dismissAt < readyAt) {
        advance(dismissAt);
        gate.dismiss();
      }
      advance(readyAt);
      gate.ready();
      advance(10_000);
      return { log, visible: gate.isVisible() };
    }

    it("is visible at once and holds until 8 s after the first frame appeared", () => {
      expect(coldStart(40, 300)).toEqual({ log: [[8040, false]], visible: false });
    });

    it("waits for a slow start beyond 8 s", () => {
      expect(coldStart(40, 9000).log).toEqual([[9000, false]]);
    });

    it("a tap skips it at once", () => {
      expect(coldStart(40, 3000, 1000).log).toEqual([[1000, false]]);
    });

    it("dispose stops it quietly (React StrictMode re-runs effects)", () => {
      const { clock, advance } = fakeClock();
      const log: boolean[] = [];
      const gate = new LoadingGate((visible) => log.push(visible), clock, COLD_START_HOLD_MS);
      gate.showNow(0);
      gate.dispose();
      advance(10_000);
      expect(log).toEqual([]);
    });
  });
});

describe("quotes (DESIGN_WORKFLOW.md)", () => {
  it("has 10 to 15 quotes with unique ids", () => {
    expect(QUOTES.length).toBeGreaterThanOrEqual(10);
    expect(QUOTES.length).toBeLessThanOrEqual(15);
    expect(new Set(QUOTES.map((q) => q.id)).size).toBe(QUOTES.length);
  });

  it.each(data.quotes.map((q) => [q.id, q] as const))("%s is complete, short and sourced", (_, quote) => {
    expect(quote.text.split(/\s+/).length).toBeLessThanOrEqual(30);
    for (const field of ["author", "work", "locator", "translator", "edition"] as const) {
      expect(quote[field].trim()).not.toBe("");
    }
    expect(quote.source).toMatch(/^https?:\/\/(www\.gutenberg\.org|classics\.mit\.edu|en\.wikisource\.org)\//);
    expect(quote.verified).toBe(true);
  });

  it("keeps out the known misattributions", () => {
    const all = JSON.stringify(data).toLowerCase();
    expect(all).not.toContain("excellence, then, is not an act"); // Will Durant, not Aristotle
    expect(all).not.toContain("camus"); // The Myth of Sisyphus is still in copyright
  });

  it("never picks any of the last three", () => {
    const recent = QUOTES.slice(0, AVOID_LAST).map((q) => q.id);
    for (let i = 0; i < 200; i++) {
      const picked = pickQuote(QUOTES, recent, () => i / 200);
      expect(recent).not.toContain(picked.id);
    }
  });

  it("only looks at the last three it remembers", () => {
    const quotes: Quote[] = QUOTES.slice(0, 5) as Quote[];
    const recent = [quotes[0]!.id, quotes[1]!.id, quotes[2]!.id, quotes[3]!.id];
    const picks = new Set(Array.from({ length: 50 }, (_, i) => pickQuote(quotes, recent, () => i / 50).id));
    expect(picks).toEqual(new Set([quotes[0]!.id, quotes[4]!.id]));
  });
});

describe("the first frame before the app loads (D-058)", () => {
  const markup = splashSvg(frame1);

  it("is key frame 1, the pose the animation starts from", () => {
    const d = (name: string) => frame1.match(new RegExp(`id="${name}" d="([^"]+)"`))?.[1];
    expect(markup).toContain(`d="${poseAt(0).nearLeg}"`);
    expect(markup).toContain(`d="${poseAt(0).farLeg}"`);
    expect(d("leg-near")).toBe(poseAt(0).nearLeg);
  });

  it("follows the theme instead of fixed colours, and is hidden from screen readers", () => {
    expect(markup).not.toMatch(/#[0-9A-Fa-f]{6}/);
    expect(markup).toContain('stroke="var(--ink-muted)"');
    expect(markup).toContain('fill="var(--paper)"');
    expect(markup).toContain('aria-hidden="true"');
    expect(markup).toContain('preserveAspectRatio="xMidYMax meet"');
    expect(markup).not.toMatch(/<title|<desc|\sid="/);
  });
});
