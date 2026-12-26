/**
 * Routes (TanStack Router, D-047). Code-based: the tree is small and explicit.
 * The dev `?state=` switch is validated on the root route and kept across navigation.
 */

import {
  createRootRoute,
  createRoute,
  createRouter,
  lazyRouteComponent,
  retainSearchParams,
} from "@tanstack/react-router";

import { LoginPage } from "../features/auth/LoginPage";
import { BrainPage } from "../features/brain/BrainPage";
import { validateBrainSearch } from "../features/brain/state";
import { CalendarPage } from "../features/calendar/CalendarPage";
import { validateCalendarSearch } from "../features/calendar/search";
import { EntryPage, JournalPage } from "../features/journal/JournalPage";
import { validateEntrySearch } from "../features/journal/search";
import { AdjustPage } from "../features/goals/AdjustPage";
import { GoalGuidePage } from "../features/goals/GoalGuide";
import { validateGuideSearch } from "../features/goals/guide";
import { GoalPlanPage } from "../features/goals/GoalPlanPage";
import { GoalsPage } from "../features/goals/GoalsPage";
import { ReviewPage } from "../features/later/ComingLater";
import { MorePage } from "../features/more/MorePage";
import { NotePage } from "../features/note/NotePage";
import { ResearchPage } from "../features/research/ResearchPage";
import { validateNoteSearch } from "../features/note/search";
import { SettingsPage } from "../features/settings/SettingsPage";
import { SuggestionStatsPage } from "../features/settings/SuggestionStatsPage";
import { HistoryPage } from "../features/history/HistoryPage";
import { validateHistorySearch } from "../features/history/search";
import { validateTodaySearch } from "../features/today/search";
import { TodayPage } from "../features/today/TodayPage";
import { SketchPage } from "../features/track/Sketch";
import { TrackPage } from "../features/track/TrackPage";
import { AppShell } from "./AppShell";
import { type RootSearch, validateRootSearch } from "./devState";

const rootRoute = createRootRoute({
  validateSearch: (search: Record<string, unknown>): RootSearch => validateRootSearch(search),
  search: { middlewares: [retainSearchParams(["state"])] },
  component: AppShell,
});

const parent = () => rootRoute;

const routeTree = rootRoute.addChildren([
  createRoute({ getParentRoute: parent, path: "/", validateSearch: validateTodaySearch, component: TodayPage }),
  createRoute({
    getParentRoute: parent,
    path: "/calendar",
    validateSearch: validateCalendarSearch,
    component: CalendarPage,
  }),
  createRoute({ getParentRoute: parent, path: "/track", component: TrackPage }),
  createRoute({ getParentRoute: parent, path: "/track/sketch", component: SketchPage }),
  createRoute({
    getParentRoute: parent,
    path: "/history/$metricId",
    validateSearch: validateHistorySearch,
    component: HistoryPage,
  }),
  createRoute({ getParentRoute: parent, path: "/brain", validateSearch: validateBrainSearch, component: BrainPage }),
  createRoute({ getParentRoute: parent, path: "/brain/research", component: ResearchPage }),
  createRoute({
    getParentRoute: parent,
    path: "/note/$noteId",
    validateSearch: validateNoteSearch,
    component: NotePage,
  }),
  createRoute({ getParentRoute: parent, path: "/journal", component: JournalPage }),
  createRoute({
    getParentRoute: parent,
    path: "/journal/$entryId",
    validateSearch: validateEntrySearch,
    component: EntryPage,
  }),
  createRoute({ getParentRoute: parent, path: "/more", component: MorePage }),
  createRoute({ getParentRoute: parent, path: "/goals", component: GoalsPage }),
  createRoute({ getParentRoute: parent, path: "/goals/$goalId", component: GoalPlanPage }),
  createRoute({
    getParentRoute: parent,
    path: "/goals/$goalId/guide",
    validateSearch: validateGuideSearch,
    component: GoalGuidePage,
  }),
  createRoute({ getParentRoute: parent, path: "/goals/$goalId/adjust", component: AdjustPage }),
  createRoute({ getParentRoute: parent, path: "/review", component: ReviewPage }),
  createRoute({ getParentRoute: parent, path: "/settings", component: SettingsPage }),
  createRoute({ getParentRoute: parent, path: "/settings/suggestions", component: SuggestionStatsPage }),
  createRoute({ getParentRoute: parent, path: "/login", component: LoginPage }),
  // Dev-only reference page; the route still exists in production but shows nothing.
  createRoute({
    getParentRoute: parent,
    path: "/styleguide",
    component: import.meta.env.DEV
      ? lazyRouteComponent(() => import("../features/styleguide/Styleguide"))
      : () => null,
  }),
]);

export const router = createRouter({
  routeTree,
  defaultPreload: "intent",
  scrollRestoration: true,
});

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}
