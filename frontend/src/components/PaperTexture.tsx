import { TEXTURE_LAYERS, TEXTURE_RGB, colourMatrix } from "../styles/texture";

const THEMES = ["light", "dark"] as const;

/**
 * The papyrus texture (DESIGN.md §1, design-system.md §6): crossed fibres and age
 * mottling from SVG noise, in one fixed layer behind the whole app that never scrolls,
 * so the filters render once instead of on every scroll frame. Mount it once, in the
 * app shell. Both themes' layers are defined; CSS shows the one matching data-theme.
 */
export function PaperTexture() {
  return (
    <svg className="paper-texture" aria-hidden="true" focusable="false">
      <defs>
        {THEMES.flatMap((theme) =>
          TEXTURE_LAYERS.map((layer) => (
            <filter
              key={`${theme}-${layer.name}`}
              id={`paper-${theme}-${layer.name}`}
              x="0"
              y="0"
              width="100%"
              height="100%"
              colorInterpolationFilters="sRGB"
            >
              <feTurbulence baseFrequency={layer.baseFrequency} numOctaves={layer.numOctaves} />
              <feColorMatrix
                type="matrix"
                values={colourMatrix(TEXTURE_RGB[theme][layer.colour], layer.k, layer.o)}
              />
            </filter>
          )),
        )}
      </defs>
      {THEMES.map((theme) => (
        <g key={theme} className={`paper-texture__${theme}`}>
          {TEXTURE_LAYERS.map((layer) => (
            <rect
              key={layer.name}
              width="100%"
              height="100%"
              filter={`url(#paper-${theme}-${layer.name})`}
              style={{ opacity: `var(${layer.opacityVar})` }}
            />
          ))}
        </g>
      ))}
    </svg>
  );
}
