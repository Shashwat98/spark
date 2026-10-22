/**
 * Row types for synced data, from the API's generated types (CLAUDE.md: never hand-write
 * API types; regenerate with `just api-types`). Rows on the device have the same shape.
 */

import type { components } from "./api-types";

type Schemas = components["schemas"];

export type Area = Schemas["AreaOut"];
export type Tracker = Schemas["TrackerOut"];
export type Metric = Schemas["MetricOut"];
export type Task = Schemas["TaskOut"];
export type Event = Schemas["EventOut"];
export type Node = Schemas["NodeOut"];

export type MetricType = Schemas["MetricCreate"]["type"];
export type Cadence = NonNullable<Schemas["TrackerCreate"]["cadence"]>;
