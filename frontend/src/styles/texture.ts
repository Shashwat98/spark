/**
 * Papyrus texture layers (design-system.md §6). SVG filter attributes can't read CSS
 * variables, so the per-theme colours of `--tex-fiber-rgb` and `--tex-mottle-rgb` are
 * mirrored here; tokens.test.ts fails if they drift from tokens.css. Opacities stay in
 * CSS (`--tex-mottle`, `--tex-fiber-h`, `--tex-fiber-v`).
 */

import type { Theme } from "../lib/theme";

type Rgb = readonly [number, number, number];

export const TEXTURE_RGB: Record<Theme, { fiber: Rgb; mottle: Rgb }> = {
  light: { fiber: [0.42, 0.27, 0.1], mottle: [0.55, 0.33, 0.1] },
  dark: { fiber: [0.93, 0.8, 0.58], mottle: [0, 0, 0] },
};

export interface TextureLayer {
  name: "mottle" | "fiber-h" | "fiber-v";
  baseFrequency: string;
  numOctaves: number;
  colour: "fiber" | "mottle";
  /** alpha = k · noise + o */
  k: number;
  o: number;
  opacityVar: string;
}

export const TEXTURE_LAYERS: readonly TextureLayer[] = [
  { name: "mottle", baseFrequency: "0.011", numOctaves: 4, colour: "mottle", k: 1.8, o: -0.7, opacityVar: "--tex-mottle" },
  { name: "fiber-h", baseFrequency: "0.005 0.32", numOctaves: 2, colour: "fiber", k: 2.4, o: -1.15, opacityVar: "--tex-fiber-h" },
  { name: "fiber-v", baseFrequency: "0.32 0.005", numOctaves: 2, colour: "fiber", k: 2.4, o: -1.15, opacityVar: "--tex-fiber-v" },
];

/** feColorMatrix values: `0 0 0 0 R  0 0 0 0 G  0 0 0 0 B  k 0 0 0 o` (design-system.md §6). */
export function colourMatrix([r, g, b]: Rgb, k: number, o: number): string {
  return `0 0 0 0 ${r}  0 0 0 0 ${g}  0 0 0 0 ${b}  ${k} 0 0 0 ${o}`;
}
