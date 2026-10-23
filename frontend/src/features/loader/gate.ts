/**
 * When the loader shows (D-035, D-058, SCREENS.md §1, design-system §6):
 * - on a cold start, at once (`showNow`), held until 8 s after its first frame appeared
 *   (D-058; the first frame is painted by index.html before the app loads);
 * - for any other wait, only if it's still going after ~400 ms, then at least ~2.5 s, so
 *   the quote can be read and it doesn't flash;
 * - a tap dismisses it at once, and it never comes back for that same wait.
 */

export const SHOW_AFTER_MS = 400;
export const MIN_VISIBLE_MS = 2_500;

export interface Clock {
  now: () => number;
  setTimeout: (fn: () => void, ms: number) => unknown;
  clearTimeout: (handle: unknown) => void;
}

const realClock: Clock = {
  now: () => performance.now(),
  setTimeout: (fn, ms) => setTimeout(fn, ms),
  clearTimeout: (handle) => clearTimeout(handle as ReturnType<typeof setTimeout>),
};

export class LoadingGate {
  private visible = false;
  private finished = false;
  private shownAt = 0;
  private timer: unknown = null;

  constructor(
    private readonly onChange: (visible: boolean) => void,
    private readonly clock: Clock = realClock,
    private readonly minVisibleMs: number = MIN_VISIBLE_MS,
  ) {}

  /** A wait that shows the loader straight away: a cold start. `shownAt` is when its first
   * frame appeared (clock time), so the hold counts from there. Doesn't call onChange: the
   * caller renders it visible from the start. */
  showNow(shownAt: number = this.clock.now()): void {
    this.visible = true;
    this.shownAt = shownAt;
  }

  /** A wait has begun (e.g. cold start). */
  start(): void {
    this.timer = this.clock.setTimeout(() => {
      this.timer = null;
      if (this.finished) return;
      this.visible = true;
      this.shownAt = this.clock.now();
      this.onChange(true);
    }, SHOW_AFTER_MS);
  }

  /** What we were waiting for is ready. */
  ready(): void {
    if (this.finished) return;
    this.finished = true;
    if (!this.visible) {
      this.cancel();
      return;
    }
    const left = this.shownAt + this.minVisibleMs - this.clock.now();
    if (left <= 0) this.hide();
    else this.timer = this.clock.setTimeout(() => this.hide(), left);
  }

  /** Tap anywhere: hide now, and don't show again for this wait. */
  dismiss(): void {
    this.finished = true;
    this.cancel();
    if (this.visible) this.hide();
  }

  /** Stop all timers without telling anyone (the owner is going away). */
  dispose(): void {
    this.finished = true;
    this.cancel();
  }

  isVisible(): boolean {
    return this.visible;
  }

  private hide(): void {
    this.cancel();
    this.visible = false;
    this.onChange(false);
  }

  private cancel(): void {
    if (this.timer !== null) this.clock.clearTimeout(this.timer);
    this.timer = null;
  }
}
