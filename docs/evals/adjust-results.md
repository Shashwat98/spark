# Weekly adjust on the real model (P3-09)

Model `gemma4:e4b`, prompts `adjust_note` v1 and `lighten_week` v1, run 2026-12-22 18:52 UTC by `scripts/adjust_check.py` on a throwaway database. The reviewed week is 14 Dec to 20 Dec 2026, week 2 of each goal. The person's own open tasks: “Book a guitar lesson”, “Buy running shoes”, “Return library books”, “Call mum”.

**6 of 6 jobs passed** every check: valid on the first or second try (no guilt words, nothing invented), at most three one-offs, a reused task the person's own; the lighter week within the hours free and lighter than now.

## Guitar: “Play three songs start to finish”

The week: Practice chord changes (action, 3 done); Restring the guitar (once, 1 done); Pick the three songs (once, 0 done). SQL: 2.3 h planned, 1.8 h done, 4 of 5 things.

**Note** (30 s, 1 try): You completed all 3 chord changes this week. Restringing the guitar was also taken care of. The next steps will focus on song selection.

**Next week, proposed:**
- *(none)*

**Lighter week** with 45 min free (21 s, 1 try): Practice chord changes twice a week for 20 minutes each session. 90 → **40 min** a week.

- Practice chord changes: rrule FREQ=WEEKLY;BYDAY=MO,FR, est_minutes 40 (full: {'rrule': 'FREQ=WEEKLY;BYDAY=MO,WE,FR', 'est_minutes': 90})

- **Problems:** none.

## 5 km run: “Run 5 km without stopping”

The week: Easy run (action, 0 done); Plan a route near home (once, 0 done); Stretch (minutes target). SQL: 4.7 h planned, 0 h done, 0 of 11 things.

**Note** (33 s, 2 tries): The focus this week was on planning the path for your run. You have several things to look forward to in the coming days.

**Next week, proposed:**
- Buy running shoes: 60 min *(the person's own task)*

**Lighter week** with 60 min free (31 s, 2 tries): Keep stretching daily, but shorten the easy runs to fit the available time. 260 → **55 min** a week.

- Stretch: target {'per': 'day', 'value': 343, 'direction': 'at_least'}, est_minutes 40 (full: {'target': {'per': 'day', 'value': 1200, 'direction': 'at_least'}, 'est_minutes': 140})
- Easy run: rrule FREQ=WEEKLY;BYDAY=TU,TH,SA, est_minutes 15 (full: {'rrule': 'FREQ=WEEKLY;BYDAY=TU,TH,SA', 'est_minutes': 120})

- **Problems:** none.

## Novel: “Finish the first draft of my novel”

The week: Write a scene (action, 1 done); Outline the middle chapters (once, 0 done). SQL: 3.8 h planned, 1 h done, 1 of 4 things.

**Note** (17 s, 1 try): You completed writing one scene this week. Focusing on the story's structure is a helpful next step for the draft.

**Next week, proposed:**
- *(none)*

**Lighter week** with 100 min free (17 s, 1 try): Writing three shorter scenes each week to keep the momentum going. 180 → **90 min** a week.

- Write a scene: rrule FREQ=WEEKLY;BYDAY=TU,TH,SA, est_minutes 90 (full: {'rrule': 'FREQ=WEEKLY;BYDAY=TU,TH,SA', 'est_minutes': 180})

- **Problems:** none.
