/**
 * Sigma programs for the Brain graph (P2-15, D-065; no `@sigma/*` add-ons).
 *
 * - `NodeShapeProgram` draws the six node shapes of design-system.md §7 as outlines filled
 *   with the paper colour (so links stop at the edge), from one quad per node. The shapes
 *   are the 24-unit icons of `NodeShape.tsx`, drawn as distance fields: idea a circle,
 *   note a rounded square, paper a folded-corner square, topic a small planet, goal a
 *   diamond, journal a circle with a centre dot. A suggested node's outline is dashed; the
 *   selected node gets an outer ring (SCREENS §4.4).
 * - `EdgeDashProgram` draws links as antialiased lines with a dash that can close: `dash`
 *   1 is a suggested link (5 on, 5 off), 0 a solid one, and Keep animates it between
 *   (SCREENS §4.5–4.6).
 *
 * Both write premultiplied colour (sigma blends with ONE, ONE_MINUS_SRC_ALPHA).
 */

import { EdgeProgram, NodeProgram, type ProgramInfo } from "sigma/rendering";
import type { EdgeDisplayData, NodeDisplayData, RenderParams } from "sigma/types";
import { floatColor } from "sigma/utils";

/** Shape index per node type; anything else is drawn as a note. */
export const SHAPES: Record<string, number> = {
  idea: 0,
  note: 1,
  person: 1,
  source: 2,
  topic: 3,
  goal: 4,
  milestone: 4, // a goal's milestone wears its diamond (P3-07)
  journal_entry: 5,
};

/** The node attributes these programs read, beyond sigma's own. */
export interface ShapeAttributes {
  shape: number;
  fill: string;
  /** 1: the outline is dashed (a suggestion). */
  dashed: number;
  /** 1: the selected node's outer ring. */
  ring: number;
  /** 0–1, multiplies every colour (fades). */
  alpha: number;
}

export interface DashAttributes {
  /** 0 solid … 1 dashed. */
  dash: number;
  alpha: number;
}

// The quad reaches 1.5 radii out, room for the ring (64 / 48 of the shape) and the stroke.
const EXTENT = 1.5;

const NODE_VERTEX = /* glsl */ `
attribute vec4 a_id;
attribute vec4 a_color;
attribute vec4 a_fill;
attribute vec2 a_position;
attribute float a_size;
attribute float a_shape;
attribute float a_dashed;
attribute float a_ring;
attribute vec2 a_corner;

uniform mat3 u_matrix;
uniform float u_sizeRatio;
uniform float u_correctionRatio;
uniform float u_pixelRatio;
uniform vec2 u_dimensions;

varying vec4 v_color;
varying vec4 v_fill;
varying vec2 v_p;
varying float v_unit;
varying float v_shape;
varying float v_dashed;
varying float v_ring;

const float bias = 255.0 / 254.0;
const float EXTENT = ${EXTENT.toFixed(2)};

void main() {
  vec2 offset = a_corner * EXTENT * a_size * u_correctionRatio / u_sizeRatio * 2.0;
  vec2 center = (u_matrix * vec3(a_position, 1)).xy;
  gl_Position = vec4((u_matrix * vec3(a_position + offset, 1)).xy, 0, 1);

  // The 24-unit icon grid, y down; the shape's radius is 8 units.
  v_p = vec2(12.0 + a_corner.x * EXTENT * 8.0, 12.0 - a_corner.y * EXTENT * 8.0);
  // Device pixels per grid unit, measured on screen so zooming keeps the stroke crisp.
  float radius = length((gl_Position.xy - center) * u_dimensions * 0.5) / (EXTENT * 1.41421356);
  v_unit = radius * u_pixelRatio / 8.0;
  v_shape = a_shape;
  v_dashed = a_dashed;
  v_ring = a_ring;

  #ifdef PICKING_MODE
  v_color = a_id;
  #else
  v_color = a_color;
  #endif
  v_color.a *= bias;
  v_fill = a_fill;
}
`;

const NODE_FRAGMENT = /* glsl */ `
precision highp float;

varying vec4 v_color;
varying vec4 v_fill;
varying vec2 v_p;
varying float v_unit;
varying float v_shape;
varying float v_dashed;
varying float v_ring;

uniform float u_pixelRatio;

float seg(vec2 p, vec2 a, vec2 b) {
  vec2 pa = p - a;
  vec2 ba = b - a;
  return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0));
}

void main(void) {
  vec2 g = v_p;
  vec2 q = g - vec2(12.0);
  float aa = 1.0 / v_unit;                     // one device pixel, in grid units
  float half_w = 0.75 * u_pixelRatio / v_unit; // a 1.5 px stroke
  float edge;
  float d;                                     // signed distance to the outline, < 0 inside
  float dot_d = 1e3;
  int s = int(v_shape + 0.5);

  if (s == 1) {
    vec2 k = abs(q) - vec2(4.0);
    d = length(max(k, 0.0)) + min(max(k.x, k.y), 0.0) - 3.5;
    edge = abs(d);
  } else if (s == 2) {
    edge = min(
      min(seg(g, vec2(5.0, 4.0), vec2(15.0, 4.0)), seg(g, vec2(15.0, 4.0), vec2(19.0, 8.0))),
      min(seg(g, vec2(19.0, 8.0), vec2(19.0, 20.0)),
        min(seg(g, vec2(19.0, 20.0), vec2(5.0, 20.0)), seg(g, vec2(5.0, 20.0), vec2(5.0, 4.0)))));
    edge = min(edge, min(seg(g, vec2(15.0, 4.0), vec2(15.0, 8.0)), seg(g, vec2(15.0, 8.0), vec2(19.0, 8.0))));
    bool inside = g.x > 5.0 && g.x < 19.0 && g.y > 4.0 && g.y < 20.0 && g.x - g.y < 11.0;
    d = inside ? -edge : edge;
  } else if (s == 3) {
    d = length(q) - 8.0;
    float arc = abs(length(g - vec2(12.0, 30.27)) - 17.42);
    edge = min(abs(d), (g.x > 4.6 && g.x < 19.4) ? arc : 1e3);
  } else if (s == 4) {
    d = (abs(q.x) + abs(q.y) - 8.5) * 0.7071;
    edge = abs(d);
  } else {
    d = length(q) - 8.0;
    edge = abs(d);
    if (s == 5) dot_d = length(q) - 1.7;
  }

  #ifdef PICKING_MODE
  gl_FragColor = (d < half_w) ? v_color : vec4(0.0);
  #else
  float stroke = 1.0 - smoothstep(half_w - aa * 0.5, half_w + aa * 0.5, edge);
  stroke = max(stroke, 1.0 - smoothstep(-aa * 0.5, aa * 0.5, dot_d));
  if (v_dashed > 0.5) {
    // 4.5 px on, 4.5 px off along the outline, by angle around the centre.
    float along = (atan(q.y, q.x) + 3.14159265) * 8.0 * v_unit / u_pixelRatio;
    if (mod(along, 9.0) > 4.5) stroke = 0.0;
  }
  float inside = 1.0 - smoothstep(-aa * 0.5, aa * 0.5, d);
  float ring = 0.0;
  if (v_ring > 0.5) {
    float rw = 0.5 * u_pixelRatio / v_unit;
    ring = 0.5 * (1.0 - smoothstep(rw - aa * 0.5, rw + aa * 0.5, abs(length(q) - 10.67)));
  }
  // Paper inside, the outline over it, then the ring; premultiplied.
  vec4 fill = vec4(v_fill.rgb, 1.0) * inside * v_fill.a;
  vec4 line = vec4(v_color.rgb, 1.0) * v_color.a * max(stroke, ring);
  gl_FragColor = line + fill * (1.0 - line.a);
  #endif
}
`;

const { UNSIGNED_BYTE, FLOAT, TRIANGLES } = WebGLRenderingContext;
const NODE_UNIFORMS = ["u_matrix", "u_sizeRatio", "u_correctionRatio", "u_pixelRatio", "u_dimensions"] as const;

/** Applies a 0–1 fade to a colour string's alpha (sigma packs colours as floats). */
function faded(color: string, alpha: number): number {
  const packed = floatColor(color);
  if (alpha >= 1) return packed;
  const bytes = new Uint8Array(new Float32Array([packed]).buffer);
  bytes[3] = Math.round(bytes[3]! * Math.max(0, alpha));
  return new Float32Array(bytes.buffer)[0]!;
}

export class NodeShapeProgram extends NodeProgram<(typeof NODE_UNIFORMS)[number]> {
  getDefinition() {
    return {
      VERTICES: 6,
      VERTEX_SHADER_SOURCE: NODE_VERTEX,
      FRAGMENT_SHADER_SOURCE: NODE_FRAGMENT,
      METHOD: TRIANGLES,
      UNIFORMS: NODE_UNIFORMS,
      ATTRIBUTES: [
        { name: "a_position", size: 2, type: FLOAT },
        { name: "a_size", size: 1, type: FLOAT },
        { name: "a_color", size: 4, type: UNSIGNED_BYTE, normalized: true },
        { name: "a_fill", size: 4, type: UNSIGNED_BYTE, normalized: true },
        { name: "a_shape", size: 1, type: FLOAT },
        { name: "a_dashed", size: 1, type: FLOAT },
        { name: "a_ring", size: 1, type: FLOAT },
        { name: "a_id", size: 4, type: UNSIGNED_BYTE, normalized: true },
      ],
      CONSTANT_ATTRIBUTES: [{ name: "a_corner", size: 2, type: FLOAT }],
      CONSTANT_DATA: [
        [-1, -1],
        [1, -1],
        [1, 1],
        [-1, -1],
        [1, 1],
        [-1, 1],
      ],
    };
  }

  processVisibleItem(nodeIndex: number, start: number, data: NodeDisplayData): void {
    const d = data as NodeDisplayData & Partial<ShapeAttributes>;
    const alpha = d.alpha ?? 1;
    const array = this.array;
    array[start++] = d.x;
    array[start++] = d.y;
    array[start++] = d.size;
    array[start++] = faded(d.color, alpha);
    array[start++] = faded(d.fill ?? "#00000000", alpha);
    array[start++] = d.shape ?? 1;
    array[start++] = d.dashed ?? 0;
    array[start++] = d.ring ?? 0;
    array[start] = nodeIndex;
  }

  setUniforms(params: RenderParams, { gl, uniformLocations }: ProgramInfo): void {
    gl.uniformMatrix3fv(uniformLocations.u_matrix!, false, params.matrix);
    gl.uniform1f(uniformLocations.u_sizeRatio!, params.sizeRatio);
    gl.uniform1f(uniformLocations.u_correctionRatio!, params.correctionRatio);
    gl.uniform1f(uniformLocations.u_pixelRatio!, params.pixelRatio);
    gl.uniform2f(uniformLocations.u_dimensions!, params.width, params.height);
  }
}

const EDGE_VERTEX = /* glsl */ `
attribute vec4 a_id;
attribute vec4 a_color;
attribute vec2 a_normal;
attribute float a_normalCoef;
attribute vec2 a_positionStart;
attribute vec2 a_positionEnd;
attribute float a_positionCoef;
attribute float a_dash;

uniform mat3 u_matrix;
uniform float u_sizeRatio;
uniform float u_zoomRatio;
uniform float u_pixelRatio;
uniform float u_correctionRatio;
uniform float u_minEdgeThickness;
uniform float u_feather;
uniform vec2 u_dimensions;

varying vec4 v_color;
varying vec2 v_normal;
varying float v_thickness;
varying float v_feather;
varying float v_along;
varying float v_dash;

const float bias = 255.0 / 254.0;

void main() {
  vec2 normal = a_normal * a_normalCoef;
  vec2 position = a_positionStart * (1.0 - a_positionCoef) + a_positionEnd * a_positionCoef;
  float normalLength = length(normal);
  vec2 unitNormal = normal / normalLength;
  float pixelsThickness = max(normalLength, u_minEdgeThickness * u_sizeRatio);
  float webGLThickness = pixelsThickness * u_correctionRatio / u_sizeRatio;
  gl_Position = vec4((u_matrix * vec3(position + unitNormal * webGLThickness, 1)).xy, 0, 1);

  v_thickness = webGLThickness / u_zoomRatio;
  v_normal = unitNormal;
  v_feather = u_feather * u_correctionRatio / u_zoomRatio / u_pixelRatio * 2.0;

  // How far along the line this vertex is, in CSS pixels, for the dash.
  vec2 s = (u_matrix * vec3(a_positionStart, 1)).xy;
  vec2 e = (u_matrix * vec3(a_positionEnd, 1)).xy;
  v_along = a_positionCoef * length((e - s) * u_dimensions * 0.5);
  v_dash = a_dash;

  #ifdef PICKING_MODE
  v_color = a_id;
  #else
  v_color = a_color;
  #endif
  v_color.a *= bias;
}
`;

const EDGE_FRAGMENT = /* glsl */ `
precision mediump float;

varying vec4 v_color;
varying vec2 v_normal;
varying float v_thickness;
varying float v_feather;
varying float v_along;
varying float v_dash;

void main(void) {
  #ifdef PICKING_MODE
  gl_FragColor = v_color;
  #else
  float dist = length(v_normal) * v_thickness;
  float a = 1.0 - smoothstep(v_thickness - v_feather, v_thickness, dist);
  if (v_dash > 0.001 && mod(v_along, 10.0) > 10.0 * (1.0 - 0.5 * v_dash)) a = 0.0;
  gl_FragColor = vec4(v_color.rgb, 1.0) * v_color.a * a;
  #endif
}
`;

/** The width the antialiasing takes from a line (sigma's antiAliasingFeather). */
export const FEATHER = 1;

const EDGE_UNIFORMS = [
  "u_matrix",
  "u_zoomRatio",
  "u_sizeRatio",
  "u_correctionRatio",
  "u_pixelRatio",
  "u_feather",
  "u_minEdgeThickness",
  "u_dimensions",
] as const;

export class EdgeDashProgram extends EdgeProgram<(typeof EDGE_UNIFORMS)[number]> {
  getDefinition() {
    return {
      VERTICES: 6,
      VERTEX_SHADER_SOURCE: EDGE_VERTEX,
      FRAGMENT_SHADER_SOURCE: EDGE_FRAGMENT,
      METHOD: TRIANGLES,
      UNIFORMS: EDGE_UNIFORMS,
      ATTRIBUTES: [
        { name: "a_positionStart", size: 2, type: FLOAT },
        { name: "a_positionEnd", size: 2, type: FLOAT },
        { name: "a_normal", size: 2, type: FLOAT },
        { name: "a_color", size: 4, type: UNSIGNED_BYTE, normalized: true },
        { name: "a_dash", size: 1, type: FLOAT },
        { name: "a_id", size: 4, type: UNSIGNED_BYTE, normalized: true },
      ],
      CONSTANT_ATTRIBUTES: [
        { name: "a_positionCoef", size: 1, type: FLOAT },
        { name: "a_normalCoef", size: 1, type: FLOAT },
      ],
      CONSTANT_DATA: [
        [0, 1],
        [0, -1],
        [1, 1],
        [1, 1],
        [0, -1],
        [1, -1],
      ],
    };
  }

  processVisibleItem(
    edgeIndex: number,
    start: number,
    source: NodeDisplayData,
    target: NodeDisplayData,
    data: EdgeDisplayData,
  ): void {
    const d = data as EdgeDisplayData & Partial<DashAttributes>;
    // The antialiasing feather eats about a pixel, so the line's core is drawn that much wider.
    const thickness = (d.size || 1) + FEATHER;
    const dx = target.x - source.x;
    const dy = target.y - source.y;
    const len = Math.hypot(dx, dy);
    const [n1, n2] = len ? [(-dy / len) * thickness, (dx / len) * thickness] : [0, 0];
    const array = this.array;
    array[start++] = source.x;
    array[start++] = source.y;
    array[start++] = target.x;
    array[start++] = target.y;
    array[start++] = n1;
    array[start++] = n2;
    array[start++] = faded(d.color, d.alpha ?? 1);
    array[start++] = d.dash ?? 0;
    array[start] = edgeIndex;
  }

  setUniforms(params: RenderParams, { gl, uniformLocations }: ProgramInfo): void {
    gl.uniformMatrix3fv(uniformLocations.u_matrix!, false, params.matrix);
    gl.uniform1f(uniformLocations.u_zoomRatio!, params.zoomRatio);
    gl.uniform1f(uniformLocations.u_sizeRatio!, params.sizeRatio);
    gl.uniform1f(uniformLocations.u_correctionRatio!, params.correctionRatio);
    gl.uniform1f(uniformLocations.u_pixelRatio!, params.pixelRatio);
    gl.uniform1f(uniformLocations.u_feather!, params.antiAliasingFeather);
    gl.uniform1f(uniformLocations.u_minEdgeThickness!, params.minEdgeThickness);
    gl.uniform2f(uniformLocations.u_dimensions!, params.width, params.height);
  }
}
