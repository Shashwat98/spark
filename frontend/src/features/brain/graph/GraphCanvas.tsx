/**
 * The Brain graph's canvas (P2-15, SCREENS §4.3–4.6, D-065): Sigma draws the shapes and
 * links in WebGL; a DOM layer over it carries the labels (on a paper backing) as real
 * buttons, so the graph works with a keyboard and a screen reader, and every tap target
 * is at least 44 × 44 including its label.
 *
 * - Changes animate over --dur-calm (600 ms): a re-centre slides nodes to their new
 *   places, Keep closes the dash, new suggestions fade in. A removed node fades out over
 *   260 ms (Dismiss). Reduced motion: no movement, a short cross-fade instead.
 * - Keyboard (desktop): Tab enters, arrows move in ring order (roving tabindex), Enter
 *   selects, `o` opens, `k` / `d` keep / dismiss the focused suggestion, Esc leaves.
 * - Loaded lazily: sigma needs WebGL, and stays out of the first bundle.
 */

import Graph from "graphology";
import {
  type KeyboardEvent,
  type ReactNode,
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import Sigma from "sigma";

import { MORE_ID } from "../../../lib/graphLayout";
import { EdgeDashProgram, NodeShapeProgram, SHAPES } from "./programs";
import type { Palette } from "./palette";
import { type Scene, type SceneEdge, type SceneNode, nodeLabel } from "./scene";

export interface GraphCanvasProps {
  scene: Scene;
  selectedId: string | null;
  palette: Palette;
  /** Desktop sizes for labels; mobile otherwise. */
  desktop: boolean;
  /** Space covered at the bottom (the mobile sheet), so the centre sits above it. */
  insetBottom?: number;
  reducedMotion?: boolean;
  /** The "+n more" ring is open. */
  expanded?: boolean;
  onSelect: (id: string) => void;
  onOpen: (id: string) => void;
  onExpand: () => void;
  onKeep: (edgeId: string) => void;
  onDismiss: (edgeId: string) => void;
  /** A tap on a suggested line (mobile) or its node. */
  onSuggestion?: (edgeId: string) => void;
  onPan?: () => void;
  onEscape?: () => void;
  /** Desktop: the floating card shown at a hovered or focused suggested line. */
  renderCard?: (edgeId: string, close: () => void) => ReactNode;
}

interface NodeAttrs {
  x: number;
  y: number;
  size: number;
  color: string;
  fill: string;
  shape: number;
  dashed: number;
  ring: number;
  alpha: number;
  zIndex: number;
}

interface EdgeAttrs {
  size: number;
  color: string;
  dash: number;
  alpha: number;
  zIndex: number;
}

const CALM = 600;
const MOVE = 260;
const QUICK = 120;

/** cubic-bezier(.4, 0, .2, 1), the --ease token. */
function ease(t: number): number {
  const [x1, y1, x2, y2] = [0.4, 0, 0.2, 1];
  const bez = (a: number, b: number, s: number) => 3 * a * s * (1 - s) ** 2 + 3 * b * s * s * (1 - s) + s ** 3;
  let lo = 0;
  let hi = 1;
  for (let i = 0; i < 20; i++) {
    const mid = (lo + hi) / 2;
    if (bez(x1, x2, mid) < t) lo = mid;
    else hi = mid;
  }
  return bez(y1, y2, (lo + hi) / 2);
}

function nodeTarget(node: SceneNode, palette: Palette, selected: boolean): NodeAttrs {
  const stroke =
    node.role === "suggested" ? palette.accent : node.role === "second" || node.role === "more" ? palette.inkMuted : palette.ink;
  return {
    // Graph y points up; the layout's points down.
    x: node.x,
    y: -node.y,
    size: node.size / 2,
    color: stroke,
    fill: palette.paper,
    shape: node.role === "more" ? SHAPES.idea! : (SHAPES[node.type] ?? 1),
    dashed: node.role === "suggested" || node.role === "more" ? 1 : 0,
    ring: selected ? 1 : 0,
    alpha: node.role === "second" ? 0.75 : 1,
    zIndex: node.role === "center" ? 3 : node.role === "second" ? 1 : 2,
  };
}

/** SCREENS §4.5: kept ink 1.15 px at 70%, 2-hop muted 1 px at 50%, suggested accent 1.5 px dashed. */
function edgeTarget(edge: SceneEdge, palette: Palette, overview: boolean): EdgeAttrs {
  if (edge.kind === "suggested") return { size: 1.5, color: palette.accent, dash: 1, alpha: 1, zIndex: 2 };
  if (edge.kind === "kept" && !overview) return { size: 1.15, color: palette.ink, dash: 0, alpha: 0.7, zIndex: 1 };
  return { size: 1, color: palette.inkMuted, dash: 0, alpha: 0.5, zIndex: 0 };
}

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

export default function GraphCanvas(props: GraphCanvasProps) {
  const { scene, selectedId, palette, desktop, insetBottom = 0, reducedMotion = false } = props;
  const stage = useRef<HTMLDivElement>(null);
  const layer = useRef<HTMLDivElement>(null);
  const sigmaRef = useRef<Sigma | null>(null);
  const graphRef = useRef<Graph | null>(null);
  const frame = useRef<number>(0);
  const buttons = useRef(new Map<string, HTMLButtonElement>());
  const lines = useRef(new Map<string, HTMLDivElement>());
  const cardRef = useRef<HTMLDivElement>(null);
  const callbacks = useRef(props);
  const [focusedId, setFocusedId] = useState<string | null>(null);
  const [hoverEdge, setHoverEdge] = useState<string | null>(null);
  const [highlight, setHighlight] = useState<string | null>(null);
  const [zoomed, setZoomed] = useState(false);
  const overview = scene.mode === "everything";

  useEffect(() => {
    callbacks.current = props;
  });

  const ordered = useMemo(() => [...scene.nodes].sort((a, b) => a.order - b.order), [scene.nodes]);
  // The roving stop: the last focused node while it's shown, else the selected one.
  const focusIndex = Math.max(
    0,
    ordered.findIndex((n) => n.id === focusedId),
    focusedId && ordered.some((n) => n.id === focusedId) ? -1 : ordered.findIndex((n) => n.id === selectedId),
  );
  const suggestedLines = useMemo(() => scene.edges.filter((e) => e.kind === "suggested"), [scene.edges]);

  // Keep the DOM layer on top of the WebGL nodes, every frame sigma draws.
  const place = useCallback(() => {
    const sigma = sigmaRef.current;
    const graph = graphRef.current;
    if (!sigma || !graph) return;
    const ratio = sigma.getCamera().ratio;
    for (const [id, el] of buttons.current) {
      if (!graph.hasNode(id)) continue;
      const attrs = graph.getNodeAttributes(id) as NodeAttrs;
      const p = sigma.graphToViewport(attrs);
      const r = sigma.scaleSize(attrs.size) / ratio;
      el.style.transform = `translate3d(${p.x}px, ${p.y}px, 0) translate(-50%, -50%)`;
      el.style.setProperty("--r", `${r}px`);
    }
    const midpoint = (edge: SceneEdge) => {
      if (!graph.hasNode(edge.source) || !graph.hasNode(edge.target)) return null;
      const a = sigma.graphToViewport(graph.getNodeAttributes(edge.source) as NodeAttrs);
      const b = sigma.graphToViewport(graph.getNodeAttributes(edge.target) as NodeAttrs);
      return { a, b, mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2 };
    };
    for (const edge of suggestedLines) {
      const el = lines.current.get(edge.id);
      const m = midpoint(edge);
      if (!el || !m) continue;
      const length = Math.hypot(m.b.x - m.a.x, m.b.y - m.a.y);
      const angle = Math.atan2(m.b.y - m.a.y, m.b.x - m.a.x);
      el.style.width = `${Math.max(0, length - 60)}px`;
      el.style.transform = `translate3d(${m.mx}px, ${m.my}px, 0) translate(-50%, -50%) rotate(${angle}rad)`;
      if (edge.edgeId === hoverEdge && cardRef.current) {
        cardRef.current.style.transform = `translate3d(${m.mx}px, ${m.my}px, 0) translate(calc(-100% - 40px), -30%)`;
      }
    }
    setZoomed(ratio < 1 / 1.5);
  }, [suggestedLines, hoverEdge]);

  const placeRef = useRef(place);

  // The stage: graph coordinates are CSS pixels with (0, 0) at the centre of what's
  // visible above the sheet; the overview fits everything.
  const frameStage = useCallback(() => {
    const sigma = sigmaRef.current;
    const el = stage.current;
    if (!sigma || !el) return;
    const { width: w, height: h } = el.getBoundingClientRect();
    if (!w || !h) return;
    if (!overview) {
      const cy = -insetBottom / 2;
      sigma.setCustomBBox({ x: [-w / 2, w / 2], y: [cy - h / 2, cy + h / 2] });
    } else {
      const xs = scene.nodes.map((n) => n.x);
      const ys = scene.nodes.map((n) => -n.y);
      // Room for the cluster labels above, and for the legend (desktop) or sheet below.
      const pad = 56;
      const below = desktop ? 120 : insetBottom;
      const [x0, x1] = [Math.min(...xs, 0) - pad, Math.max(...xs, 0) + pad];
      const [y0, y1] = [Math.min(...ys, 0) - pad - below, Math.max(...ys, 0) + pad + 24];
      sigma.setCustomBBox({ x: [x0, x1], y: [y0, y1] });
    }
  }, [overview, insetBottom, scene.nodes, desktop]);

  // Sigma, once, before the scene's layout effect below draws into it.
  useLayoutEffect(() => {
    const el = stage.current;
    if (!el) return;
    const graph = new Graph({ type: "undirected", multi: false, allowSelfLoops: false });
    const sigma = new Sigma(graph, el, {
      renderLabels: false,
      renderEdgeLabels: false,
      enableEdgeEvents: false,
      defaultNodeType: "shape",
      defaultEdgeType: "dash",
      nodeProgramClasses: { shape: NodeShapeProgram },
      edgeProgramClasses: { dash: EdgeDashProgram },
      itemSizesReference: "positions",
      zoomToSizeRatioFunction: (ratio) => ratio,
      stagePadding: 0,
      minEdgeThickness: 0.8,
      enableCameraRotation: false,
      minCameraRatio: 0.15,
      maxCameraRatio: 3,
      zIndex: true,
      allowInvalidContainer: true,
    });
    graphRef.current = graph;
    sigmaRef.current = sigma;
    sigma.on("afterRender", () => placeRef.current());
    return () => {
      cancelAnimationFrame(frame.current);
      sigma.kill();
      sigmaRef.current = null;
      graphRef.current = null;
    };
  }, []);

  useEffect(() => {
    placeRef.current = place;
    place();
  }, [place]);

  // Resizes re-frame the stage.
  useEffect(() => {
    const el = stage.current;
    if (!el) return;
    const observer = new ResizeObserver(() => {
      frameStage();
      sigmaRef.current?.refresh();
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, [frameStage]);

  // A pan or a drag drops the mobile sheet to Peek (SCREENS §4.8).
  useEffect(() => {
    const el = stage.current;
    if (!el) return;
    let start: { x: number; y: number } | null = null;
    let told = false;
    const down = (e: PointerEvent) => {
      start = { x: e.clientX, y: e.clientY };
      told = false;
    };
    const move = (e: PointerEvent) => {
      if (!start || told || !e.buttons) return;
      if (Math.hypot(e.clientX - start.x, e.clientY - start.y) > 8) {
        told = true;
        callbacks.current.onPan?.();
      }
    };
    const up = () => (start = null);
    el.addEventListener("pointerdown", down);
    el.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    return () => {
      el.removeEventListener("pointerdown", down);
      el.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
    };
  }, []);

  // The scene: tween from what's drawn to what should be.
  useLayoutEffect(() => {
    const sigma = sigmaRef.current;
    const graph = graphRef.current;
    if (!sigma || !graph) return;
    cancelAnimationFrame(frame.current);
    frameStage();

    const dim = (alpha: number, id: string, adjacent: boolean) =>
      highlight && id !== highlight && !adjacent ? alpha * 0.4 : alpha;
    const near = new Set<string>();
    if (highlight) {
      for (const e of scene.edges) {
        if (e.source === highlight) near.add(e.target);
        if (e.target === highlight) near.add(e.source);
      }
    }
    const nodeTargets = new Map<string, NodeAttrs>();
    for (const node of scene.nodes) {
      const t = nodeTarget(node, palette, node.id === selectedId && !overview);
      t.alpha = dim(t.alpha, node.id, near.has(node.id));
      nodeTargets.set(node.id, t);
    }
    const edgeTargets = new Map<string, EdgeAttrs>();
    for (const edge of scene.edges) {
      const t = edgeTarget(edge, palette, overview);
      const touches = highlight !== null && (edge.source === highlight || edge.target === highlight);
      t.alpha = highlight ? (touches ? 1 : t.alpha * 0.4) : t.alpha;
      edgeTargets.set(edge.id, t);
    }

    const big = scene.nodes.length > 60 || overview;
    const firstPaint = graph.order === 0;
    const removing = graph.nodes().some((id) => !nodeTargets.has(id));
    const adding = scene.nodes.some((n) => !graph.hasNode(n.id));
    const duration = big || firstPaint ? 0 : reducedMotion ? QUICK : removing && !adding ? MOVE : CALM;

    // Starting points: new nodes appear where they'll be (or at the centre), invisible.
    for (const [id, t] of nodeTargets) {
      if (graph.hasNode(id)) continue;
      graph.addNode(id, { ...t, alpha: duration ? 0 : t.alpha });
    }
    for (const edge of scene.edges) {
      if (graph.hasEdge(edge.id)) continue;
      const t = edgeTargets.get(edge.id)!;
      if (!graph.hasNode(edge.source) || !graph.hasNode(edge.target)) continue;
      graph.addUndirectedEdgeWithKey(edge.id, edge.source, edge.target, { ...t, alpha: duration ? 0 : t.alpha });
    }
    const fromNodes = new Map(graph.mapNodes((id, a) => [id, { ...(a as NodeAttrs) }] as const));
    const fromEdges = new Map(graph.mapEdges((id, a) => [id, { ...(a as EdgeAttrs) }] as const));
    const goneNodes = graph.nodes().filter((id) => !nodeTargets.has(id));
    const goneEdges = graph.edges().filter((id) => !edgeTargets.has(id));

    const apply = (t: number) => {
      for (const [id, to] of nodeTargets) {
        const from = fromNodes.get(id)!;
        // Reduced motion: no travel, only the fade.
        const move = reducedMotion ? 1 : t;
        graph.mergeNodeAttributes(id, {
          ...to,
          x: lerp(from.x, to.x, move),
          y: lerp(from.y, to.y, move),
          size: lerp(from.size, to.size, move),
          alpha: lerp(from.alpha, to.alpha, t),
        });
      }
      for (const [id, to] of edgeTargets) {
        if (!graph.hasEdge(id)) continue;
        const from = fromEdges.get(id)!;
        graph.mergeEdgeAttributes(id, { ...to, dash: lerp(from.dash, to.dash, t), alpha: lerp(from.alpha, to.alpha, t) });
      }
      for (const id of goneNodes) graph.setNodeAttribute(id, "alpha", lerp(fromNodes.get(id)!.alpha, 0, t));
      for (const id of goneEdges) graph.setEdgeAttribute(id, "alpha", lerp(fromEdges.get(id)!.alpha, 0, t));
    };
    const finish = () => {
      apply(1);
      for (const id of goneEdges) if (graph.hasEdge(id)) graph.dropEdge(id);
      for (const id of goneNodes) if (graph.hasNode(id)) graph.dropNode(id);
    };

    if (!duration) {
      finish();
      sigma.refresh();
      return;
    }
    const start = performance.now();
    const step = (now: number) => {
      const t = Math.min(1, (now - start) / duration);
      if (t >= 1) {
        finish();
        return;
      }
      apply(ease(t));
      frame.current = requestAnimationFrame(step);
    };
    frame.current = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame.current);
  }, [scene, palette, selectedId, highlight, overview, reducedMotion, frameStage]);

  // Re-centring brings the camera home (panned or zoomed away), as calmly as the nodes move.
  useEffect(() => {
    const camera = sigmaRef.current?.getCamera();
    if (!camera) return;
    if (reducedMotion) camera.setState({ x: 0.5, y: 0.5, ratio: 1, angle: 0 });
    else void camera.animatedReset({ duration: CALM });
  }, [scene.centerId, scene.mode, reducedMotion]);

  // Keyboard (SCREENS §4.6).
  const focusAt = (index: number) => {
    const node = ordered[(index + ordered.length) % ordered.length];
    if (!node) return;
    setFocusedId(node.id);
    buttons.current.get(node.id)?.focus();
  };
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const node = ordered[focusIndex];
    const key = event.key;
    if (key === "ArrowRight" || key === "ArrowDown") focusAt(focusIndex + 1);
    else if (key === "ArrowLeft" || key === "ArrowUp") focusAt(focusIndex - 1);
    else if (key === "Home") focusAt(0);
    else if (key === "End") focusAt(ordered.length - 1);
    else if (key === "o" && node && node.id !== MORE_ID) callbacks.current.onOpen(node.id);
    else if (key === "k" && node?.edgeId) callbacks.current.onKeep(node.edgeId);
    else if (key === "d" && node?.edgeId) callbacks.current.onDismiss(node.edgeId);
    else if (key === "Escape") callbacks.current.onEscape?.();
    else return;
    event.preventDefault();
  };
  const closeCard = () => setHoverEdge(null);

  return (
    <div className="relative h-full w-full overflow-hidden" data-overview={overview || undefined} data-zoomed={zoomed || undefined}>
      <div ref={stage} className="absolute inset-0" aria-hidden="true" />
      <div
        ref={layer}
        role="group"
        aria-label={overview ? "Everything in your brain" : "Graph around the selected note"}
        className="graph-layer pointer-events-none absolute inset-0"
        onKeyDown={onKeyDown}
      >
        {scene.clusters
          .filter((c) => c.label)
          .map((c) => (
            <ClusterLabel key={c.id} cluster={c} sigma={sigmaRef} />
          ))}
        {suggestedLines.map((edge) => (
          <div
            key={edge.id}
            ref={(el) => {
              if (el) lines.current.set(edge.id, el);
              else lines.current.delete(edge.id);
            }}
            aria-hidden="true"
            className="pointer-events-auto absolute left-0 top-0 h-6 cursor-pointer"
            onClick={() => callbacks.current.onSuggestion?.(edge.edgeId)}
            onMouseEnter={() => {
              if (!desktop) return;
              setHoverEdge(edge.edgeId);
              setHighlight(edge.source === scene.centerId ? edge.target : edge.source);
            }}
            onMouseLeave={() => setHighlight(null)}
          />
        ))}
        {ordered.map((node, i) => {
          const selected = node.id === selectedId && !overview;
          return (
            <button
              key={node.id}
              type="button"
              ref={(el) => {
                if (el) buttons.current.set(node.id, el);
                else buttons.current.delete(node.id);
              }}
              tabIndex={i === focusIndex ? 0 : -1}
              aria-label={nodeLabel(node)}
              aria-pressed={node.id === MORE_ID ? undefined : selected}
              aria-expanded={node.id === MORE_ID ? Boolean(props.expanded) : undefined}
              aria-description={node.role === "suggested" ? "Suggested link" : undefined}
              data-role={node.role}
              className={`graph-node pointer-events-auto absolute left-0 top-0 rounded-full ${desktop ? "graph-node-desktop" : ""}`}
              style={{ zIndex: node.role === "second" ? 1 : selected ? 3 : 2 }}
              onFocus={() => {
                setFocusedId(node.id);
                if (desktop) {
                  setHighlight(node.id === MORE_ID ? null : node.id);
                  if (node.edgeId) setHoverEdge(node.edgeId);
                }
              }}
              onBlur={() => setHighlight(null)}
              onMouseEnter={() => desktop && setHighlight(node.id === MORE_ID ? null : node.id)}
              onMouseLeave={() => desktop && setHighlight(null)}
              onClick={() => {
                if (node.id === MORE_ID) callbacks.current.onExpand();
                else if (selected) callbacks.current.onOpen(node.id);
                else if (node.edgeId && !desktop) callbacks.current.onSuggestion?.(node.edgeId);
                else callbacks.current.onSelect(node.id);
              }}
            >
              {node.text !== null && (
                <span className={`graph-label ${selected ? "graph-label-selected" : ""}`}>
                  <span className="graph-label-text">{node.text}</span>
                  {node.suffix && <span className="graph-label-suffix"> · {node.suffix}</span>}
                </span>
              )}
            </button>
          );
        })}
        {desktop && hoverEdge && props.renderCard && (
          <div
            ref={cardRef}
            className="pointer-events-auto absolute left-0 top-0 z-10 w-[260px] rounded-l bg-surface-solid shadow-e1"
            onMouseLeave={closeCard}
          >
            {props.renderCard(hoverEdge, closeCard)}
          </div>
        )}
      </div>
    </div>
  );
}

function ClusterLabel({ cluster, sigma }: { cluster: Scene["clusters"][number]; sigma: React.RefObject<Sigma | null> }) {
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const s = sigma.current;
    if (!s) return;
    const update = () => {
      const p = s.graphToViewport({ x: cluster.x, y: -(cluster.y - cluster.r) });
      if (ref.current) ref.current.style.transform = `translate3d(${p.x}px, ${p.y}px, 0) translate(-50%, -100%)`;
    };
    update();
    s.on("afterRender", update);
    return () => {
      s.off("afterRender", update);
    };
  }, [cluster, sigma]);
  return (
    <span ref={ref} className="type-caption absolute left-0 top-0 whitespace-nowrap rounded-s bg-paper px-1.5">
      {cluster.label}
    </span>
  );
}
