import { useState } from "react";

import { type Theme, type ThemeChoice, getThemeChoice, setThemeChoice } from "../../lib/theme";

/**
 * Dev-only reference page (P1-09): tokens, type scale, spacing, radii, elevation and
 * motion from design-system.md, rendered with the real CSS. Primitives join in P1-10.
 * Sample copy comes from the design brief.
 */

const COLOUR_TOKENS = [
  ["--paper", "App background, under the texture"],
  ["--surface", "Panels (translucent)"],
  ["--surface-solid", "Sheets, toasts, menus"],
  ["--ink", "Text, line art, selected fills"],
  ["--ink-muted", "Meta, labels, inactive tabs"],
  ["--ink-dim", "Disabled text only"],
  ["--line", "Decorative hairlines"],
  ["--line-strong", "Control borders (≥ 3:1)"],
  ["--accent", "The companion only, and focus"],
  ["--accent-soft", "Suggestion-card background"],
  ["--attention", "Rare system problems"],
  ["--on-ink", "Text on an ink button"],
] as const;

const TYPE_SCALE = [
  ["type-quote", "Fraunces 31/1.20 · 360", "Men are disturbed not by the things which happen, but by the opinions about the things."],
  ["type-display", "Fraunces 32/1.04 · 400", "Good evening, Shash"],
  ["type-heading", "Fraunces 24/1.15 · 400", "Journal"],
  ["type-companion", "Fraunces italic 19/1.32 · accent", "Welcome back. No catching up needed: let’s just log today."],
  ["type-journal", "Fraunces 19/1.6 · 380", "Spent the evening reading about plasma propulsion again. I keep coming back to the idea that…"],
  ["type-title", "Commissioner 15/1.3 · 600", "Guitar practice"],
  ["type-body", "Commissioner 16/1.45", "Draft cover letter for ML role"],
  ["type-body-s", "Commissioner 14/1.45", "Home-cooked · Outside · Skipped"],
  ["type-meta", "Commissioner 13/1.4 · muted", "Tomorrow · Practice scales 20 min"],
  ["type-caption", "Commissioner 12/1.35 · muted", "3 days this week · best run 12"],
  ["type-tab", "Commissioner 11/1.2", "Today"],
] as const;

const SPACING = [
  ["--space-1", 4],
  ["--space-2", 8],
  ["--space-3", 12],
  ["--space-4", 16],
  ["--space-gutter", 22],
  ["--space-5", 24],
  ["--space-6", 32],
  ["--space-7", 40],
  ["--space-8", 56],
] as const;

const RADII = [
  ["--r-s", "Small controls (desktop)"],
  ["--r-m", "Wrapped status pill"],
  ["--r-l", "Panels, sheet corners"],
  ["--r-full", "Chips, buttons, inputs"],
] as const;

const MOTION = [
  ["--dur-quick", "Press, toggle, check"],
  ["--dur-move", "Sheet open/close, tab change"],
  ["--dur-calm", "Reveals, a suggestion arriving"],
  ["--ease", "Default: no overshoot, no bounce"],
] as const;

const THEME_CHOICES: readonly ThemeChoice[] = ["system", "light", "dark"];

/** Current values of CSS custom properties. `data-theme` is set before the re-render that
 *  follows a theme change, so reading during render sees the new theme's values. */
function tokenValues(names: readonly string[]): Record<string, string> {
  const style = getComputedStyle(document.documentElement);
  return Object.fromEntries(names.map((n) => [n, style.getPropertyValue(n).trim()]));
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="mt-12" aria-labelledby={`sg-${title}`}>
      <h2 id={`sg-${title}`} className="type-heading mb-5">
        {title}
      </h2>
      {children}
    </section>
  );
}

export default function Styleguide() {
  const [choice, setChoice] = useState<ThemeChoice>(getThemeChoice);
  const [theme, setTheme] = useState<Theme>(
    () => (document.documentElement.dataset.theme as Theme | undefined) ?? "light",
  );
  const colours = tokenValues(COLOUR_TOKENS.map(([name]) => name));

  const choose = (next: ThemeChoice) => {
    setChoice(next);
    setTheme(setThemeChoice(next));
  };

  // ?probe=paper hides everything but the paper, for the contrast measurement.
  if (new URLSearchParams(location.search).get("probe") === "paper") return null;

  return (
    <main className="mx-auto max-w-[880px] px-gutter pb-24 pt-10 lg:px-10">
      <p className="type-meta">Dev only · design-system.md</p>
      <h1 className="type-display mt-2">Small Planet</h1>
      <p className="type-companion mt-4 max-w-[560px]">
        A warm, aged-papyrus notebook with a small-planet metaphor.
      </p>

      <div role="group" aria-label="Theme" className="mt-8 flex gap-2">
        {THEME_CHOICES.map((option) => (
          <button
            key={option}
            type="button"
            aria-pressed={choice === option}
            onClick={() => choose(option)}
            className="type-body-s min-h-tap rounded-full border border-line-strong px-5 capitalize aria-pressed:bg-ink aria-pressed:text-on-ink"
          >
            {option}
          </button>
        ))}
      </div>
      <p className="type-caption mt-2">Showing the {theme} theme.</p>

      <Section title="Colour">
        <ul className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
          {COLOUR_TOKENS.map(([name, role]) => (
            <li key={name} className="flex items-center gap-4">
              <span
                className="size-12 shrink-0 rounded-full border border-line"
                style={{ background: `var(${name})` }}
              />
              <span>
                <code className="type-body-s block font-ui">{name}</code>
                <span className="type-caption block">
                  {colours[name]} · {role}
                </span>
              </span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Type">
        <ul className="space-y-7">
          {TYPE_SCALE.map(([utility, spec, sample]) => (
            <li key={utility}>
              <p className="type-caption mb-1">
                <code className="font-ui">{utility}</code> · {spec}
              </p>
              <p className={utility}>{sample}</p>
            </li>
          ))}
          <li>
            <p className="type-caption mb-1">
              <code className="font-ui">type-value</code> · Fraunces 28/1 · unit in Commissioner 13 muted
            </p>
            <p>
              <span className="type-value">7½</span>{" "}
              <span className="font-ui text-[0.8125rem] text-ink-muted">h</span>
            </p>
          </li>
        </ul>
      </Section>

      <Section title="Spacing">
        <ul className="space-y-2">
          {SPACING.map(([name, px]) => (
            <li key={name} className="flex items-center gap-4">
              <code className="type-caption w-32 shrink-0 font-ui">
                {name} · {px}
              </code>
              <span className="h-3 rounded-full bg-ink" style={{ width: `var(${name})` }} />
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Radii">
        <ul className="flex flex-wrap gap-4">
          {RADII.map(([name, role]) => (
            <li key={name} className="w-36">
              <span
                className="block h-16 border border-line-strong"
                style={{ borderRadius: `var(${name})` }}
              />
              <code className="type-caption mt-2 block font-ui">{name}</code>
              <span className="type-caption block">{role}</span>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Elevation">
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-l bg-surface px-4 py-3.5">
            <p className="type-title">e0 · Panel</p>
            <p className="type-meta mt-1">
              Translucent surface in the paper. No border, no shadow.
            </p>
          </div>
          <div className="rounded-l bg-surface-solid px-4 py-3.5 shadow-e1">
            <p className="type-title">e1 · Floating</p>
            <p className="type-meta mt-1">Sheets, toasts, menus. The only shadow in the app.</p>
          </div>
        </div>
      </Section>

      <Section title="Motion">
        <ul className="space-y-2">
          {MOTION.map(([name, role]) => (
            <li key={name} className="type-body-s">
              <code className="font-ui">{name}</code> <span className="text-ink-muted">· {role}</span>
            </li>
          ))}
        </ul>
        <p className="type-caption mt-3">Reduced motion: loops stop, transitions fade ≤ 120ms.</p>
      </Section>

      <Section title="Primitives">
        <p className="type-body text-ink-muted">
          Buttons, chips, panels, sheets, the moon scale and the rest arrive with the app shell
          (P1-10).
        </p>
      </Section>
    </main>
  );
}
