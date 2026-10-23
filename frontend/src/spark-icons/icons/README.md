# Spark app icon: A · Literal

A diamond outline, an inner square and a solid four-point star, in Small Planet ink, paper and Egyptian blue. Put everything except `tools/` in `frontend/public/icons/` (or your static-assets folder).

## Files

| File | Use |
|---|---|
| `spark-mark.svg` | Master mark, transparent, for light backgrounds (ink `#2B1F12`, square `#6B5638`, star `#244E86`) |
| `spark-mark-dark.svg` | Master mark for dark backgrounds (`#EEE0C4` / `#B39C7A` / `#8EB1E3`) |
| `spark-mark-mono.svg` | Single colour via `currentColor`, for inline use in the UI |
| `spark-lockup.svg` / `spark-lockup-dark.svg` | Mark + "Spark" wordmark (Fraunces SOFT 100, WONK 1, opsz 144, wght 400), **converted to outlines**, so no font is needed |
| `favicon.svg` | Simplified mark (no inner square, heavier strokes); switches colours with the browser's light/dark setting |
| `favicon.ico` | 16, 32, 48 px fallback |
| `favicon-16.png`, `favicon-32.png`, `favicon-48.png` | PNG favicons |
| `icon-192.png`, `icon-512.png` | PWA icons, `purpose: any` (paper rounded square) |
| `icon-maskable-192.png`, `icon-maskable-512.png` | PWA icons, `purpose: maskable` (full-bleed paper, mark inside the 80 % safe zone) |
| `icon-monochrome-512.png` | Android 13+ themed icon, `purpose: monochrome` (alpha mask, no inner square) |
| `apple-touch-icon.png` | 180 px, iOS home screen (full-bleed; iOS rounds the corners) |
| `icon-dark-512.png` | Dark version for stores, splash screens and social cards |
| `*.svg` sources of each PNG | Kept so the rasters can be regenerated |

## `<head>`

```html
<link rel="icon" href="/icons/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/icons/favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<meta name="theme-color" content="#EAD5AC" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#21180E" media="(prefers-color-scheme: dark)">
```

## `manifest.webmanifest`

```json
{
  "name": "Spark",
  "short_name": "Spark",
  "background_color": "#EAD5AC",
  "theme_color": "#EAD5AC",
  "icons": [
    { "src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },
    { "src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" },
    { "src": "/icons/icon-maskable-192.png", "sizes": "192x192", "type": "image/png", "purpose": "maskable" },
    { "src": "/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" },
    { "src": "/icons/icon-monochrome-512.png", "sizes": "512x512", "type": "image/png", "purpose": "monochrome" }
  ]
}
```

## Rules
- Clear space around the mark: at least 10 % of its width on every side.
- Minimum size: 16 px, using the favicon version (no inner square).
- Don't recolour the star in anything other than Egyptian blue (light `#244E86`, dark `#8EB1E3`), or in ink for single-colour uses.
- Don't add gradients, glows or shadows.

## Regenerating
`tools/make_icons.py <out_dir> <fraunces.ttf>` rebuilds every file. It needs `fonttools`, `uharfbuzz`, `pillow` and `playwright`, plus a static Fraunces instance at SOFT 100, WONK 1, opsz 144, wght 400 (make one from `@fontsource-variable/fraunces` with `fontTools.varLib.instancer`).
