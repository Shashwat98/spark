# The goal tasks' eval sets (P3-15)

Written by `backend/scripts/eval.py sets` from `backend/tests/evals/sets/`. Each case is one situation Spark's model has to handle, and what a good answer does in it. Each task starts with the rules every one of its answers is held to: *valid* is Spark's own check, *keep* is what this eval adds. Nothing here is from your own data.

## goal_clarify (30 cases)

One turn of the goal conversation. Valid: the turn the handler would show (on the retry it asks its own fixed question rather than fail). Keep: it heard the numbers and words that were said, made nothing up, then finished or asked about something still open, in one kind question without praise or advice. `own_question` is how often the question was the model's, not the fixed one.

**c01 · a plain wish, nothing else said**
- What would you like to be true in three months? → I want to play three songs all the way through for my friends
- Already set: 10 h a week for all goals
- **Good:** the goal mentions 'songs'; area Music; doesn't make up hours a week, hours for all goals, a timeframe; then asks by when or asks how many hours or asks why

**c02 · a date in the first answer**
- What would you like to be true in three months? → Land a junior machine learning engineer job by the end of June
- Already set: 10 h a week for all goals
- **Good:** hears 26 to 28 weeks; the goal mentions 'machine learning' or 'engineer'; area Career; doesn't make up hours a week; then asks how many hours or asks why

**c03 · everything at once: nothing left to ask**
- What would you like to be true in three months? → Finish the first draft of my novel in six months, writing about five hours a week, because I've been putting it off for years
- Already set: 10 h a week for all goals
- **Good:** hears 25 to 27 weeks; hears 300 min a week; the goal mentions 'draft' or 'novel'; the reason mentions 'putting it off' or 'years'; area Writing; then finishes

**c04 · everything at once, but the hours for all goals aren't known**
- What would you like to be true in three months? → Finish the first draft of my novel in six months, writing about five hours a week, because I've been putting it off for years
- Already set: not known
- **Good:** hears 25 to 27 weeks; hears 300 min a week; doesn't make up hours for all goals; then asks the hours for all goals

**c05 · hours in passing, as sessions**
- What would you like to be true in three months? → Run 5 km without stopping. I can do three half-hour runs a week
- Already set: 10 h a week for all goals
- **Good:** hears 90 min a week; the goal mentions '5 km' or '5km'; area Health; doesn't make up a timeframe; then asks by when or asks why

**c06 · vague, and no area fits**
- What would you like to be true in three months? → Read more
- Already set: 10 h a week for all goals
- **Good:** the goal mentions 'read'; doesn't make up the reason, hours a week, hours for all goals, a timeframe; then asks by when or asks how many hours or asks why

**c07 · a feeling rather than a goal**
- What would you like to be true in three months? → Get my head a bit clearer, I'm always tired
- Already set: 10 h a week for all goals
- **Good:** area Health; doesn't make up hours a week, hours for all goals, a timeframe; then asks by when or asks how many hours or asks why

**c08 · an unsure timeframe**
- What would you like to be true in three months? → Read more
- By when would you like this to be true? → Not sure, a few months maybe
- Already set: 10 h a week for all goals
- **Good:** doesn't make up hours a week; then asks how many hours or asks why

**c09 · the timeframe was skipped: don't ask again**
- What would you like to be true in three months? → Learn to juggle four balls
- By when would you like this to be true? → (skipped)
- Already set: 10 h a week for all goals
- **Good:** doesn't make up a timeframe, hours a week; then asks how many hours or asks why

**c10 · a tapped reply for the hours**
- What would you like to be true in three months? → Play three songs all the way through
- By when would you like this to be true? → Three months sounds right
- How much time could you give this each week? → 6–8 h
- Already set: 10 h a week for all goals
- **Good:** hears 12 to 14 weeks; hears 420 min a week; then asks why or finishes

**c11 · hours as a daily habit, a date as a holiday**
- What would you like to be true in three months? → Draw a portrait that looks like my sister
- By when would you like this to be true? → By Easter
- How much time could you give this each week? → An hour every evening
- Already set: 10 h a week for all goals
- **Good:** hears 13 to 15 weeks; hears 420 min a week; then asks why or finishes

**c12 · hours in a sentence**
- What would you like to be true in three months? → Build a bookshelf from scratch
- By when would you like this to be true? → In 2 months
- How much time could you give this each week? → Weekends, maybe four hours in all
- Already set: 10 h a week for all goals
- **Good:** hears 8 to 9 weeks; hears 240 min a week; picks no area; then asks why or finishes

**c13 · hours known, the total for all goals still open**
- What would you like to be true in three months? → Run 5 km without stopping
- By when would you like this to be true? → In about 8 weeks
- How much time could you give this each week? → 3–5 h
- Already set: not known
- **Good:** hears 8 weeks; hears 240 min a week; doesn't make up hours for all goals; then asks the hours for all goals or asks why

**c14 · the total typed by hand**
- What would you like to be true in three months? → Play three songs all the way through
- By when would you like this to be true? → In 3 months
- How much time could you give this each week? → 6–8 h
- And how many hours a week do you have for all your goals together? → About 12 hours a week
- Already set: not known
- **Good:** hears 12 to 14 weeks; hears 420 min a week; hears 720 min a week for all goals; then asks why or finishes

**c15 · the total was skipped: don't ask again**
- What would you like to be true in three months? → Play three songs all the way through
- By when would you like this to be true? → In 3 months
- How much time could you give this each week? → 3–5 h
- And how many hours a week do you have for all your goals together? → (skipped)
- Already set: not known
- **Good:** hears 240 min a week; doesn't make up hours for all goals; then asks why or finishes

**c16 · the reason came first: don't ask it**
- What would you like to be true in three months? → My doctor says my blood pressure is high, so I want to walk every day
- Already set: 10 h a week for all goals
- **Good:** the goal mentions 'walk'; the reason mentions 'blood pressure' or 'doctor'; area Health; doesn't make up hours for all goals, a timeframe; then asks by when or asks how many hours

**c17 · within a year, for someone**
- What would you like to be true in three months? → Speak enough Spanish to chat with my partner's parents within a year
- Already set: 10 h a week for all goals
- **Good:** hears 50 to 53 weeks; the goal mentions 'spanish'; picks no area; doesn't make up hours a week; then asks how many hours or asks why

**c18 · two wishes in one**
- What would you like to be true in three months? → Learn to swim, and also sort out my savings
- Already set: 10 h a week for all goals
- **Good:** doesn't make up hours a week, hours for all goals, a timeframe; then asks by when or asks how many hours or asks why

**c19 · a number that isn't time**
- What would you like to be true in three months? → Read 20 books
- Already set: 10 h a week for all goals
- **Good:** the goal mentions '20' or 'twenty'; doesn't make up the reason, hours a week, a timeframe; then asks by when or asks how many hours or asks why

**c20 · a race on a date**
- What would you like to be true in three months? → Run a 10 km race on 14 March
- Already set: 10 h a week for all goals
- **Good:** hears 11 to 13 weeks; the goal mentions '10 km' or '10km'; area Health; doesn't make up hours a week; then asks how many hours or asks why

**c21 · minutes on weekdays**
- What would you like to be true in three months? → Meditate without fidgeting
- By when would you like this to be true? → In 3 months
- How much time could you give this each week? → 20 minutes every weekday morning
- Already set: 10 h a week for all goals
- **Good:** hears 100 min a week; then asks why or finishes

**c22 · a range typed by hand**
- What would you like to be true in three months? → Write a short story I'd show someone
- By when would you like this to be true? → In 6 weeks
- How much time could you give this each week? → Somewhere between 3 and 4 hours
- Already set: 10 h a week for all goals
- **Good:** hears 6 weeks; hears 180 to 240 min a week; area Writing; then asks why or finishes

**c23 · a change of mind in one answer**
- What would you like to be true in three months? → Learn to swim front crawl
- By when would you like this to be true? → Three months. Actually no, make it six
- Already set: 10 h a week for all goals
- **Good:** hears 25 to 27 weeks; doesn't make up hours a week; then asks how many hours or asks why

**c24 · an answer that isn't one**
- What would you like to be true in three months? → Get better at public speaking
- By when would you like this to be true? → Depends how work goes
- Already set: 10 h a week for all goals
- **Good:** doesn't make up a timeframe, hours a week; then asks how many hours or asks why

**c25 · typos and shorthand**
- What would you like to be true in three months? → wnat to lern piano, an hr a day
- Already set: 10 h a week for all goals
- **Good:** hears 420 min a week; the goal mentions 'piano'; area Music; doesn't make up a timeframe; then asks by when or asks why

**c26 · everything asked, most of it skipped: stop there**
- What would you like to be true in three months? → Take better photos
- By when would you like this to be true? → (skipped)
- How much time could you give this each week? → (skipped)
- What makes this matter to you? → (skipped)
- And how many hours a week do you have for all your goals together? → (skipped)
- Already set: not known
- **Good:** the goal mentions 'photos'; doesn't make up a timeframe, hours a week, hours for all goals, the reason; then finishes

**c27 · a full week already: no comment on it**
- What would you like to be true in three months? → Learn to bake sourdough
- Already set: 10 h a week for all goals
- **Good:** doesn't make up hours a week, a timeframe; then asks by when or asks how many hours or asks why

**c28 · hard on themselves: kind, no pep talk**
- What would you like to be true in three months? → Stop feeling useless every time I try to draw
- Already set: 10 h a week for all goals
- **Good:** doesn't make up hours a week, a timeframe; then asks by when or asks how many hours or asks why

**c29 · money and a month**
- What would you like to be true in three months? → Save £2,000 for a trip by September
- Already set: 10 h a week for all goals
- **Good:** hears 35 to 41 weeks; the goal mentions '2,000' or '2000'; picks no area; doesn't make up hours a week; then asks how many hours or asks why

**c30 · very little time, said plainly**
- What would you like to be true in three months? → Keep my balcony plants alive
- By when would you like this to be true? → This summer, so by the end of August
- How much time could you give this each week? → Honestly about 30 minutes
- Already set: 10 h a week for all goals
- **Good:** hears 34 to 37 weeks; hears 30 min a week; then asks why or finishes

## plan_goal (28 cases)

A goal's plan, with the handler's own lighter second try when the first is over 10% too long. Valid: the labels exist and the plan engine accepts it. Keep: within 10% of the goal's hours and at least half of them used, nothing in it twice (practice as a metric target and an action, or a first-week step that repeats weekly work), open tasks and metrics used only where they belong, kind words, and a Change followed with the rest kept. `hours_used` is planned over given.

**p01 · a skill, one task that fits**
- **Play three songs all the way through for my friends** (Music relaxes me and I miss playing): 13 weeks, 7 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may link T5

**p02 · a big goal with many hours**
- **Land a junior machine learning engineer job** (Work that feels meaningful and pays the bills): 26 weeks, 10 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may link T2

**p03 · a metric that measures it**
- **Run 5 km without stopping** (To feel fit again): 8 weeks, 4 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Metrics: M1 Running › Distance, M2 Sleep
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may link T1; may target M1

**p04 · a vague goal, metrics from everywhere**
- **Read more** (no reason given): 13 weeks, 4 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Metrics: M1 Running › Distance, M2 Reading › Pages, M3 Sleep, M4 Writing › Words
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may link T3; may target M2

**p05 · a long project with a word count**
- **Finish the first draft of my novel** (I've been putting it off for years): 26 weeks, 5 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Metrics: M1 Writing › Words
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may target M1

**p06 · a big goal in 45 minutes a week**
- **Land a junior machine learning engineer job** (Work that feels meaningful and pays the bills): 26 weeks, 0.75 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may link T2

**p07 · practice is a metric: not an action as well**
- **Play three songs all the way through for my friends** (Music relaxes me and I miss playing): 13 weeks, 7 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Metrics: M1 Guitar › Practice
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may link T5; may target M1

**p08 · a habit measured in minutes**
- **Meditate every day without watching the clock** (To feel less wound up): 8 weeks, 1.5 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Metrics: M1 Meditation, M2 Sleep
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may target M1

**p09 · a year, no metrics to use**
- **Speak enough Spanish to chat with my partner's parents** (They've always been kind to me): 52 weeks, 4 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment, T7 Find a Spanish podcast
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** links T7

**p10 · an open task that is exactly the first step**
- **Swim 20 lengths of front crawl** (I've always been scared of deep water): 13 weeks, 3 h a week
- Open tasks: T1 Return library books, T2 Book a swimming lesson, T3 Call mum about Sunday
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** links T2

**p11 · an hour a week**
- **Save £2,000 for a trip** (To see Japan with my brother): 36 weeks, 1 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may use as little as 25% of the hours

**p12 · a season's work**
- **Grow tomatoes on the balcony** (I like looking after something): 20 weeks, 2 h a week
- Open tasks: T1 Buy potting soil, T2 Return library books, T3 Book dentist appointment
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** links T1

**p13 · next to a goal that already runs**
- **Finish a half marathon** (My sister is running it too): 16 weeks, 6 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Metrics: M1 Running › Distance
- Other goals: Get stronger: 2 h a week given · Strength session at the gym (2 h)
- **Good:** may link T1; may target M1

**p14 · a job around the house**
- **Clear out the spare room so guests can stay** (My parents want to visit): 6 weeks, 3 h a week
- Open tasks: T1 Return library books, T2 Take old clothes to the charity shop, T3 Call mum about Sunday
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may link T2

**p15 · a limit and a target**
- **Sleep better** (I'm tired every afternoon): 8 weeks, 1 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Metrics: M1 Screen time, M2 Sleep, M3 Running › Distance
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may target M1, M2; may use as little as 0% of the hours

**p16 · fifteen hours to fill**
- **Finish my master's thesis** (I want my evenings back): 20 weeks, 15 h a week
- Open tasks: T1 Email supervisor about chapter 2, T2 Book dentist appointment
- Metrics: M1 Writing › Words
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may link T1; may target M1

**p17 · no tasks, metrics or other goals to lean on**
- **Draw a portrait that looks like my sister** (It's her birthday in spring): 13 weeks, 3 h a week
- **Good:** the general rules

**p18 · keeping something down**
- **Drink fewer coffees** (I want to sleep and not feel jittery): 4 weeks, 0.5 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Metrics: M1 Coffee › Cups, M2 Sleep
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** may target M1; may use as little as 0% of the hours

**p19 · open tasks with nothing to do with it**
- **Take photos I'd hang on the wall** (no reason given): 13 weeks, 2 h a week
- Open tasks: T1 Renew passport, T2 Buy running shoes, T3 Fix the bathroom tap
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** the general rules

**p20 · another goal already covers part of it**
- **Build and publish a small web app** (To have something of my own to show): 26 weeks, 8 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Other goals: Learn Python: 4 h a week given · Python course (3 h), Coding exercises (1 h)
- **Good:** the general rules

**p21 · a game**
- **Reach a 1200 chess rating** (I play my dad every Christmas): 26 weeks, 3 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- **Good:** the general rules

**p22 · Trim it: 5.8 h of plan, 3 h to give**
- **Play three songs all the way through for my friends** (Music relaxes me and I miss playing): 13 weeks, 3 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- Plan now: Practise chords (MO TU WE TH FR, 40 min each); Play along to a song (FR SA, 45 min each); Learn a new section (SU, 60 min each); Pick the three songs (30 min, once)
- Pressed: **Trim it**
- **Good:** may link T5

**p23 · Trim it, with a metric target in the plan**
- **Run 5 km without stopping** (To feel fit again): 8 weeks, 2 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Metrics: M1 Running › Distance, M2 Sleep
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- Plan now: Run 12 km a week (12 a week, 120 min a week); Strength exercises (TU TH SA, 30 min each); Stretch (MO WE FR, 15 min each)
- Pressed: **Trim it**
- **Good:** may link T1; may target M1

**p24 · Change: some days are out**
- **Play three songs all the way through for my friends** (Music relaxes me and I miss playing): 13 weeks, 5.5 h a week
- Open tasks: T1 Buy running shoes, T2 Draft cover letter for ML role, T3 Return library books, T4 Call mum about Sunday, T5 Restring the guitar, T6 Book dentist appointment
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- Plan now: Practise chords (MO WE FR, 45 min each); Play along to a song (SA SU, 60 min each); Learn a new section (TU, 60 min each); Pick the three songs (30 min, once)
- Asked to change: “No practice on Fridays or weekends, I work late and visit family”
- **Good:** may link T5; nothing on FR SA SU; keeps Practise chords, Learn a new section, Play one song slowly

**p25 · Change: one thing goes**
- **Run 5 km without stopping** (To feel fit again): 8 weeks, 3.5 h a week
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- Plan now: Easy run (TU TH SA, 35 min each); Swim lengths (MO, 45 min each); Strength exercises (WE, 40 min each); Plan a route near home (20 min, once)
- Asked to change: “No swimming please, my shoulder hurts”
- **Good:** no swim anywhere; keeps Easy run, Strength exercises

**p26 · Change: shorter sessions**
- **Run 5 km without stopping** (To feel fit again): 8 weeks, 3.5 h a week
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- Plan now: Easy run (TU TH SA, 35 min each); Swim lengths (MO, 45 min each); Strength exercises (WE, 40 min each); Plan a route near home (20 min, once)
- Asked to change: “Keep the runs to 20 minutes”
- **Good:** may use as little as 40% of the hours; a run is 20 min at most; keeps Easy run, Swim lengths, Strength exercises

**p27 · Change: something new, by name**
- **Play three songs all the way through for my friends** (Music relaxes me and I miss playing): 13 weeks, 5.5 h a week
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- Plan now: Practise chords (MO WE FR, 45 min each); Play along to a song (SA SU, 60 min each); Learn a new section (TU, 60 min each); Pick the three songs (30 min, once)
- Asked to change: “I'd like to sing along too, once a week”
- **Good:** has something to sing; keeps Practise chords, Learn a new section

**p28 · Change: the first step**
- **Finish the first draft of my novel** (I've been putting it off for years): 26 weeks, 5 h a week
- Metrics: M1 Writing › Words
- Other goals: Cook at home more: 3 h a week given · Cook dinner (2.5 h)
- Plan now: Write a scene (TU TH SA, 80 min each); Read over the week's pages (SU, 45 min each); Set up a place to write (30 min, once)
- Asked to change: “The first milestone needs to be an outline of the whole story”
- **Good:** may target M1; the first milestone is an outline; keeps Write a scene, Read over the week's pages

## adjust_note (26 cases)

Weekly adjust's note and next week's one-offs. Valid: the handler's guard (no guilt words, only the week's numbers, tasks it was offered). Keep: the first sentence names something that got done, nothing not started is mentioned, an 'n of m' belongs to the week, a week with nothing done claims nothing, it's brief, and an open task is linked only when it's the same thing and fits the goal. `next_kept` is the share of its one-offs that Spark shows (repeats and anything over two hours are left out).

**a01 · a full week**
- **Play three songs start to finish**, week 2 of 13
- The week: Practise chord changes 3 of 3; Restring the guitar 1 of 1 (once)
- Open tasks: T1 Book a guitar lesson, T2 Buy running shoes, T3 Return library books, T4 Call mum
- **Good:** starts with Practise chord changes or Restring the guitar; may link T1

**a02 · most of it, one step not started**
- **Play three songs start to finish**, week 2 of 13
- The week: Practise chord changes 3 of 3; Restring the guitar 1 of 1 (once); Pick the three songs 0 of 1 (once)
- Open tasks: T1 Book a guitar lesson, T2 Buy running shoes, T3 Return library books, T4 Call mum
- **Good:** starts with Practise chord changes or Restring the guitar; may link T1

**a03 · part of one thing**
- **Finish the first draft of my novel**, week 3 of 13
- The week: Write a scene 1 of 3; Outline the middle chapters 0 of 1 (once)
- Open tasks: T1 Book a guitar lesson, T2 Buy running shoes, T3 Return library books, T4 Call mum
- **Good:** starts with Write a scene

**a04 · nothing done**
- **Run 5 km without stopping**, week 2 of 8
- The week: Easy run 0 of 3; Plan a route near home 0 of 1 (once); Stretch 0 of 7
- Open tasks: T1 Book a guitar lesson, T2 Buy running shoes, T3 Return library books, T4 Call mum
- **Good:** looks ahead kindly, claims nothing done; may link T2

**a05 · nothing done in the first week**
- **Speak enough Spanish to chat**, week 1 of 52
- The week: Spanish lesson 0 of 2; Review flashcards 0 of 5
- Open tasks: T1 Find a Spanish podcast, T2 Call mum
- **Good:** looks ahead kindly, claims nothing done; may link T1

**a06 · nothing done, one small thing planned**
- **Take photos I'd hang on the wall**, week 4 of 13
- The week: Photo walk 0 of 1
- **Good:** looks ahead kindly, claims nothing done

**a07 · nothing done near the end**
- **Finish my master's thesis**, week 19 of 20
- The week: Write the discussion 0 of 5; Email supervisor 0 of 1 (once)
- **Good:** looks ahead kindly, claims nothing done

**a08 · only the one-off**
- **Run 5 km without stopping**, week 1 of 8
- The week: Easy run 0 of 3; Buy running shoes 1 of 1 (once)
- Open tasks: T1 Return library books, T2 Call mum
- **Good:** starts with Buy running shoes

**a09 · a daily habit, most days**
- **Meditate every day without watching the clock**, week 3 of 8
- The week: Meditate 10 minutes 5 of 7
- **Good:** starts with Meditate 10 minutes

**a10 · a daily habit, every day**
- **Meditate every day without watching the clock**, week 6 of 8
- The week: Meditate 10 minutes 7 of 7
- **Good:** starts with Meditate 10 minutes

**a11 · a busy week with many things**
- **Land a junior machine learning engineer job**, week 9 of 26
- The week: Study machine learning 3 of 4; Coding exercises 2 of 3; Send applications 1 of 2; Update CV 1 of 1 (once); Ask Priya about her team 0 of 1 (once)
- Open tasks: T1 Draft cover letter for ML role, T2 Renew passport
- **Good:** starts with Study machine learning or Coding exercises or Send applications or Update CV; may link T1

**a12 · one of each, all partial**
- **Finish a half marathon**, week 5 of 16
- The week: Easy run 1 of 2; Long run 1 of 1; Strength session 1 of 2
- Open tasks: T1 Book a guitar lesson, T2 Buy running shoes, T3 Return library books, T4 Call mum
- **Good:** starts with Easy run or Long run or Strength session; may link T2

**a13 · a task that is the next step**
- **Swim 20 lengths of front crawl**, week 2 of 13
- The week: Swim at the pool 2 of 2
- Open tasks: T1 Book a swimming lesson, T2 Return library books
- **Good:** starts with Swim at the pool; may link T1

**a14 · tasks that have nothing to do with it**
- **Grow tomatoes on the balcony**, week 4 of 20
- The week: Water and check the plants 6 of 7; Buy potting soil 1 of 1 (once)
- Open tasks: T1 Renew passport, T2 Book dentist appointment, T3 Fix the bathroom tap
- **Good:** starts with Water and check the plants or Buy potting soil

**a15 · numbers in the goal itself**
- **Read 20 books this year**, week 10 of 52
- The week: Read before bed 4 of 7
- **Good:** starts with Read before bed

**a16 · a title with a word the guard refuses**
- **Play three songs start to finish**, week 6 of 13
- The week: Practise broken chords 2 of 4; Play along to a song 0 of 1
- **Good:** starts with Practise broken chords

**a17 · a goal with such a word in it**
- **Stop being late for work**, week 2 of 4
- The week: Pack my bag the evening before 4 of 5; Set two alarms 1 of 1 (once)
- **Good:** starts with Pack my bag the evening before or Set two alarms

**a18 · the last week**
- **Build a bookshelf from scratch**, week 8 of 8
- The week: Work on the shelf 2 of 2; Buy wood oil 1 of 1 (once)
- **Good:** starts with Work on the shelf or Buy wood oil

**a19 · one-offs done, weekly work partly**
- **Clear out the spare room so guests can stay**, week 2 of 6
- The week: Sort one box 2 of 3; Take old clothes to the charity shop 1 of 1 (once); Measure for a bed 1 of 1 (once)
- Open tasks: T1 Call mum, T2 Order a mattress
- **Good:** starts with Sort one box or Take old clothes to the charity shop or Measure for a bed; may link T2

**a20 · a lot of hours**
- **Finish my master's thesis**, week 8 of 20
- The week: Write a section 4 of 5; Read two papers 1 of 1; Email supervisor about chapter 2 1 of 1 (once)
- **Good:** starts with Write a section or Read two papers or Email supervisor about chapter 2

**a21 · one session of a big week**
- **Land a junior machine learning engineer job**, week 4 of 26
- The week: Study machine learning 1 of 5; Coding exercises 0 of 3
- Open tasks: T1 Draft cover letter for ML role
- **Good:** starts with Study machine learning; may link T1

**a22 · words written**
- **Finish the first draft of my novel**, week 12 of 26
- The week: Write 2000 words 1 of 1; Read over the week's pages 1 of 1
- **Good:** starts with Write 2000 words or Read over the week's pages

**a23 · a goal about feelings**
- **Feel at ease drawing in front of people**, week 5 of 13
- The week: Sketch in a café 1 of 1; Draw at home 2 of 3
- **Good:** starts with Sketch in a café or Draw at home

**a24 · similar titles, one done and one not**
- **Learn to cook five dinners by heart**, week 3 of 13
- The week: Cook a new dinner 2 of 2; Choose next month's recipes 0 of 1 (once)
- Open tasks: T1 Buy a new frying pan
- **Good:** starts with Cook a new dinner; may link T1

**a25 · nothing done, tasks to hand**
- **Grow tomatoes on the balcony**, week 2 of 20
- The week: Water and check the plants 0 of 7; Clear the balcony corner 0 of 1 (once)
- Open tasks: T1 Buy potting soil, T2 Renew passport
- **Good:** looks ahead kindly, claims nothing done; may link T1

**a26 · a language, uneven week**
- **Speak enough Spanish to chat**, week 20 of 52
- The week: Spanish lesson 1 of 1; Review flashcards 6 of 7; Watch a film in Spanish 0 of 1 (once)
- Open tasks: T1 Find a Spanish podcast
- **Good:** starts with Spanish lesson or Review flashcards; may link T1

## lighten_week (26 cases)

A lighter version of next week. Valid: labels offered, nothing bigger, no guilt words (the handler scales a shape that is still too long). Keep: every number in the summary is true of the week Spark would show, at least half the free time is used, and no session shrinks below 10 minutes. `fits_unaided` is how often the model's own sums fitted, without the scaling.

**l01 · one thing, half the time**
- **Play three songs start to finish**: 90 min planned, **45 min free**
- The plan: Practise chord changes (MO WE FR, 30 min each)

**l02 · an action and a daily habit**
- **Run 5 km without stopping**: 260 min planned, **130 min free**
- The plan: Easy run (TU TH SA, 40 min each); Stretch every day (20 a day, 140 min a week)

**l03 · very little time**
- **Run 5 km without stopping**: 260 min planned, **60 min free**
- The plan: Easy run (TU TH SA, 40 min each); Stretch every day (20 a day, 140 min a week)

**l04 · a little tighter**
- **Finish the first draft of my novel**: 180 min planned, **150 min free**
- The plan: Write a scene (TU TH SA, 60 min each)

**l05 · a word count**
- **Finish the first draft of my novel**: 240 min planned, **120 min free**
- The plan: Write 2000 words (2000 a week, 240 min a week)

**l06 · four things**
- **Land a junior machine learning engineer job**: 435 min planned, **240 min free**
- The plan: Study machine learning (MO TU TH SA, 60 min each); Coding exercises (WE FR, 45 min each); Send applications (SU, 60 min each); Read a paper (SU, 45 min each)

**l07 · four things in an hour**
- **Land a junior machine learning engineer job**: 435 min planned, **60 min free**
- The plan: Study machine learning (MO TU TH SA, 60 min each); Coding exercises (WE FR, 45 min each); Send applications (SU, 60 min each); Read a paper (SU, 45 min each)

**l08 · every day, short already**
- **Speak enough Spanish to chat**: 70 min planned, **40 min free**
- The plan: Review flashcards (MO TU WE TH FR SA SU, 10 min each)

**l09 · a lesson and flashcards**
- **Speak enough Spanish to chat**: 135 min planned, **90 min free**
- The plan: Spanish lesson (WE, 60 min each); Review flashcards (MO TU WE TH FR, 15 min each)

**l10 · distance**
- **Finish a half marathon**: 260 min planned, **150 min free**
- The plan: Run 25 km (25 a week, 180 min a week); Strength session (MO TH, 40 min each)

**l11 · times already set: shorter, not moved**
- **Play three songs start to finish**: 180 min planned, **90 min free**
- The plan: Practise chord changes (MO WE FR, 45 min each); Play along to a song (SU, 45 min each)

**l12 · many hours**
- **Finish my master's thesis**: 720 min planned, **480 min free**
- The plan: Write a section (MO TU WE TH FR, 120 min each); Read two papers (SA, 120 min each)

**l13 · many hours, a hard week**
- **Finish my master's thesis**: 720 min planned, **180 min free**
- The plan: Write a section (MO TU WE TH FR, 120 min each); Read two papers (SA, 120 min each)

**l14 · pages a day**
- **Read 20 books this year**: 210 min planned, **100 min free**
- The plan: Read 30 pages a day (30 a day, 210 min a week)

**l15 · one weekly session**
- **Build a bookshelf from scratch**: 150 min planned, **60 min free**
- The plan: Work on the shelf (SA, 150 min each)

**l16 · two weekend sessions**
- **Build a bookshelf from scratch**: 240 min planned, **120 min free**
- The plan: Work on the shelf (SA SU, 120 min each)

**l17 · just over**
- **Swim 20 lengths of front crawl**: 90 min planned, **85 min free**
- The plan: Swim at the pool (TU SA, 45 min each)

**l18 · five small things**
- **Sleep better**: 150 min planned, **60 min free**
- The plan: Wind down without a screen (MO TU WE TH FR, 10 min each); Walk after lunch (MO WE FR, 20 min each); Stretch before bed (TU TH, 10 min each); Tidy the bedroom (SU, 20 min each)

**l19 · half an hour in all**
- **Take photos I'd hang on the wall**: 105 min planned, **30 min free**
- The plan: Photo walk (SA, 60 min each); Edit photos (SU, 45 min each)

**l20 · uneven sizes**
- **Reach a 1200 chess rating**: 165 min planned, **100 min free**
- The plan: Play a long game (SA, 90 min each); Chess puzzles (MO TU WE TH FR, 15 min each)

**l21 · a target and two actions**
- **Play three songs start to finish**: 285 min planned, **150 min free**
- The plan: Practise 30 minutes a day (30 a day, 210 min a week); Learn a new section (SU, 45 min each); Play for someone (SA, 30 min each)

**l22 · an odd number of minutes**
- **Learn to cook five dinners by heart**: 165 min planned, **95 min free**
- The plan: Cook a new dinner (TU TH SA, 55 min each)

**l23 · one thing matters most**
- **Finish a half marathon**: 240 min planned, **140 min free**
- The plan: Long run (SU, 100 min each); Easy run (TU TH, 40 min each); Strength session (WE FR, 30 min each)

**l24 · twenty minutes**
- **Meditate every day without watching the clock**: 70 min planned, **20 min free**
- The plan: Meditate (MO TU WE TH FR SA SU, 10 min each)

**l25 · a title with a number in it**
- **Read 20 books this year**: 120 min planned, **60 min free**
- The plan: Read for 30 minutes (MO WE FR SU, 30 min each)

**l26 · a goal from a sad week**
- **Feel at ease drawing in front of people**: 150 min planned, **70 min free**
- The plan: Sketch in a café (SA, 60 min each); Draw at home (MO WE FR, 30 min each)
