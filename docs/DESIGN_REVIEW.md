# Design Review: decisions to confirm and conflicts to resolve

Folded in from the Claude Design handoff (Direction D · Small Planet). The three design docs in the repo root are the source of truth for the UI:

1. `SCREENS.md` and `design-system.md` (behaviour and exact tokens)
2. `DESIGN.md` (direction and rules)
3. Claude Design canvas mockups (reference only; the specs win where they differ)
4. Guessing: never. Ask instead.

Tick each item once confirmed or changed. Items marked **Phase 1** or **Phase 2** block a ticket in that phase; the rest can wait until their phase starts. The Phase 2 defaults were confirmed on 2026-10-23 (D-066); C4 (unconfirmed memories) waits for Phase 4.

---

## A. Defaults chosen in the design chat (marked "Decision" in SCREENS.md)

- [x] **Journal always dark** (setting, on by default). **Phase 2.** *No concern.* It overrides the system theme for the journal only.
  → **Confirmed (D-066).**
- [x] **Think with me hidden while offline; Distill can be queued offline.** **Phase 2.** *Fine, with one implementation change:* see conflict C5.
  → **Confirmed (D-066),** with C5's synced `distill_requested` event.
- [x] **Tracker sketch shows inline progress** instead of the full loader. **Phase 2.** *No concern.* Matches the non-blocking AI rule.
  → **Confirmed (D-066).**
- [x] **Max 6 tracker panels on Today.** **Phase 1.** Needs a rule for the 7th and beyond. Proposal: you pin up to 6 to Today; the rest are one tap away under "More trackers". Check whether SCREENS.md already defines this.
  → **Decided (D-026):** no pin flag. Today shows trackers due today in builder order; first 6 as panels, the rest and "whenever" trackers under "Log more".
- [x] **50 MB PDF limit.** *Concern:* a large text PDF (hundreds of pages) means hundreds or thousands of chunks, so the summarise step can take hours on your GPU. That's acceptable since slow is fine, but large PDFs should run at the lowest queue priority, with progress visible ("Reading page 120 of 400"). Offline on the phone, a 50 MB file also sits in browser storage until sync.
  → **Phase 2. Confirmed (D-066):** 50 MB limit, lowest queue priority, page progress; offline the file waits on the phone.
- [x] **Max 12 labelled graph nodes.** **Phase 2.** *No concern.*
  → **Confirmed (D-066):** 12 labelled 1-hop nodes, then "+n more"; at most 16 faint 2-hop nodes.
- [x] **No push notifications for research matches.** **Phase 2.** *No concern.* Matches the calm tone; matches surface on Brain and in the weekly review.
  → **Confirmed (D-066).**
- [x] **Tapping an unresolved `[[link]]` creates an empty note and opens it in Edit** (SCREENS §6). **Phase 2.**
  → **Confirmed (D-066).**
- [ ] **Weekly review answers saved as a journal entry.** *Fine.* Stored as a `journal_entry` linked to the week's `review` node (which holds the stats). The answers are therefore private by default.
- [ ] **Goal guide caps the companion at 6 questions.** *No concern.*
  → **Phase 3 default (D-098f):** stands unless the owner changes it with the Phase 3 plan.
- [ ] **Unconfirmed memories influence suggestions only lightly.** **Recommend changing.** See conflict C4.
- [ ] **Retired memories never return unless restored.** *No concern.*
- [ ] **A tapped monthly-report question opens a journal entry.** *No concern.*
- [ ] **Finishing a goal shows a still drawing of the boulder on the summit** (the one exception to the treadmill). *No concern.* It's also the natural counterweight to a loader that never arrives.
  → **Phase 3 default (D-098f):** stands unless the owner changes it with the Phase 3 plan.

## B. Conflicts with earlier plans

**C1 · Design priority ≠ build order.** The design's Priority 1 includes the Brain graph, but the roadmap builds the brain in Phase 2. Tracker builder and Metric history are design Priority 2, but Phase 1 needs them.
→ **Resolution:** build order follows the roadmap phases; within each phase, build from the designs. See `PHASE_1_PLAN.md` and the screen-to-phase table in `ROADMAP.md`.

**C2 · Quick capture in Phase 1 needs nodes earlier.** Capturing a thought or link offline means writing `nodes` from the phone in Phase 1. Processing (chunking, embedding, linking) waits for Phase 2.
→ **Resolution:** Phase 1 stores thought and link captures as unprocessed nodes (`metadata.processed = false`). The upside is that no idea is lost while Phase 1 runs. **PDF capture waits for Phase 2**, because file storage doesn't exist yet (added to `DATA_MODEL.md` as `attachments`).

**C3 · Today's companion note in Phase 1, with no LLM.** **Phase 1.** Today shows a companion note, but Phase 1 has no LLM.
→ **Proposal:** in Phase 1, the note comes from simple templates over computed stats ("3 days of guitar this week."); the LLM writes it from Phase 2. Alternative: hide the note until Phase 2. Pick one.
→ **Decided (D-034):** neither. Phase 1 uses the canned non-numeric lines from SCREENS §2.2, plus "Welcome back" after 3+ days away.

**C4 · Unconfirmed memories vs the confirmed-only rule.** The architecture says only confirmed companion facts reach the LLM. The design default lets unconfirmed ones influence suggestions lightly.
→ **Recommendation: keep confirmed-only.** Unconfirmed facts are the model's own guesses about you. Letting them steer suggestions creates a loop where the model's guesses shape what you see, which then looks like evidence for the guesses. If you want some effect, the narrowest safe version is: unconfirmed facts may reorder suggestions but are never stated in conversation or reports. Decide which.

**C5 · Queuing Distill offline vs server-only jobs.** The job queue lives only on the laptop; the phone syncs table rows, not jobs.
→ **Resolution:** a queued Distill is a synced event (`kind = 'distill_requested'`); when it arrives, the server enqueues the job. Same pattern for any "do this when the laptop is back" action.

**C6 · Scale metrics vs moon phases.** **Phase 1.** The data model allowed scales with any min/max; the design draws scales as five moon phases.
→ **Resolution:** the scale type is fixed at 1–5 (which the product spec already said), with optional labels. Anything else uses the number type. `DATA_MODEL.md` updated.

**C7 · The loader concept changed.** The brief described push up, pause, walk down; the design is a treadmill where he never arrives. This was your confirmed choice, so the brief's version is superseded (recorded in `DECISIONS.md`). The summit drawing on goal completion keeps a moment of arrival in the app.

**C8 · Loader animation technique.** `DESIGN_WORKFLOW.md` suggested animating the SVG path with CSS; the design spec says to interpolate the leg keyframes in JS with `requestAnimationFrame` because CSS path animation is unreliable in Safari.
→ **Resolution:** the design spec wins (it also keeps iOS open later). `DESIGN_WORKFLOW.md` updated.

**C9 · The plain "N" shortcut.** **Phase 1.** As a fallback for Cmd/Ctrl+N, plain "N" must fire only when focus isn't in a text field, the editor or the quick-log box. Otherwise typing "n" opens capture. Confirm that's the intended behaviour.
→ **Confirmed (D-036).**

**C10 · "Still open" and recurring tasks.** **Phase 1.** Earlier unfinished one-off tasks show under "Still open". If missed occurrences of recurring tasks also carried over, a Mon/Wed/Fri task missed for two weeks would show six times.
→ **Proposal:** only one-off tasks carry into "Still open"; a recurring task simply appears on its next day. Confirm.
→ **Confirmed (D-029).**

**C11 · Greeting name.** "Shash" goes in a `display_name` setting (default "Shash") rather than hard-coded. Same behaviour, nothing to decide.

## C. Gaps and next steps from the handoff

- [x] **Phase 3 (P3-14, D-109): the calendar grid has no design.** The owner asked for a full calendar grid on 2026-12-25. Design it in Claude Design, or answer these so it can be composed:
  - **Where:** a Calendar screen from More and a "Week" link on Today (proposed), or a fifth tab?
  - **Phone:** one day with a 7-day strip (proposed), or three days, or the week squeezed into 360 px?
  - **Colour:** Google events quiet (`--surface` with `line-strong` border, proposed) and Spark tasks in ink? Goal slots marked by the goal's name only (proposed), or a colour per goal (needs new tokens)? Each calendar's Google colour (outside the tokens)?
  - **Hours shown:** the whole day scrolled to now (proposed), or the free window only with the rest folded?
  - **Recurring tasks:** moving one asks **This one** / **Every week** (proposed). "This one" needs a per-occurrence exception, new in the data model.
  - **Empty slots:** tap to add a task at that time (proposed)?
  - **Plan preview:** "See it in your week" on the plan screen, proposed slots dashed in the companion style (proposed)?
  → **Answered (D-110, 2026-12-25):** a fifth tab, Calendar; the phone opens on today with a choice of the whole week; colours chosen by hand per goal and calendar, from a new token palette the owner approves (no red, no blue); moving a recurring task asks This one / Every week. The other proposals stand unless changed: the whole day scrolled to now, tap an empty slot to add, the plan preview.
- [ ] **Phase 3 (P3-13, D-109): a plan's time slots, composed.** On the plan screen each action shows "Mon, Wed, Fri · 19:00 · 45 min" with a way to change or clear it, the switch **Give these times in my week**, and "{n} actions have no time yet." when the free window is full. Review once built.

- [x] **`design-system.md` path fix:** loader files are referenced as `sisyphus/`; they actually live at `frontend/src/assets/sisyphus/`. Fixed in all docs (D-037).
- [x] **`tools/make_frames.py` is missing.** → The key frames are final (D-037). `frontend/src/assets/sisyphus/README.md` refers to it. Either get it from Claude Design or treat the four key frames as final. Claude Code must not invent it.
- [x] **Not designed, needed in Phase 1:** → Compose now, design properly later (D-037). login screen (one field), Track tab overview (list of areas and trackers), laptop/phone setup and first-run onboarding. **Proposal:** Claude Code composes these from `DESIGN.md` components, then you review screenshots. Or design them in Claude Design first.
- [ ] **From the loader change (D-058), decide:**
  - The "Tap anywhere to continue" hint uses `--ink-dim`, below 4.5:1 by design. Keep, or use `--ink-muted` at caption size?
  - A share from another app ("Share → Spark") that cold-starts Spark now waits behind Sisyphus for 8 s (or a tap) before the pre-filled sheet. Skip the loader for shares?
  - Where should the in-app logo (`spark-mark-mono.svg`) appear, if anywhere: the login screen, the top of the loader (the mockup shows "Spark" there), the desktop rail?
- [ ] **From the P2-25 audit (D-091), decide:**
  - A journal row whose Distill proposals are waiting shows no meta line (SCREENS §9.1 lists only "Thought it through with Spark", "{n} notes kept" and "Not distilled"). Proposal: "{n} waiting" in `type-caption`, like the entry's panel.
  - A quick-log card that arrives after a sync isn't announced to screen readers (Confirm's result is, through the Undo toast). Proposal: a polite live region around Today's proposed-log cards.
  - Settings → Suggestion quality: the keep rates sit in a right-hand column without tabular figures, so they don't line up. Proposal: `tabular-nums` on that column.
  - The Describe field's example ("Sleep, and practising guitar three times a week.") in Fraunces at `--ink-muted` reads close to typed text in light mode (every placeholder uses `--ink-muted`). Keep, or something lighter for placeholders in Fraunces?
- [ ] **From the P1-19 audit (D-057), decide:**
  - Secondary buttons and chips have no hover state on desktop (only the ghost button's underline is specified). Proposal: a `--surface` fill on hover for pointer devices.
  - On metric history, the "aim 7½" label can sit on the line where the data crosses the aim near the right edge. Proposal: move the label to the left end when the last values are within a few pixels of it.
  - Long choice labels ("home-cooked") break mid-word inside equal-width chips at 360 px. DESIGN §8 allows `body-s` at 360; proposal: wrap the row instead when a label doesn't fit.
- [ ] **Composed in P1-18, review the screenshots (D-056):** the Your data section: its caption ("Markdown, CSV and JSON with a database backup, written on the laptop every night and when you ask."), "Exporting…" and the "Exported" toast, "Last export 2 min ago, overnight, to {folder}", "Sign in to export", "Set EXPORT_DIR in the laptop’s .env first", and "The database backup didn’t run: {reason}" in the attention colour. SCREENS §14.1 says export "works offline (exports local data)"; D-031 made it the laptop export, so offline it shows "Needs the laptop".
- [ ] **Composed in P1-17, review the screenshots (D-055):**
  - The summary sentences.
  - "days" rather than "nights" in the caption.
  - Weekly aims not drawn on the daily chart.
  - "Back" as the back link.
  - The "Levels off for {Area}" toast, and only the area name at level 0.
  - The caption link under each tracker on Track.
  - History under the Track tab.
- [ ] **Composed in P1-16, review the screenshots (D-054):**
  - Suggestions, "Suggest a time" and "Also save the PDF" are left out until Phase 2 rather than greyed.
  - The PDF type's "Coming in a later phase. For now, share the paper’s link and it’ll be kept."
  - "Shared with Spark" for shares with no known source.
  - The link preview card (shared title + domain; nothing is fetched in Phase 1).
  - The "+" under the desktop rail, which sits alongside Today's "+" on desktop.
  - The "Capture (N)" tooltip.
- [ ] **Proposed in P1-15, confirm or change (D-053): backdating.** SCREENS doesn't say how "log for yesterday" works. As built: a "Log for yesterday" link at the end of the log section switches the path and panels to yesterday, under a line "Logging for yesterday, {date}", with "Back to today". Logs are stamped at midday local. Only yesterday, and the quick log always means now. Alternatives: a Today / Yesterday toggle in the header, or a date picker for any earlier day.
- [ ] **Composed in P1-15, review the screenshots (D-053):** the seven canned companion lines (`features/today/companion.ts`), the first-run copy and its [Set up trackers] button, "Log more · N", the "Other" duration field, tapping a done task to reopen it, steppers starting from the last value, and levels hidden at level 0.
- [ ] **Composed in P1-14, review the screenshots (D-052):** the Track overview/builder, the Phase 1 first-run copy and starter check-in, the metric editor sheet and Move up/down reordering.
- [ ] **Composed in P1-13, review the screenshots (D-051):** the login screen and its copy, the Switch, the "Your name" section and the "This device" row.
- [ ] **Composed in P1-10, review the screenshots (D-048):** the More screen, and the "Coming in a later phase" copy for Brain, Journal, Goals and Review. (The app icon was replaced by the designed one, D-058.)
- [ ] **Composed in P2-05, review the screenshots (D-071):** the AI queue row's paused and off lines ("Paused · Ollama isn't running on the laptop · 4 waiting", "Paused · the worker isn't running on the laptop · 1 waiting", "Off · Ollama isn't running on the laptop"), "Sign in to see it" and "Checking…" in that row, and the plain-verb job names ("Reading a capture", "Reading a quick log", "Distilling an entry", "Checking the AI", "Preparing a note", "Summarising", "Indexing your notes", "Finding connections", "Writing a research form", "Checking new papers", "Matching papers to ideas", "Sketching trackers", and "Working" for anything else). "Synced · AI paused" and "AI is off on the laptop" were the owner's choice.
- [ ] **Composed in P3-10, review `artifacts/screens/p3-10/` (D-108): Settings → Calendar.** No design covers it; composed from Settings' own parts:
  - the section caption "Spark reads the calendars you choose, and puts timed tasks in its own calendar named Spark. Only a task's title, time, length and repeat go to Google.";
  - not connected: "Not connected to Google Calendar." with **Connect Google Calendar** (secondary); on the phone "Connect from Spark in the laptop's browser."; without a client, "Add your Google client to the laptop's .env first. docs/SETUP_CALENDAR.md shows how.";
  - connected: rows **Account** and **Calendar** ("Not synced yet", "Synced 2 min ago", "Can't reach Google · will retry"), then "Calendars to read" as switches, the line "“Spark” is Spark's own calendar, for your timed tasks.", and **Disconnect** as a ghost button (no Undo: a revoked sign-in can't come back);
  - the weekly expiry: "Google needs you to reconnect. Calendar sync waits until then." with **Reconnect** (primary), and the Calendar row "Waiting to reconnect";
  - the toasts on coming back from Google: "Google Calendar is connected", "Nothing was connected", "Spark needs the calendar box ticked on Google's page", "Couldn't reach Google. Try again in a moment", "Google didn't finish connecting. Try again"; Settings scrolls to Calendar;
  - Questions: should Calendar sit higher in Settings (it's above Appearance now)? Should "Disconnect" say more, given it can't be undone? Should the switches show each calendar's Google colour (that would be a new colour outside the tokens)?
- [ ] **Composed in P3-11, review `artifacts/screens/p3-11/` (D-111): calendar events on Today, Free time for goals, Sync calendar now.** No design covers them:
  - Today's path: an event is a small `line-strong` square on the line, its title in `ink-muted`, its time under it ("09:30–09:45", "Until 01:00", "From 22:00"), nothing to tap; all-day events as one line at the top, "All day · Christmas Day · …"; untimed tasks first, then timed tasks and events in time order, then Still open; a timed task's time under its title ("18:00 · Health");
  - Settings → Goals: "Free time for goals" with the caption "When goals can have time. Once it's set, it replaces the hours above: Spark counts this week's free time, less your calendar's events.", Weekdays and Weekends switches each opening From and To time fields (the browser's own time picker), "The end comes after the start.", Save (or "Clear it" when both are off), and "This week: about {n} h free for goals.";
  - Settings → Calendar: **Sync calendar now** (ghost, "Syncing…" while it reads) beside Disconnect. Named so, since Settings' sync section already has a "Sync now".
  - Questions: should events count towards the path's five rows (now they do, so a busy day pushes tasks under "+2 more")? Should untimed tasks come before the day's timeline, or after it? Should the typed hours field hide once a free window is set?
- [ ] **Composed in P3-14, review `artifacts/screens/p3-14/` (D-114): the calendar.** Composed from the owner's answers; SCREENS §17 describes it. To check:
  - The calendar icon, drawn to match the other tabs, and six tabs at 360 px.
  - In light mode Ochre is a dark olive, so a Google event's Ochre outline looks close to an uncoloured one. Keep the quiet outline, or give a coloured event a small bar too?
  - The phone's squeezed week: overlapping titles are clipped to a few letters. Fine as an overview, or drop the words there?
  - Tasks without a time aren't on the grid. Show them in the all-day row?
  - An all-day event over several days is written on each day, not as one long bar.
  - The colour picker (goal's ⋯ menu, Settings → Calendar) and the copy: "Just this one?", "Skip this one", "Put it back as usual", "Moved this one", "Where “{goal}” would go. Nothing is set until you start it."
- [ ] **Composed in P3-13, review `artifacts/screens/p3-13/` (D-113): a plan's times.** The plan names the switch, the slot captions and "{n} actions have no time yet."; these were composed:
  - the plan screen: **Give these times in my week** as a switch row between "Fits your week" and the milestones, with its line under it, and "Set it in Settings" as an underlined link;
  - one-offs' captions: "Today · 10:00 · 1 h", "Tue 29 Dec · 18:00 · 30 min"; the goal page shows the same captions once started;
  - the line sheet: Day (seven chips, one-offs only), "Time (optional)" with **No time**, and **Let Spark choose** ("Spark finds it a time when you save.");
  - Settings → Goals: "Room around goal times" with "When Spark gives a plan times in your week, it leaves this much between them and what's around them." and a stepper with Save;
  - Questions: should a moved day say so ("moved from Mon"), or is showing the new days enough? Should a time set over an event get a quiet note? The section's own caption ("All your goals together…") now sits far below the hours it describes: move it up?
- [ ] **Composed in P3-12, review `artifacts/screens/p3-12/` (D-112): a task's time.** No design covers it:
  - Capture → Task: "Time (optional)" between Starts and Repeats on, the browser's own time picker, with a ghost **No time** beside it once one is set;
  - Today: tapping an open task's text opens a sheet titled with the task: Day, Time (optional), How long (a stepper, "–" until set, with "30 min in the calendar until you set one."), and Save with Undo. A repeating task shows "Repeats on Mon, Wed. Its time is the same each day." instead of Day;
  - Settings → Calendar: "Your tasks in Google" with the switch **Send timed tasks to Google Calendar** and "They go in Spark’s own calendar, “Spark”. Switching this off takes out the ones still to come.";
  - Questions: the time picker follows the device's clock (12 or 24 h) while Today always says "18:00": fine? Should the sheet also edit the title and area, or wait for the full task detail? The footer says "Saved on this phone first" on the laptop too, as Capture's does.
- [ ] **New words in Weekly adjust (D-116):** with nothing done, the note is always "Next week is open. One small step is enough to start with."; a lighter week reads "Easy run: Mon and Fri, 40 min each. Stretch: 10 instead of 20 min a day." Same places and styles as before.
- [ ] **Composed in P3-09, review `artifacts/screens/p3-09/` (D-107): Weekly adjust's layout and words.** SCREENS §10.4 gives the parts and some copy ("{planned} h planned · about {done} h done", "Next week looks tighter: about {n} hours free.", [Use the lighter week] [Keep the full plan]); these were composed:
  - the title "Your week" under the caption "{goal} · Week n of N", the companion's note in a panel with the mark (… while it waits; "Spark couldn't look back at the week just now." with Try again);
  - **Planned and done** as a `--surface` list: an ink circle with a check (done, muted title), "2 of 3" on the right (partly), an outline circle (not started); **Carry over** as a chip on an unstarted one-off, "Carried over" with "On next week's list" once chosen;
  - **Next week**: "Hours free next week for this goal" with a half-hour stepper and "The weekly plan takes {n} h."; the tighter card and the **Back to the full plan** card ("There's room for the full plan again: {n} h a week.", with "Keep it lighter") as dashed accent panels with chips;
  - **Next week's actions**: carried one-offs ("Carried over · 20 min"), Spark's proposals in dashed accent with Keep / Change / Skip chips ("Kept" once kept, "already on your list" for a reused task), "Add something for next week" and its sheet ("Something for next week" / "Change it": What, How long);
  - the footer **Set up next week**, "Nothing to change. The plan keeps going as it is." while nothing's chosen, and the toast "Next week is set" with Undo;
  - on Today, Sundays: "Your goals' week is ready to look at" under the companion's note, a link per goal when there are several.
  - Questions: should done items keep their circles, or read as a plain list with "done" like the goal page? Should the hours-free stepper live in the tighter card instead of above it? Should a skipped proposal stay visible (dimmed) so it can be brought back?
- [ ] **Composed in P3-08, review `artifacts/screens/p3-08/` (D-106): the Goals list, the ⋯ menu, finishing, and the goal page.** SCREENS §10.1 and §10.4 give the status line and "That's done."; these were composed:
  - the list's lines "Still talking it through", "Plan not started", "Paused", "Finished in November", and the quiet **Finished** heading; ⋯ replaces the chevron on rows with actions;
  - the ⋯ menu as a sheet titled with the goal (Pause / Resume, Finish; Delete for a draft), and the toasts "Paused", "Resumed", "Finished", "Deleted", each with Undo;
  - the finish sheet: the goal's name as a caption, "That's done." as the title, the summit drawing (the boulder at rest on the summit, with the planet, moon and shrubs from the key frames; no figure), and its own **Undo**, because the sheet covers the toast;
  - the whole goal page: "Paused. Resume it whenever you like." / "Finished in December. That's done.", **Why it matters**, the **This week** panel ("Week 2 of 13", "3 h planned · about 1.2 h done", a bar of done against planned, "2 of 5 this week"; when paused all week only "Paused, so nothing's counted this week."), **Adjust this week** disabled with "Weekly adjust arrives with the next update.", "First week's actions" with "done" on finished ones, and **See it in Brain** as an underlined link;
  - Questions: should the summit drawing be larger, or show the figure resting beside the boulder? Should a finished goal's page keep its week panel as a record? Should an unstarted plan left alone also be deletable from ⋯ (today only drafts are)?
- [ ] **Composed in P3-07, review `artifacts/screens/p3-07/` (D-105): the plan screen's words, and writing a plan by hand.** SCREENS §10.3 gives the layout; these were composed:
  - the slack captions ("Leaves an hour of slack, based on the hours you gave.", "Uses all the hours you gave.") and the over-budget line in the companion's colour with a dashed **Trim it** chip;
  - the all-goals line, shown only when every goal together passes the week total: "With your other goals, that's about 1.5 hours more than the 10 you have for goals each week.";
  - **Change the goal or its hours** (a ghost button under the title) and its sheet "Your goal";
  - "Add a milestone", "Add something weekly", "Add something for this week", and a milestone's month chips;
  - plain panels (not dashed accent) for lines written by hand before Start;
  - on phones the footer stacks **Start this plan** above **Change something**; "Add something weekly or for this week to start." while it's empty; "Started. This week's actions are on Today." once started (gone in P3-08: a started plan shows the goal page);
  - Write a plan yourself on a draft: the title "Write a plan yourself" with the outcome, weeks (13) and hours (4), then **Next**;
  - Remove in the line sheet, with the toast "Removed “…”" and Undo;
  - in the graph, milestones wear the goal's diamond (no glyph of their own in design-system §7) and sit under the Goals filter; the legend still says "Goal".
- [ ] **Composed in P3-06, review `artifacts/screens/p3-06/` (D-104): the goal guide's own words and the Goals list.** SCREENS §10.2 gives the layout but not these lines:
  - step 2's "Here's how the months could go.";
  - step 3's "And each week: about {planned} of the {hours} you have for it.", which still reads the same when it's over (P3-07's panel says so);
  - "What would you change?";
  - a one-off that reuses a task is captioned "already on your list";
  - the edit sheet's titles ("Milestone", "Every week", "This week") and fields ("By then", "What", "Each time", "How long").
  Goals (until P3-08) is a list with + New goal and the lines "Still talking it through", "Plan not started" and "Under way"; with nothing yet it says "Nothing planned yet." More's row now reads "Plan a goal that fits your week". The plan page is read-only until P3-07.
- [ ] **Composed in P3-03, review `artifacts/screens/p3-03/` (D-101): the "Goals" section in Settings.** D-094 says the hours a week for all goals is editable in Settings, which has no design for it. Between "Your name" and "Appearance": title "Goals", the field "Hours a week for all goals" in hours ("7.5"; "Not set yet" until asked) with Save, and the caption "All your goals together. Each plan also fits the hours you gave its goal." Like the name, it's locked with "Needs the laptop" while the laptop is away; above 168 it says "Up to 168 hours, the whole week." and Save stays off. The toast is "Saved".
- [ ] **Built in P2-23 (SCREENS §2.2): read `docs/evals/companion-notes.md` (a week of notes) and `artifacts/screens/p2-23/` (D-089).** Chosen:
  - The note is written from facts: today's and yesterday's values, days with something this week per tracker, tasks finished, things added to the brain, a count of journal entries. Nothing private, no gaps.
  - The guard's word list (guilt and quiet pressure, including "so far", "yet", "logged" and "lower"); is anything missing, or too strict?
  - The note may change during the day only when the facts change and it's 2+ hours old.
- [ ] **Built in P2-22 from SCREENS §7.1–7.2 (no mockup); review `artifacts/screens/p2-22/` (D-088).** Composed or chosen:
  - Track's first run: the describe field under D-052's heading, Sketch it + Build it myself, and the starter check-in kept as a text link ("Or start with a simple daily check-in"); Today's empty state now reads SCREENS §2.6's copy with "Describe it".
  - "A first sketch is ready. Open" (dashed panel) on Track while a sketch waits; the orbiting dot and "Sketching your trackers… this can take a minute" while it's written.
  - `/track/sketch` is also "Describe new trackers" when there's no sketch, linked beside "+ Add area" (accent text).
  - The Levels switch sits at the right of each area heading; the fixed footer is in the phone's dock above the tab bar, a sticky bar on desktop; "Each tracker needs a metric" when one is empty.
  - Keep goes to Today; Undo also brings the sketch back.
- [ ] **Built in P2-21 from SCREENS §2.5, §3, §3.5 (no mockup); review `artifacts/screens/p2-21/` (D-087).** Composed or chosen:
  - Today's card: "From your quick log: “Played guitar for half an hour”" (caption, accent), "Guitar · 30 min?" (`type-companion`), Confirm (accent outline) and Not quite (text); up to 3 cards, under the companion note.
  - The metric's name joins the tracker's when the tracker has several metrics ("Guitar · How it went · 4 of 5?").
  - "Link it to these?" as a dashed panel under the Thought's fields; chosen chips show solid ink without the "+".
  - Not built (follow-up): the shared paper's "Matches your idea" card in §3.5, and "Not related" for chips.
- [ ] **Built in P2-20 from SCREENS §9.4 (no mockup); review `artifacts/screens/p2-20/` (D-086).** Composed or chosen:
  - A dashed panel on the entry while proposals wait ("Two things worth keeping from this morning." + Review) or while the laptop reads it ("Reading this entry for things worth keeping…"; offline "I’ll distill this when the laptop’s back.").
  - The card's Edit: Keep it as Note / Idea, Title, "In a line", and the links as chips with ✕ to remove; then Keep or Cancel.
  - "Done. What you kept is in your brain now." when every card is decided; "Kept 1 · Undo", "Dropped · Undo".
  - The bar wraps on phones: the words on their own line, then Think with me and Distill; offline it shows only "Distill when the laptop’s back" (Think with me is disabled in the toggle).
  - Think with me's pause: "That’s a good place to pause. Want to distill this?" with Distill, Keep going and Done (SCREENS has no Done; kept from P2-19).
  - The rows' meta counts ideas as notes ("1 note kept", SCREENS' wording), and shows nothing for an entry distilled with nothing kept.
- [ ] **Built in P2-19 from SCREENS §9.1–9.3 (no mockup); review `artifacts/screens/p2-19/` (D-085).** Composed or chosen:
  - The Write / Think with me toggle: two chips in a row under the back link and date, beside the sync pill (SCREENS says "in the top bar"; at 360 px the top bar has no room for them).
  - The bar's button reads "Skip" while the answer is empty and "Send" once something is typed; Enter sends, Shift+Enter is a new line.
  - "Needs the laptop · the next question waits" in a session while the laptop or its AI is away; "Spark couldn’t think of a question just now." + Try again when a question fails.
  - The quote at the top is the entry's last line, which after a session is your last answer.
  - In Write mode the Thinking section shows as Markdown (`## Thinking · 21:40`, `*question*`), since the editor is a plain text area (D-083).
  - The pause offer has Keep going and Done; Distill and "Want to distill this?" come with P2-20.
- [ ] **Built in P2-18 (no screen in SCREENS); review `artifacts/screens/p2-18/` (D-084).** Composed:
  - Settings → a "Journal" section between Research radar and Your data: "Import journal files" (a secondary button; "Importing 2 of 5…" while it runs; "Needs the laptop" offline, "Sign in to import" signed out), the caption "Text or Markdown, one entry a file, dated by its name (2024-03-14), its first line or when it was saved. Imported entries are private.", then the result line ("Imported 2 entries · 1 already here · 1 skipped") and each skipped file with its reason. No toast (the line says it).
  - The Journal rows and the editor's top line show only the day when an imported entry's time isn't known ("Thu 14 Mar 2024"), and the year for other years.
- [ ] **Built in P2-17 from SCREENS §9.1–9.2 (no mockup); review `artifacts/screens/p2-17/` (D-083).** Composed or chosen:
  - The list's empty state: "Nothing written yet." / "A calm place to think out loud. Write as much or as little as you like." / Write; a row with no text yet: "Nothing written yet." in muted Fraunces.
  - The header has Write (primary pill) and, on phones, the capture "+" beside it (SCREENS §3.1 and §9.1 both apply).
  - The editor: the status pill under the back link and date; placeholder "Write what’s on your mind."; no focus ring around the page (the accent caret shows focus); the bottom bar "27 words · saved" / "saving…".
  - Settings → Appearance: "Always dark in Journal" / "The journal stays dark for writing at night, whatever the theme."
  - Left out for now (the owner's choice): the Think with me prompt and buttons, Distill, and the rows' "Not distilled" meta.
  - Question: should an entry's title be editable (today it's the date; the ⋯ menu of a note page isn't in the journal editor)?
- [ ] **Built in P2-16 from SCREENS §5 (no mockup); review `artifacts/screens/p2-16/` (D-082).** Composed or chosen where SCREENS doesn't say:
  - The **chip** in the phone's title row (between "Brain" and search) and before the pill on desktop; dashed accent with new matches, plain "Research" without.
  - **Kept** cards: solid `--surface` without the dashed border or Keep / Dismiss, the title opening the paper's page; the idea's title opens the idea on every card.
  - "All ideas ▾" opens a sheet "Show matches for" with a chip per idea that has matches.
  - "No ideas yet." as the empty state's title (SCREENS gives only the body), and "New papers related to your ideas · not checked yet" / "New matches when the laptop’s back" before the radar has ever run.
  - Keep and Dismiss fade the card out over 260 ms (no height collapse), then save.
  - On desktop the feed is a 680 px reading column under the rail.
- [ ] **Built in P2-15 from SCREENS §4 and the two canvas mockups; review `artifacts/screens/p2-15/` (D-081).** Composed or chosen where neither says:
  - **Search** (desktop field "Search ideas, notes, papers", mobile full screen): "In your brain" matches or "Recent" while empty, "No titles match that.", and a dashed **"Ask your notes: “…”"** row that opens the P2-10 panel and asks at once (the owner's choice for chat's home; "Recent" on Brain is gone).
  - The filter menus: chips in a sheet (phone) or popover (desktop) titled "Show types", "Show areas", "Show from"; chip labels "Ideas + 1" when several are chosen.
  - **Everything:** cluster labels in caption type over each cluster, "Not linked yet" for unlinked nodes; the selected node stays in the panel.
  - The panel's **Open** as an underlined link on the caption row (both sizes), "Linked · n" without group headings, rows captioned "Paper · arXiv · 2026", "Note", "Journal · 14 Oct" (the mockup); Unlink and "Link to…" stay on the note page.
  - The "+n more" cluster: a dashed muted circle labelled "+8 more"; it opens the ring to 24.
  - On phones the sheet starts at **Default** and the centre sits above it, but never so low that the top of the ring is cut (at 800 px tall the bottom of the ring sits under the sheet; Peek shows it all).
  - **Differences from the mockups:** the desktop 2-hop nodes keep SCREENS' 60–90 px from their parent (the mockup has ~150); with two neighbours the ring is lopsided (one slot at 12, one at 8 o'clock), since 6 o'clock stays free.
  - Questions: is the empty sector at 6 o'clock right for every count? Should a kept suggestion stay where it was rather than move to its type's place (today it slides there over 600 ms)?
- [ ] **Built in P2-14 from SCREENS §6, with these composed parts; review `artifacts/screens/p2-14/` (D-080):**
  - The top bar's **Back** (to where you came from, else Brain), **Edit / Done** as ghost buttons, ⋯ as an icon button.
  - The ⋯ menu as a sheet (titled with the note's name): Rename (a field and Save), Change type (chips), Move to area (chips, "No area"), Delete. Toasts: "Renamed", "Now idea", "Moved", "Deleted", each with Undo.
  - An empty body: "Nothing written yet. Tap to write." in muted Fraunces. A note that's gone: "This note isn’t here any more." / "It may have been deleted on another device." / Back to Brain.
  - The research form's **Show / Hide**, **Edit** (core question, terms and subfields separated by commas, one query per line, Save / Cancel), **Regenerate** with "Spark will write a new one · Undo", "Spark will write a new one when the laptop reads this." while it waits, and "Spark is writing a research form for this idea." online before the first one.
  - **Linked:** "Link to…" (a sheet "Find a note", "No notes match that."), **Unlink** on hand-made and kept links ("Unlinked · Undo"), "mentions this" on backlinks from another page's text.
  - **Sources on the same page:** "arXiv · 2017 · Vaswani, Shazeer et al.", "Open ↗", the summary in muted type, then your note.
  - **"Recent" on Brain** under "Ask your notes": 20 rows of shape, title and "Idea · 2 min ago" (replaced by the graph's search in P2-15, D-081); "Ask your notes" citations now open their notes.
  - The Brain tab owns note pages for now (SCREENS: "under the tab it was opened from").
  - Question: should research matches (P2-16) show on the idea page too, and what does Undo of keeping a paper do?
- [ ] **Composed in P2-13, review the screenshots in `artifacts/screens/p2-13/` (D-079): the "Research radar" section in Settings.** SCREENS §5.1 says the radar checks each night but has no Settings row for it.
  - Between "Levels and XP" and "Your data": title "Research radar", caption "Each night Spark looks on arXiv and Semantic Scholar for new papers about your ideas."
  - A secondary **Check for papers now** button ("Checking…" while it runs).
  - Lines: "Checked overnight · 4 new papers · 1 new match", "Checked 2 h ago · 1 new paper", "Not checked yet. Spark checks each night.", "Spark looks for papers once your ideas have research forms.", "Checking arXiv and Semantic Scholar…", and "Semantic Scholar was busy, so only arXiv was checked."
  - Disabled with "Needs the laptop", "Sign in to check" or "No research forms yet"; "The laptop didn’t start it. Try again in a moment." if it fails.
- [ ] **Composed in P2-11, review the screenshots in `artifacts/screens/p2-11/` (D-077): "Suggestion quality".** An internal page (ARCHITECTURE §8's quality signal), so SCREENS has no design for it.
  - A "Suggested links" row at the end of Settings' status panel, linking "Suggestion quality".
  - The page: back link "Settings", title "Suggestion quality", caption "Suggested links you kept or dismissed, by kind of pair, prompt and model. A link untouched for 30 days has faded."
  - One panel per prompt and model ("link_judge v1 · qwen3.5:4b"), with its keep rate ("60% kept", or "Nothing decided yet") and a line of totals ("5 suggested · 3 kept · 1 dismissed · 1 faded · 8 pairs judged, 5 related"); then one row per kind of pair ("idea ↔ source") with the same numbers and the keep rate on the right.
  - "No suggested links yet. Spark suggests some once it has read a new note." when empty; "Needs the laptop" offline; "Sign in to see it"; "Checking…"; "The laptop didn’t send the numbers. Try again in a moment."
  - Pair kinds use the data's own words ("source", not "paper").
- [ ] **Composed in P2-10, review the screenshots in `artifacts/screens/p2-10/` (D-076): "Ask your notes".** SCREENS has no screen for chat with notes, so it's a panel on the Brain tab (the owner's choice) above the "Coming in a later phase" note, until the Brain graph (P2-15) gives it a home, e.g. its search.
  - Title "Ask your notes", caption "Spark answers from what you’ve saved, and shows where.", a question field ("What did I save on sails?") and Ask (stacked under the field on phones).
  - "Available when your laptop is on." offline, "AI is off on the laptop." with its AI off, "Sign in on this device to ask." signed out.
  - While waiting: "Waiting for the laptop’s AI…", then "Reading your notes…" with the orbiting dot; the answer then grows in the companion's voice (accent italic), citations as [n] in the text.
  - Then "From your notes": each cited passage as "[n] Title" with "p. 4" or the section. Rows don't open anything yet (the note page is P2-14).
  - A problem: "Spark couldn’t answer that just now." with Try again; "The laptop didn’t take the question. Try again in a moment." if sending failed.
  - Questions: ~~where should chat live once the graph exists?~~ In the Brain's search (the owner's choice, D-081). Should past questions be kept (today only the last one, for this visit)?
- [ ] **Composed in P2-09, review the screenshots in `artifacts/screens/p2-09/` (D-075):**
  - The PDF type: a "Choose a PDF" / "Choose another PDF" button, the file in a panel with "{n} pages · {size}" (size only when the phone can't count pages), and the note and area fields. No title field: the title is the file name.
  - Over 50 MB: "This PDF is over 50 MB, so it can’t be kept. Saving its link works instead." above the button, Save disabled.
  - A share whose file didn't arrive: "“{name}” didn’t come through. Choose it here instead."
  - "Also save the PDF" as the existing Switch, under the link card, on by default, for arXiv papers, .pdf addresses and pages the laptop found to be PDFs.
  - The AI queue row's "Reading page 120 of 400" while a PDF is summarised (it names the page being summarised; reading the text itself takes seconds).
- [ ] **Composed in P2-07, review the screenshots (D-073):** the capture sheet's link card now fills in from the laptop: title, "{site} · {year}", and for papers a third line with up to three authors and "et al.". The site is the page's own name, so Wikipedia shows its publisher, "Wikimedia Foundation, Inc.", and its year is the article's first date. A title you were given always wins over the page's.
- [ ] **Finding a new capture (P2-25, D-091):** Brain opens on the newest idea, and "Recent" went with P2-15, so a new unlinked capture (a shared PDF, a link, a note) shows only through Brain's search or Everything. Options: bring back a short "Recent" list (in the Brain's sheet or search), open Brain on the newest capture for a while after saving, or make the save toast's "Open" go to the note page. Which?
- [ ] **Not designed, needed later:** goals list (Phase 3; composed in P3-08, see above), notification strategy (none planned), error and empty states beyond SCREENS.md.
- [ ] **Desktop layouts:** only the Brain graph has one. Other screens follow the responsive rules in `DESIGN.md` §8. Review laptop screenshots for each Phase 1 screen.
- [x] **Optional:** export the mockups as screenshots into `design/mockups/` → On request, when a screen needs a visual comparison (D-037). so Claude Code can compare against them. This is worth doing for the Priority 1 screens.
- [x] **Risks to test early (P1-09):** papyrus texture scroll performance on a mid-range Android phone; `ink-muted` contrast on textured paper (needs ≥ 4.5:1).
  → Contrast measured on the rendered paper; light `ink-muted` and `line-strong` darkened to pass (D-046). Scroll performance measured with a 4× CPU throttle: no cost. The real-phone check moves to P1-19, once Tailscale is set up.
