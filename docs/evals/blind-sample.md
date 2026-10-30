# Blind sample (P2-24)

The same inputs, answered by each model, in shuffled order; which model wrote which is in `blind-key.json` (don't peek). Tick `[x]` every answer you'd be glad to see in Spark, leave the rest. Answers that failed validation aren't shown (Spark would never show them either). Then ask Claude to run `scripts/eval.py report`.

## sketch_trackers

### s04

> **text:** Call my parents once a week, on Sundays  
> **areas:** none yet  

- [ ] **A:** Personal: Call Parents (weekly [7]: Done boolean)
- [ ] **B:** Personal: Call parents (weekly [7]: Call made boolean)
- [ ] **C:** Family: Call Parents (weekly [7]: Calls number (h))

### s07

> **text:** Gym on Monday, Wednesday and Friday, and note what I trained  
> **areas:** none yet  

- [ ] **A:** Fitness: Gym (days [1, 3, 5]: Trained text)
- [ ] **B:** Health: Gym (days [1, 3, 5]: Workout details text)
- [ ] **C:** Fitness: Gym (days [1, 3, 5]: Workout text)

### s10

> **text:** Track what I spend on takeaways whenever I order one  
> **areas:** none yet  

- [ ] **A:** Food: Takeaway Order (whenever: Cost number (currency))
- [ ] **B:** Finance: Takeaways (whenever: Amount number (€))
- [ ] **C:** Finance: Takeaway Spending (whenever: Cost number ($))

### s16

> **text:** Practise piano on weekdays  
> **areas:** none yet  

- **A:** (didn't validate)
- [ ] **B:** Music: Practise piano (days [1, 2, 3, 4, 5]: Practice time duration)
- [ ] **C:** Music: Piano Practice (days [1, 2, 3, 4, 5]: Practice duration)

### s19

> **text:** Steps every day, aiming for 10,000  
> **areas:** none yet  

- [ ] **A:** Health: Steps (daily: Steps number)
- [ ] **B:** Health: Steps (daily: Steps number (steps))
- [ ] **C:** Health: Steps (daily: Steps number (steps))

### s28

> **text:** Write 500 words a day for my novel  
> **areas:** none yet  

- [ ] **A:** Writing: Word Count (daily: Words number (words))
- [ ] **B:** Writing: Novel Writing (daily: Word Count number (words))
- [ ] **C:** Writing: Word Count (daily: Words number (words))

## think_question

### t01

> **entry:** Long day. The release slipped again and I stayed late fixing a test that turned out to be flaky, not broken. I'm tired but weirdly calm about it.  
> **turns:** None yet: this is the first question.  

- [ ] **A:** What does this strange calm feel like in your body?
- [ ] **B:** What does this calmness feel like in your body, and how does it differ from your usual reaction to a stressful day?
- [ ] **C:** Why does staying calm feel easier than feeling frustrated right now?

### t07

> **entry:** Mum called. She sounded older. We talked about the garden for twenty minutes and nothing else, and somehow that was nice.  
> **turns:** None yet: this is the first question.  

- [ ] **A:** Why did talking only about the garden feel like something you needed right now?
- [ ] **B:** What felt nice about just talking about the garden?
- [ ] **C:** What was it about the conversation being just about the garden that made it feel nice to you?

### t10

> **entry:** Rainy Sunday. Baked bread, the starter is finally lively. Did nothing useful and don't feel bad about it, which is new.  
> **turns:** None yet: this is the first question.  

- [ ] **A:** What does "not feeling bad" feel like in this moment?
- [ ] **B:** What does it feel like to not feel bad about doing nothing useful, and is that a change for you?
- [ ] **C:** How does feeling good about doing nothing change your relationship with your time?

### t16

> **entry:** Good day. Shipped the small fix, went climbing, ate properly. I want to remember that days like this exist.  
> **turns:** None yet: this is the first question.  

- [ ] **A:** What made today's climbing experience feel so significant that you want to remember it for a long time?
- [ ] **B:** What does remembering days like this feel like for you?
- [ ] **C:** What did it feel like to remember that these good days actually exist?

### t19

> **entry:** Sam and I argued about money again. Not a big fight, the same small one we always have.  
> **turns:** None yet: this is the first question.  

- [ ] **A:** What does this recurring pattern of small arguments feel like?
- [ ] **B:** What was it about the argument that felt "the same" to you, rather than something new or different?
- [ ] **C:** What part of that usual argument felt different to you today?

### t25

> **entry:** Visited the old school for the reunion. The corridors were tiny.  
> **turns:** Q: Who did you hope to see there? A: Honestly, Mr Hale, the physics teacher. He wasn't there. Q: What would you have said to him? A: That the thing he said about being allowed to be wrong stuck.  

- [ ] **A:** Why does his absence feel so heavy for you now?
- [ ] **B:** What does that lingering thought about being allowed to be wrong feel like?
- [ ] **C:** What did it mean to you that Mr. Hale's words still stuck with you, even years later?

## distill_journal

### d01

> **entry:** Grocery shopping, laundry, watched two episodes of a crime show. Early night.  
> **items:** 1. note: Guitar practice - Practise new pieces at 60 bpm with the metronome until three clean runs in a row, then raise the tempo by 4 bpm. 2. source: Sourdough - Bread made by fermenting dough with wild yeast and lactic acid bacteria. 3. source: Circadian rhythm - A roughly 24-hour cycle in physiology and behaviour, set mainly by light.  
> **already:** Nothing yet.  

- [ ] **A:** note: Laundry routine — Consider implementing a regular laundry schedule to save time. | idea: Crime show analysis — Analyze the storytelling techniques and character development in the show. | note: Early nights — Reflect on the benefits of going to bed early and establish a consistent bedtime routine. → [3]
- [ ] **B:** note: Routine tasks completed today — Completed household chores and grocery runs before an early bedtime. | idea: Crime show viewing habit — Consider the impact of binge-watching on sleep patterns. → [3]
- [ ] **C:** note: Early night routine — Grocery shopping, laundry, and crime shows filled the quiet hours. → [3] | idea: Crime show analysis — Watch another episode to see if recurring characters or plot points emerge.

### d04

> **entry:** The rye starter smelled sour like vinegar after I forgot to feed it. Fed it twice and it smells like yoghurt again. Idea: keep a feeding log and see how the sourness tracks the kitchen temperature.  
> **items:** 1. source: Sourdough - Bread made by fermenting dough with wild yeast and lactic acid bacteria. 2. idea: Search my own notes - Retrieve passages from my own notes and let a small model answer from them, citing where it came from.  
> **already:** Nothing yet.  

- [ ] **A:** idea: Log sourness vs kitchen temp — Track how the starter's smell changes with temperature and feeding frequency. → [1] | note: Yeast reacts to neglect — Unfed dough turns sour; regular feeding restores a yoghurt-like scent.
- [ ] **B:** idea: Track starter feeding vs. kitchen temp — Experimenting with a feeding log to see how kitchen temperature affects starter sourness.
- [ ] **C:** idea: Feeding Log Experiment — Track feeding schedule and sourness to see temperature's effect. → [1] | note: Rye Starter Sensitivity — Temperature affects sourness of rye starter, likely due to bacteria.

### d07

> **entry:** Realised my Spanish flashcards only test reading, never speaking, which is why I freeze in conversation. Going to record myself saying each card out loud.  
> **items:** 1. note: Spanish phrases - Phrases for ordering food and asking directions; practise saying them aloud. 2. note: Flashcards before bed - Reviewing flashcards in the evening seems to stick better than in the morning. 3. note: Leitner boxes on paper - Five boxes of cards: right moves a card up, wrong sends it back to box one. 4. source: Spaced repetition - Reviewing material at increasing intervals to exploit the spacing effect.  
> **already:** Nothing yet.  

- [ ] **A:** note: Speaking practice with flashcards — Recording myself saying each card out loud to improve speaking skills. → [1] | idea: Create speaking flashcards — Designing flashcards with speaking prompts to practice conversational skills. → [4]
- [ ] **B:** note: Record speaking Spanish — Recording myself saying flashcards out loud fixes the reading-only gap. → [1, 2] | idea: Speak while reviewing cards — Try reciting each card aloud immediately after checking it. → [3]
- [ ] **C:** idea: Record self speaking Spanish — Recording pronunciation for each flashcard might help bridge the gap between reading and speaking. → [1] | note: Speaking practice needed for Spanish — Current flashcard methods only test reading comprehension, not conversational ability.

### d16

> **entry:** Built a tiny prototype that answers questions from my notes with citations. Keyword search found exact names, vectors found the vague stuff, and combining them was clearly better. The small model makes things up less when the passages are short.  
> **items:** 1. idea: Search my own notes - Retrieve passages from my own notes and let a small model answer from them, citing where it came from. 2. idea: Rank my reading list - Embed saved articles and rank the unread ones by how close they are to this week's writing. 3. source: Spaced repetition - Reviewing material at increasing intervals to exploit the spacing effect.  
> **already:** Nothing yet.  

- [ ] **A:** note: Keyword + vector search combo works — Combining keyword searching with vector search provided better results for note retrieval. → [1] | note: Small model accuracy on short text — A smaller model appears to generate fewer fabrications when the source passages are brief.
- [ ] **B:** idea: Hybrid search for notes — Combine keyword and vector search to answer questions while minimizing hallucinations. → [1] | note: Small models are honest — Tiny models make fewer things up when the source text is short.
- [ ] **C:** idea: Prototype Improvements — Consider adding more features to the prototype, such as handling more complex queries or integrating with other tools. | note: Model Limitations — The small model makes things up less when passages are short, but still has limitations. → [1] | note: Keyword Search — Keyword search found exact names, which was helpful for the prototype.

### d25

> **entry:** Thought more about the postcard idea. Still like it.  
> **items:** 1. idea: Search my own notes - Retrieve passages from my own notes and let a small model answer from them, citing where it came from.  
> **already:** - A daily postcard from past notes - Pick notes I haven't opened in months  

- [ ] **A:** note: Postcard idea still feels right — The concept of using postcards for communication remains appealing.
- [ ] **B:** (nothing proposed)
- [ ] **C:** idea: Postcard Content Formula — Use a model to generate passages from past notes, citing sources. → [1] | note: Postcard Idea Persistence — Still interested in pursuing the postcard idea.

### d28

> **entry:** Busy one. Morning: twenty minutes of guitar, and the eyes-closed trick worked again. Afternoon: pitched the offsite plan; people liked a walking session instead of a talk. Evening: noticed I always sleep better after playing guitar, maybe because it winds me down.  
> **items:** 1. note: Guitar practice - Practise new pieces at 60 bpm with the metronome until three clean runs in a row, then raise the tempo by 4 bpm. 2. note: Metronome ladder - Start the hard bar at 50 bpm, play it clean twice, click up by 2; stop when it gets sloppy. 3. topic: Work and career - Projects, leading a team, and what I want from work. 4. source: Circadian rhythm - A roughly 24-hour cycle in physiology and behaviour, set mainly by light. 5. idea: Light in the morning - Ten minutes outside right after waking to shift the body clock earlier.  
> **already:** Nothing yet.  

- [ ] **A:** note: Guitar and sleep — Playing guitar consistently helps me sleep better. | idea: Walking sessions — Organize walking sessions as an alternative to talks for team meetings. → [3]
- [ ] **B:** note: Guitar winds down sleep — Playing guitar consistently makes me fall asleep faster in the evening. → [1, 4] | idea: Walking offsite sessions — Let's try leading team meetings as walks instead of sitting talks. → [3]
- [ ] **C:** note: Guitar helps with winding down — Playing guitar seems to improve sleep quality afterward. | idea: Walking session for offsite — Consider making future meetings more active by incorporating walking. → [3]

## companion_note

### n04

> **facts:** It's Thursday. Today: Sleep 7.5 h. Finished today: Book dentist. Days with something this week, per tracker: Sleep on 4.  

- [ ] **A:** You slept 7.5 hours and finished booking your dentist appointment.
- [ ] **B:** You found 7.5 h of sleep today. Thinking of you this Thursday.
- [ ] **C:** You got 7.5 hours of sleep last night, which is a good amount of rest to start the day.

### n07

> **facts:** It's Sunday. Today: Mood 2 of 5. Days with something this week, per tracker: Mood on 5.  

- [ ] **A:** Mood tracker, 2 of 5.
- [ ] **B:** Your Mood was 2 of 5 today. Be gentle with yourself this Sunday.
- [ ] **C:** Your mood was 2 out of 5 today, and you've kept it up on 5 days this week.

### n16

> **facts:** It's Tuesday. Today: Steps 8200 steps, Distance 6 km. Days with something this week, per tracker: Walk on 2.  

- [ ] **A:** You took 8200 steps today, covering a nice 6 km.
- [ ] **B:** You walked 6 km and took 8200 steps today.
- [ ] **C:** You took a 6km walk today. Your Walk on tracker has been active for 2 days this week.

### n22

> **facts:** It's Monday. Today: Strength 5 of 5. Days with something this week, per tracker: Climb on 1.  

- [ ] **A:** You completed all 5 strength exercises today, a solid finish to your routine.
- [ ] **B:** Strength at 5 of 5 today. Climb on 1 was noted in the tracker.
- [ ] **C:** Strength reached 5 of 5 today, and you climbed once this week.

### n25

> **facts:** It's Thursday. Today: Piano 40 min. Yesterday: Piano 30 min. Days with something this week, per tracker: Piano on 4.  

- [ ] **A:** Piano, you've played for 40 min today, and for 30 min yesterday, a consistent practice.
- [ ] **B:** Piano for 40 min today. That was a gentle focus on your practice.
- [ ] **C:** You played your piano for 40 minutes today after playing it for 30 minutes yesterday.

### n28

> **facts:** It's Sunday. Yesterday: Sleep 9 h; Mood 4 of 5. Days with something this week, per tracker: Sleep on 6, Mood on 6.  

- [ ] **A:** You slept well yesterday, 9 hours of rest. Your mood was 4 out of 5, a good balance to carry into the day.
- [ ] **B:** Sleep 9 h was a quiet rest, and your mood 4 of 5 felt calm yesterday.
- [ ] **C:** Yesterday, your Sleep was 9 h and your Mood was 4 of 5.
