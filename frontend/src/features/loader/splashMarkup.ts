/**
 * The loader's first frame as plain markup, inlined into index.html at build time (D-058),
 * so Sisyphus is on screen before any JavaScript runs and Android's splash hands straight
 * over to him. It's key frame 1 (`sisyphus-frame-1-contact.svg`), the same pose the
 * animation starts from, with its colours turned into theme tokens.
 *
 * Pure string work with no DOM: vite.config.ts imports it.
 */

export function splashSvg(frame: string): string {
  return frame
    .replace(/<title[^>]*>[\s\S]*?<\/title>\s*/, "")
    .replace(/<desc[^>]*>[\s\S]*?<\/desc>\s*/, "")
    .replace(/\s(?:width|height|role|aria-labelledby|color|id)="[^"]*"/g, "")
    .replace(/stroke="#6B5638"/g, 'stroke="var(--ink-muted)"')
    .replace(/fill="#EAD5AC"/g, 'fill="var(--paper)"')
    .replace(
      "<svg ",
      '<svg aria-hidden="true" focusable="false" preserveAspectRatio="xMidYMax meet" ',
    )
    .replace(/>\s+</g, "><")
    .trim();
}
