/**
 * The colours a goal or a read calendar can be given by hand (P3-14, D-114): tokens in
 * design-system.md §1. Nothing chosen shows in `--line-strong`. A colour is never the only
 * sign: the goal's or event's name is always written with it.
 */

import type { components } from "./api-types";

export type Colour = components["schemas"]["SettingsOut"]["calendar_colours"][string];

export const COLOURS: readonly { id: Colour; name: string }[] = [
  { id: "ochre", name: "Ochre" },
  { id: "malachite", name: "Malachite" },
  { id: "fig", name: "Fig" },
  { id: "lotus", name: "Lotus" },
];

export const isColour = (value: unknown): value is Colour => COLOURS.some((c) => c.id === value);

/** As CSS, for a block's `--c`. */
export const colourVar = (colour: Colour | null): string => (colour ? `var(--hue-${colour})` : "var(--line-strong)");
