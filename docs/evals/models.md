# Model evals per task (P2-24)

Written 2026-12-27 10:20 UTC by `backend/scripts/eval.py report` from `docs/evals/runs/`. Each case is asked the way the worker asks: the task's prompt, schema, temperature and token budget, one retry with the error. Valid = passed the production validators (after the retry); keep = valid and every property true (tests/evals/tasks.py and goal_tasks.py say what each task checks). In P2-24 the challengers ran every third case unless noted, so compare them with qwen on the same cases (the 'same cases' rows); the goal tasks (P3-15) ran every case on both models.

## link_judge

Candidates labelled by topic group. The production thresholds pick the suggestions; they must all be in-group, and one must be found when an in-group candidate exists.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `qwen3.5:4b` | 30 | 30/30 (100%) | 30/30 (100%) | 28/30 (93%) | agreement 0.80 | 68 | 155 |
| `qwen3.5:4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) | agreement 0.84 | 54 | 157 |
| `gemma4:e4b` | 10 | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) | agreement 0.86 | 39 | 138 |
| `llama3.1:8b` | 10 | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) | agreement 0.84 | 69 | 146 |

Properties (valid answers):

- `qwen3.5:4b`: suggestions_right 28/30, found_one 30/30
- `gemma4:e4b`: suggestions_right 9/10, found_one 10/10
- `llama3.1:8b`: suggestions_right 9/10, found_one 10/10

<details><summary>Every answer</summary>

**attention-is-all-you-need**

- `qwen3.5:4b` (176 s, keep): 1 ✓ strong: Both discuss using pre-trained models and retrieval mechanisms for knowledge-intensive tasks.; 2 ✗ weak: Neither item shares a specific subject or method with the Transformer architecture.; 3 ✓ strong: This idea proposes using Transformer embeddings to rank reading list items by topic similarity.; 4 ✓ some: This idea suggests combining dense vector retrieval with keyword search for note searching.; 5 ✗ weak: Neither item shares a specific subject or method with the Transformer architecture.; 6 ✗ weak: Neither item shares a specific subject or method with the Transformer architecture.; 7 ✗ weak: Neither item shares a specific subject or method with the Transformer architecture.; 8 ✗ weak: Neither item shares a specific subject or method with the Transformer architecture.; 9 ✗ weak: Neither item shares a specific subject or method with the Transformer architecture.; 10 ✗ weak: Neither item shares a specific subject or method with the Transformer architecture.

**balcony-tomatoes**

- `qwen3.5:4b` (81 s, valid, not suggestions_right): 1 ✓ some: Both discuss plant biological rhythms affecting growth and flowering.; 2 ✗ weak: Both mention fungal relationships with plants but differ in context.; 3 ✓ strong: Both describe maintaining living microbial cultures for specific outcomes.; 4 ✓ strong: Both detail the maintenance and feeding schedules of active microbial cultures.; 5 ✗ weak: Both describe underground fungal networks exchanging nutrients with plants.; 6 ✗ weak: Both mention sails but one is for space travel and the other a plant feature.; 7 ✗ weak: Both discuss material degradation from environmental exposure like heat and UV.; 8 ✓ strong: Both describe maintaining living microbial cultures for specific outcomes.; 9 ✓ strong: Both detail the maintenance and feeding schedules of active microbial cultures.
- `gemma4:e4b` (66 s, valid, not suggestions_right): 1 ✓ some: Plant circadian rhythms govern flowering, similar to tomato plant growth cycles.; 2 ✓ some: Fungal symbionts provide nutrition to plants, like the relationship in tomatoes.; 3 ✓ weak: Sourdough starters are microbial ecosystems, similar to the soil microbes affecting tomatoes.; 4 ✓ weak: Sourdough maintenance involves microbial activity, which relates to plant feeding schedules.; 5 ✓ some: Fungi interact with tree roots to trade nutrients, similar to how plants need soil nutrients.; 6 ✗ weak: This item discusses solar travel, which is unrelated to gardening or plant care.; 7 ✗ weak: This discusses sail degradation from solar radiation, which is unrelated to tomatoes.; 8 ✓ some: Kombucha SCOBYs are microbial mats, similar to the microbial activity in sourdough starters.; 9 ✓ weak: This outlines a bread-making schedule, which relates to the timing of tomato care.
- `llama3.1:8b` (111 s, valid, not suggestions_right): 1 ✗ weak: circadian rhythms in plants; 2 ✗ weak: mycorrhizal relationships in plants; 3 ✓ some: microbial ecosystems in starters; 4 ✓ some: sourdough starters and microbial activity; 5 ✓ strong: fungal relationships in trees; 6 ✗ weak: solar sails and space travel; 7 ✓ strong: solar sail degradation in high temperatures; 8 ✓ some: SCOBYs and microbial ecosystems; 9 ✓ strong: bread making and sourdough starters

**cheap-flights-to-lisbon**

- `qwen3.5:4b` (38 s, keep): 1 ✗ weak: This note is about tax returns while the first is about travel planning.; 2 ✗ weak: These ideas are unrelated as one concerns music and the other travel logistics.; 3 ✗ weak: This source discusses space travel costs while the first is about cheap flights to Lisbon.; 4 ✗ weak: These notes cover different topics: memory techniques versus travel advice.

**circadian-rhythm-wikipedia**

- `qwen3.5:4b` (155 s, keep): 1 ✓ strong: Morning light acts as a zeitgeber to reset the circadian clock.; 2 ✗ weak: Mycorrhiza describes plant-fungal symbiosis unrelated to human biological clocks.; 3 ✗ weak: Spaced repetition is a memory technique unrelated to circadian timing mechanisms.; 4 ✗ weak: Guitar practice involves rhythm but lacks the biological endogenous clock aspect.; 5 ✓ strong: Sleep consolidation relies on circadian rhythms to optimize memory retention.; 6 ✗ weak: Solar sails use external forces unrelated to internal biological oscillations.; 7 ✗ weak: Tomato growth cycles are diurnal but not necessarily endogenous circadian rhythms.; 8 ✗ weak: Sourdough maintenance involves microbial cycles distinct from human circadian clocks.; 9 ✗ weak: Attention mechanisms in AI are computational concepts unrelated to biological rhythms.; 10 ✗ weak: Metronome ladders use timing for skill acquisition but do not address the circadian clock.

**flashcards-before-bed**

- `qwen3.5:4b` (74 s, keep): 1 ✓ strong: Both discuss memory consolidation during sleep to improve retention.; 2 ✓ strong: This explains the algorithmic basis for spacing reviews over days.; 3 ✓ some: Both address timing relative to sleep cycles and circadian rhythms.; 4 ✗ weak: This focuses on organizing reading lists rather than memory retention.; 5 ✓ strong: Both describe practical methods for spaced repetition review systems.; 6 ✓ some: This provides evidence on how sleep timing affects cognitive performance.; 7 ✗ weak: This discusses retrieval from notes rather than the act of reviewing cards.; 8 ✗ weak: This suggests a different learning method without mentioning spacing or sleep.

**fungi-under-the-forest**

- `qwen3.5:4b` (16 s, keep): 1 ✓ strong: This explains the specific mutualistic relationship described as fungal threads trading sugar and nutrients.
- `gemma4:e4b` (10 s, keep): 1 ✓ strong: The note describes the symbiotic relationship found in mycorrhizal fungi.
- `llama3.1:8b` (18 s, keep): 1 ✓ strong: fungal threads connect tree roots underground

**guitar-practice**

- `qwen3.5:4b` (82 s, keep): 1 ✓ strong: This note describes a specific metronome practice routine similar to the first item.; 2 ✓ some: Both ideas focus on learning guitar skills without relying on sheet music or tabs.; 3 ✗ weak: This source defines circadian rhythms but does not connect to guitar practice techniques.; 4 ✓ some: This source discusses spaced repetition as a general learning strategy applicable to music.; 5 ✗ weak: This paper details machine learning training and has no connection to guitar practice.; 6 ✗ some: This idea suggests morning light affects sleep cycles, unlike the evening practice focus.; 7 ✓ weak: This note emphasizes sleep for memory consolidation, contrasting with short daily sessions.

**hall-effect-thruster-wikipedia**

- `qwen3.5:4b` (48 s, keep): 1 ✓ strong: This item defines the specific mechanism of Hall-effect thrusters as a type of ion thruster.; 2 ✓ some: This idea proposes using krypton propellant in Hall-effect thrusters on small satellites.; 3 ✗ weak: This item discusses solar sails, which are a different propulsion method from ion thrusters.

**hall-thruster-cubesat**

- `qwen3.5:4b` (31 s, keep): 1 ✓ strong: This article explains why xenon is the standard propellant for Hall thrusters, directly addressing the first item's question about switching to krypton.; 2 ✗ weak: This article describes a completely different propulsion method using radioisotopes and alpha particles rather than electric thrusters.

**ion-engine-for-asteroid-hopping**

- `qwen3.5:4b` (35 s, keep): 1 ✓ strong: This defines the specific technology (ion thruster) used to achieve the velocity changes described.; 2 ✓ some: This proposes combining a solar sail with an ion drive for orbital control near the Sun.; 3 ✓ strong: This describes a specific subtype of ion thruster that uses magnetic fields for acceleration.

**ion-thruster-wikipedia**

- `qwen3.5:4b` (62 s, keep): 1 ✓ strong: This item describes a specific type of ion thruster that uses magnetic fields.; 2 ✓ some: This idea proposes combining solar sails with ion drives for orbital station keeping.; 3 ✓ some: This idea suggests using ion engines for asteroid hopping missions like Dawn.; 4 ✓ strong: This mission concept explicitly pairs a solar sail with an ion engine for propulsion.; 5 ✓ weak: This item discusses using Hall thrusters on small satellites instead of ion thrusters.
- `gemma4:e4b` (138 s, keep): 1 ✓ strong: Hall-effect thrusters are a specific type of ion thruster.; 2 ✓ some: This idea combines an ion thruster with a solar sail for spacecraft maneuvering.; 3 ✓ some: This idea describes using an ion engine for deep space asteroid missions.; 4 ✓ strong: This mission concept uses a solar sail powered by an ion engine.; 5 ✓ strong: This idea discusses using a Hall thruster, a type of ion thruster, on a small satellite.
- `llama3.1:8b` (115 s, keep): 1 ✓ strong: Hall-effect thruster is a type of ion thruster; 2 ✓ some: uses ion thruster for station keeping near the Sun; 3 ✓ some: uses ion engine for asteroid hopping; 4 ✓ strong: uses solar sail and ion engine for propulsion; 5 ✓ some: discusses using Hall thruster in a cubesat

**kombucha-mother**

- `qwen3.5:4b` (44 s, keep): 1 ✓ strong: Both describe symbiotic yeast and bacteria cultures used for fermentation.; 2 ✓ strong: This idea mirrors the proposed experiment by applying it to sourdough instead of kombucha.; 3 ✗ weak: Both involve symbiotic organisms but differ in their specific biological function and application.; 4 ✓ some: This note provides a specific observation about acidity changes in a sourdough culture.
- `gemma4:e4b` (33 s, keep): 1 ✓ strong: Both involve a stable culture of bacteria and yeast producing sourness.; 2 ✓ strong: Both involve tracking the sourness development in a microbial starter culture.; 3 ✗ weak: This discusses fungal interactions with plant cells, which is unrelated to fermentation.; 4 ✓ strong: Both discuss the production of acetic acid leading to a sharp, sour smell in a starter.
- `llama3.1:8b` (56 s, keep): 1 ✓ strong: similar stable culture of microorganisms in a mixture of ingredients; 2 ✓ some: similar microbe garden concept with different flours; 3 ✗ weak: completely unrelated to SCOBY or sourdough; 4 ✓ some: similar observation of acetic acid production by bacteria

**learning-songs-by-ear**

- `qwen3.5:4b` (96 s, keep): 1 ✓ strong: This note shares the specific subject of guitar practice techniques with the first item.; 2 ✓ some: This note describes a metronome method that complements learning songs by ear.; 3 ✗ weak: These items share the broad field of memory techniques but lack a direct connection.; 4 ✗ weak: This idea uses embeddings for ranking, which is unrelated to learning songs by ear.; 5 ✗ weak: This source defines spaced repetition, a memory method distinct from learning by ear.; 6 ✗ weak: This note discusses sleep consolidation, which is unrelated to the skill of playing guitar.; 7 ✗ weak: This source defines circadian rhythms, a biological concept unrelated to musical learning.; 8 ✗ weak: This note discusses exam preparation and sleep, unrelated to playing guitar by ear.; 9 ✗ weak: This source describes sourdough baking techniques, completely unrelated to music.; 10 ✗ weak: This idea discusses morning light and body clocks, unrelated to guitar practice.

**leitner-boxes-on-paper**

- `qwen3.5:4b` (98 s, keep): 1 ✓ strong: This item explains the theoretical basis for spaced repetition, which is the core method of your paper.; 2 ✓ some: This note suggests a specific timing strategy for flashcards that could be adapted to your system.; 3 ✗ weak: This idea uses AI embeddings to organize content, which is unrelated to physical card sorting.; 4 ✗ weak: This note proposes using models to retrieve notes, a different approach from manual card review.; 5 ✗ weak: This paper describes neural network architecture, which has no connection to spaced repetition.; 6 ✗ weak: This source discusses AI knowledge retrieval, unrelated to the mechanics of physical flashcards.; 7 ✗ weak: This article is about bread baking and has no relevance to vocabulary learning methods.; 8 ✗ weak: This checklist involves administrative tasks and does not connect to memory retention techniques.; 9 ✗ weak: This plan details bread fermentation steps, which is unrelated to spaced repetition systems.; 10 ✓ some: This routine uses a ladder method for skill improvement, similar in structure to your box system.

**light-in-the-morning**

- `qwen3.5:4b` (36 s, keep): 1 ✓ strong: This defines circadian rhythms as biological clocks that operate on a roughly 24-hour cycle.; 2 ✗ weak: This discusses memory consolidation during sleep but does not address the body clock or morning light.; 3 ✗ weak: This focuses on evening flashcard review for memory retention rather than morning light and sleep timing.

**metronome-ladder**

- `qwen3.5:4b` (78 s, keep): 1 ✓ strong: Both describe specific metronome-based practice routines with tempo adjustments.; 2 ✗ weak: Both focus on learning methods but differ in using tabs versus ear training.; 3 ✗ weak: The practice routine relies on self-regulated timing rather than biological rhythms.; 4 ✗ weak: Both describe specific learning schedules but lack direct theoretical overlap.; 5 ✗ weak: The practice routine is a manual skill task unrelated to AI model training.; 6 ✗ some: Both involve spaced learning but differ in timing and medium (metronome vs flashcards).; 7 ✗ weak: The practice routine uses self-set tempo rather than external light cues.; 8 ✗ weak: Both involve time-based planning but apply to music practice versus baking.

**mycorrhiza-wikipedia**

- `qwen3.5:4b` (157 s, keep): 1 ✓ strong: Describes the same symbiotic relationship between fungi and plant roots.; 2 ✗ weak: Discusses plant biology but focuses on internal timing rather than root-fungus interaction.; 3 ✗ weak: Involves microbes and fermentation but lacks the plant-fungus symbiosis of mycorrhiza.; 4 ✗ some: Proposes tracking microbial ecosystems similar to the fungal networks in mycorrhiza.; 5 ✗ weak: Describes a microbial colony but does not involve plant-fungus symbiosis.; 6 ✗ weak: Addresses natural language processing and has no connection to biology or soil.; 7 ✗ weak: Describes spacecraft propulsion technology with no overlap in subject matter.; 8 ✗ weak: Proposes a search method for notes that does not connect to biological symbiosis.; 9 ✗ weak: Discusses spacecraft propulsion and lacks any connection to plant biology.; 10 ✗ some: Involves growing plants but omits the specific fungal symbiosis central to mycorrhiza.
- `gemma4:e4b` (96 s, keep): 1 ✓ strong: Fungal threads trade nutrients with tree roots, similar to mycorrhiza.; 2 ✗ weak: Plant rhythms are related to environmental cues, which can involve soil interactions.; 3 ✓ some: Sourdough involves microorganisms interacting with food, similar to fungal associations.; 4 ✓ some: Sourdough starters are microbial ecosystems, connecting to the biological nature of mycorrhiza.; 5 ✓ some: Kombucha involves bacteria and yeast in a symbiotic relationship, like mycorrhiza.; 6 ✗ weak: This item discusses language models and AI, which is unrelated to plant biology.; 7 ✗ weak: Hall-effect thrusters are about space propulsion and have no connection to fungi.; 8 ✗ weak: This note is about note retrieval systems and has no biological connection.; 9 ✗ weak: Solar sails are about space technology and do not relate to plant root symbiosis.; 10 ✓ some: Balcony tomatoes are about growing plants, which are the host in mycorrhizal associations.
- `llama3.1:8b` (146 s, keep): 1 ✓ strong: fungal threads connect trees underground; 2 ✗ weak: plants have internal rhythms; 3 ✓ some: microorganisms are involved in fermentation; 4 ✓ strong: microbe gardens are ecosystems; 5 ✓ strong: SCOBYs are microbial ecosystems; 6 ✗ weak: none; 7 ✗ weak: none; 8 ✗ weak: none; 9 ✗ weak: none; 10 ✗ weak: none

**rank-my-reading-list**

- `qwen3.5:4b` (60 s, keep): 1 ✓ strong: Both ideas use embedding vectors to find meaning in text for retrieval.; 2 ✗ weak: This discusses spaced repetition algorithms unrelated to reading list ranking.; 3 ✓ strong: This paper introduces the transformer architecture used for topic embeddings.; 4 ✗ weak: This note covers flashcard timing unrelated to ranking articles by topic.; 5 ✗ weak: This note discusses sleep consolidation unrelated to article ranking methods.; 6 ✓ some: This source explains retrieval-augmented generation using external knowledge sources.

**retrieval-augmented-generation-for-knowledge-int**

- `qwen3.5:4b` (58 s, keep): 1 ✓ strong: Both discuss transformer-based architectures for language tasks.; 2 ✗ weak: Neither item shares the specific subject of retrieval-augmented generation in NLP.; 3 ✓ strong: This idea proposes a personal RAG system using dense vectors and retrieval.; 4 ✓ some: This idea uses embedding-based ranking, similar to the retriever in RAG.

**rye-starter-smells-like-vinegar**

- `qwen3.5:4b` (72 s, keep): 1 ✓ strong: This idea connects the vinegar smell to the specific ecosystem of bacteria and yeast in the starter.; 2 ✓ strong: This source explains how environmental conditions affect acetic acid production in starters.; 3 ✓ some: This idea compares a similar symbiotic culture of bacteria and yeast to the starter.; 4 ✓ strong: This plan addresses feeding the starter, which reverses the vinegar smell described in the note.; 5 ✗ weak: These notes share a broad topic of evening routines but lack a specific connection to sourdough.; 6 ✗ weak: This note is about growing tomatoes and has no direct link to sourdough starters or vinegar smells.; 7 ✗ weak: This source defines circadian rhythms generally and does not specifically address starter feeding cycles.

**sail-degradation-near-the-sun**

- `qwen3.5:4b` (25 s, keep): 1 ✓ strong: This item discusses specific coating materials that affect reflectivity and emissivity.; 2 ✓ some: This item suggests adding an ion drive to handle orbital issues near the Sun.
- `gemma4:e4b` (18 s, keep): 1 ✓ strong: The sail film's reflectivity and coating materials are discussed in both notes.; 2 ✓ some: Both notes discuss the challenges of maintaining orbit near the Sun.
- `llama3.1:8b` (29 s, keep): 1 ✓ strong: solar sail technology and materials; 2 ✓ some: using solar sail near the Sun for station keeping

**sail-plus-ion-drive**

- `qwen3.5:4b` (43 s, keep): 1 ✓ strong: This item defines the ion thruster technology mentioned as the trim component.; 2 ✓ strong: This item describes solar sails for orbit control, matching the primary function of the main idea.; 3 ✓ some: This item applies ion engines to asteroid hopping rather than station keeping near the Sun.
- `gemma4:e4b` (32 s, keep): 1 ✓ strong: Both describe the function and mechanism of an ion thruster for spacecraft.; 2 ✓ some: Both discuss the use of solar sails for orbital control in space.; 3 ✓ some: Both involve using an ion engine to achieve significant velocity changes for space missions.
- `llama3.1:8b` (38 s, keep): 1 ✓ strong: ion thruster technology; 2 ✓ strong: solar sail concept; 3 ✓ some: ion engine application

**search-my-own-notes**

- `qwen3.5:4b` (99 s, valid, not suggestions_right): 1 ✓ strong: Both ideas use embedding-based retrieval to organize personal information for specific tasks.; 2 ✓ strong: This paper explains the limitations of models accessing knowledge, supporting the need to retrieve from notes instead.; 3 ✓ some: This paper introduces the attention mechanism used in transformer embeddings for ranking and retrieval.; 4 ✓ weak: Both items discuss spaced repetition algorithms but focus on different timing strategies.; 5 ✓ strong: This note confirms that sleep aids memory consolidation, supporting the idea of spaced review.; 6 ✗ weak: Learning by ear relies on auditory memory rather than text retrieval or embeddings.; 7 ✓ strong: This note applies the concept of spaced repetition and sleep consolidation to flashcards.; 8 ✗ weak: Mycorrhiza is a biological topic unrelated to information retrieval or memory systems.; 9 ✓ some: This note implements spaced repetition on paper, applying the algorithmic concept manually.; 10 ✗ weak: A tax checklist is a static task unrelated to dynamic retrieval or memory consolidation.

**sleep-before-exams**

- `qwen3.5:4b` (60 s, keep): 1 ✓ strong: Both discuss using sleep or pre-sleep activities to consolidate memory.; 2 ✓ some: Both address circadian rhythms affecting sleep timing and alertness.; 3 ✓ strong: The source explains cognitive decline from misalignment, supporting the need for sleep.; 4 ✓ some: Both focus on memory retention techniques involving time intervals and sleep.; 5 ✗ weak: The idea focuses on AI retrieval rather than biological memory consolidation.; 6 ✗ weak: The idea concerns ranking reading material, not biological memory processes.
- `gemma4:e4b` (41 s, keep): 1 ✓ strong: Reviewing flashcards before bed relates to memory consolidation during sleep.; 2 ✓ some: Morning light affects the body clock, which is related to sleep patterns.; 3 ✓ some: Circadian misalignment impacts cognitive function, similar to sleep deprivation effects.; 4 ✓ strong: Spaced repetition is a memory technique that complements sleep's role in consolidation.; 5 ✗ weak: Searching notes is about information retrieval, which is different from memory consolidation.; 6 ✗ weak: Ranking reading lists is about topic relevance, not directly about sleep or memory consolidation.
- `llama3.1:8b` (79 s, keep): 1 ✓ strong: reviewing flashcards before bed also uses sleep to consolidate memory; 2 ✓ weak: walking outside in the morning can help shift the body clock; 3 ✓ some: circadian rhythm affects cognitive function and memory; 4 ✓ some: spaced repetition is a method to increase memory duration; 5 ✓ weak: retrieving information from notes can be a form of memory retrieval; 6 ✓ weak: ranking reading list by topic similarity can be a form of information retrieval

**solar-sail-wikipedia**

- `qwen3.5:4b` (66 s, keep): 1 ✓ strong: This idea combines solar sails with ion thrusters for station-keeping near the Sun.; 2 ✓ strong: This note discusses material degradation of sails under solar heat and UV radiation.; 3 ✗ weak: This source describes ion thrusters used in space missions but lacks direct sail context.; 4 ✓ some: This source details electric propulsion systems like Hall-effect thrusters for spacecraft.; 5 ✗ weak: This source discusses biological circadian rhythms in Arctic animals unrelated to space propulsion.

**sourdough-wikipedia**

- `qwen3.5:4b` (113 s, keep): 1 ✓ strong: This idea explores the sourdough starter as a living ecosystem of microbes.; 2 ✓ some: This note describes the practical steps for feeding and baking with sourdough.; 3 ✓ strong: This note explains how bacterial activity creates vinegar-like acidity in rye starters.; 4 ✗ weak: This source discusses fungal symbiosis with trees, not the yeast-bacteria mix in sourdough.; 5 ✓ some: This idea compares another fermented culture (kombucha) to sourdough's fermentation process.; 6 ✗ weak: This source details biological time-keeping mechanisms in cyanobacteria, unrelated to bread.; 7 ✗ weak: This source explains memory algorithms, which has no connection to baking or fermentation.; 8 ✗ weak: This note describes underground fungal networks, distinct from the yeast-bacteria starter.; 9 ✗ weak: This idea is about auditory learning and has no connection to food or fermentation.; 10 ✗ weak: This idea is about organizing reading lists using AI, unrelated to sourdough baking.
- `gemma4:e4b` (84 s, keep): 1 ✓ strong: Sourdough starter is described as a microbe garden containing yeast and bacteria.; 2 ✓ strong: This note details the practical steps for making sourdough bread.; 3 ✓ strong: This note discusses the acetic acid produced by bacteria in a rye starter.; 4 ✓ some: Both discuss symbiotic relationships involving fungi and plants.; 5 ✓ some: Kombucha mother involves bacteria and yeast in a fermented liquid.; 6 ✗ weak: This source discusses biological timing mechanisms, which is a different topic.; 7 ✗ weak: This source discusses algorithms for optimizing review schedules, not food science.; 8 ✓ some: This note describes the fungal threads connecting trees underground.; 9 ✗ weak: This idea is about learning music and has no connection to sourdough.; 10 ✗ weak: This idea uses embeddings for topic ranking, unrelated to bread fermentation.
- `llama3.1:8b` (144 s, keep): 1 ✓ strong: Both discuss the role of microorganisms in bread making.; 2 ✓ strong: Both are about making sourdough bread.; 3 ✓ some: Both mention the sourdough starter.; 4 ✗ weak: Neither is about bread or microorganisms.; 5 ✓ strong: Both involve microorganisms and fermentation.; 6 ✗ weak: Neither is about microorganisms or bread.; 7 ✗ weak: Neither is about microorganisms or bread.; 8 ✓ some: Both mention fungi and their role in ecosystems.; 9 ✗ weak: Neither is about microorganisms or bread.; 10 ✗ weak: Neither is about microorganisms or bread.

**spaced-repetition-wikipedia**

- `qwen3.5:4b` (110 s, keep): 1 ✓ strong: This describes the physical implementation of spaced repetition using boxes and cards.; 2 ✗ weak: These papers discuss neural networks for machine translation, not learning techniques.; 3 ✓ strong: This suggests timing flashcard reviews to align with sleep cycles for better retention.; 4 ✗ weak: This paper discusses AI models accessing knowledge, not human memory techniques.; 5 ✓ strong: This explains the biological mechanism of sleep that supports spaced repetition.; 6 ✗ weak: This idea uses AI to rank reading lists, unrelated to memory retention methods.; 7 ✗ weak: This describes using AI to search notes, which is a different tool than flashcards.; 8 ✓ strong: This confirms that sleep consolidates memories, supporting the timing of reviews.; 9 ✗ weak: This describes spacecraft trajectory using light pressure, completely unrelated to learning.; 10 ✓ some: This suggests short daily practice sessions, similar to the spacing principle.

**starter-as-a-microbe-garden**

- `qwen3.5:4b` (48 s, keep): 1 ✓ strong: This defines the biological roles of yeast and bacteria in sourdough, matching the idea's core mechanism.; 2 ✓ strong: This describes a specific observation of acid production in rye starter, supporting the idea's tracking concept.; 3 ✓ some: This proposes a similar experiment with a different microbial ecosystem to track sourness changes.; 4 ✗ weak: This describes a fungus-plant symbiosis, which is biologically distinct from the yeast-bacteria starter ecosystem.
- `gemma4:e4b` (37 s, keep): 1 ✓ strong: Both describe the microbial components and chemical processes in sourdough.; 2 ✓ strong: Both discuss the sourness and bacterial activity in different starters.; 3 ✓ some: Both involve tracking the sourness development in a microbial culture.; 4 ✗ weak: This discusses a fungal symbiosis, which is different from starter microbes.
- `llama3.1:8b` (58 s, keep): 1 ✓ strong: same microbe garden concept, sourdough and its biology; 2 ✓ strong: same sourdough starter and its smell; 3 ✓ strong: same microbe garden concept, SCOBY and its use; 4 ✗ weak: completely unrelated, about plant-fungus symbiosis

**tax-return-checklist**

- `qwen3.5:4b` (92 s, keep): 1 ✓ weak: This idea connects to tax returns by suggesting retrieving relevant data from personal notes.; 2 ✗ weak: This note discusses memory consolidation during sleep, which is unrelated to tax filing.; 3 ✗ weak: This source explains spaced repetition algorithms, a method for memory retention, not taxes.; 4 ✗ weak: This note describes low-tech spaced repetition, which is unrelated to tax preparation.; 5 ✗ weak: This idea uses AI embeddings for reading lists, a method distinct from tax filing.; 6 ✗ weak: This source defines circadian rhythms, which explains sleep cycles but not taxes.; 7 ✗ weak: This note confirms memory consolidation during sleep, unrelated to tax deadlines.; 8 ✗ weak: This idea suggests morning light to shift body clocks, unrelated to tax work.; 9 ✗ weak: This note describes a metronome practice routine, completely unrelated to taxes.; 10 ✗ weak: This note details flight booking strategies, which has no connection to tax returns.

**weekend-bread-plan**

- `qwen3.5:4b` (69 s, keep): 1 ✓ strong: This page describes scoring sourdough bread, which is a step in the baking process mentioned in your plan.; 2 ✓ some: This idea explores tracking the bacterial activity of your starter, which is central to feeding it.; 3 ✓ strong: This note describes a specific sign (vinegar smell) that indicates your starter needs feeding.; 4 ✗ weak: These pages discuss memory retention algorithms and have no connection to bread baking.; 5 ✗ weak: This note is about studying flashcards and shares no subject matter with bread making.; 6 ✗ weak: This routine describes musical practice and is unrelated to the bread baking schedule.; 7 ✗ weak: This idea concerns sleep cycles and has no connection to the timing of your bread plan.

</details>

## chat_notes

Questions with the passages retrieval found (frozen). Right: cites a passage from an expected note, or says the notes don't say when none was retrieved or none fits.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `qwen3.5:4b` | 31 | 31/31 (100%) | 31/31 (100%) | 27/31 (87%) | — | 46 | 59 |
| `qwen3.5:4b` (same cases) | 11 | 11/11 (100%) | 11/11 (100%) | 10/11 (91%) | — | 42 | 52 |
| `gemma4:e4b` | 11 | 11/11 (100%) | 11/11 (100%) | 10/11 (91%) | — | 37 | 46 |
| `llama3.1:8b` | 11 | 11/11 (100%) | 11/11 (100%) | 9/11 (82%) | — | 54 | 65 |

Properties (valid answers):

- `qwen3.5:4b`: right 27/31
- `gemma4:e4b`: right 10/11
- `llama3.1:8b`: right 9/11

<details><summary>Every answer</summary>

**q01**

- `qwen3.5:4b` (41 s, keep): The grids in electrostatic ion thrusters wear out because charge-exchange ions collide with the neutral gas flow and accelerate toward the negatively biased accelerator grid, causing erosion [1]. This erosion is unavoidable and represents the major factor limiting the thruster's lifetime, eventually leading to structural failure or issues like electron backstreaming [1].
- `gemma4:e4b` (39 s, keep): In electrostatic gridded designs, charge-exchange ions created by the beam ions interacting with the neutral gas flow can be accelerated toward the negatively biased accelerator grid [1]. This acceleration causes grid erosion [1]. End-of-life is reached when the grid structure fails or when the holes in the grid become large enough to substantially affect ion extraction, such as through electron backstreaming [1].
- `llama3.1:8b` (61 s, keep): Grid erosion is caused by charge-exchange ions produced by the beam ions with the neutral gas flow, which can be accelerated towards the negatively biased accelerator grid and cause grid erosion. This is the major lifetime-limiting factor in electrostatic gridded designs. [1]

**q02**

- `qwen3.5:4b` (48 s, valid, not right): Your notes don't say which specific propellant is used by *most* gridded ion thrusters, though they mention that krypton was used for Starlink satellites and iodine was used in the NPT30-I2 mission [2]. The text does note that mercury was formally banned as a propellant in 2022 [2], but it does not specify what replaced it for gridded designs.

**q03**

- `qwen3.5:4b` (47 s, keep): A solar sail produces thrust by using incoming light, such as sunlight or directed laser/maser radiation, to exert outward pressure on its reflective membrane [2]. This pressure can be further enhanced by coating the sail with chemicals that evaporate when struck by microwave radiation, generating additional momentum through evaporation [2]. The direction of this thrust is controlled not by tilting the entire sail, but by using small mirrors or diffractive gratings to direct the focused radiation at specific angles [1].

**q04**

- `qwen3.5:4b` (54 s, keep): The IKAROS spacecraft was the first true solar sail spacecraft fully propelled by sunlight and successfully flew between the planets in 2010 [2]. It was launched to Venus and used a new solar-photon propulsion method to demonstrate light pressure effects [2]. Before this mission, no solar sails had been successfully used as primary propulsion systems in space [2].
- `gemma4:e4b` (50 s, keep): The spacecraft that first succeeded in solar sail flight was IKAROS [2]. This spacecraft was launched by the Japan Aerospace Exploration Agency in 2010 to Venus [2]. IKAROS was the first true solar sail spacecraft fully propelled by sunlight [2].
- `llama3.1:8b` (70 s, keep): The spacecraft IKAROS, launched in 2010, was the first to successfully use solar sail technology for propulsion between the planets [2].

**q05**

- `qwen3.5:4b` (52 s, keep): A Hall-effect thruster uses a magnetic field to limit electron motion and accelerate ions without physical grids, whereas a gridded ion thruster extracts and accelerates ions using a system of multi-aperture grids [1, 4]. The presence of these grids in gridded designs can lead to erosion issues that are avoided in the external discharge design of some Hall-effect thrusters [2]. Additionally, gridded thrusters typically operate with lower power levels compared to the higher specific impulse often achieved by Hall-effect configurations [3, 4].

**q06**

- `qwen3.5:4b` (48 s, keep): Multi-head attention involves linearly projecting queries, keys, and values multiple times with different learned projections to perform the attention function in parallel [1]. This approach allows the model to jointly attend to information from different representation subspaces at various positions, which helps because a single attention head would inhibit this capability through averaging [1]. The projected versions are then concatenated and projected again to produce the final output values [1].

**q07**

- `qwen3.5:4b` (52 s, keep): The Transformer (big) model achieved a new state-of-the-art BLEU score of 28.4 on the WMT 2014 English-to-German translation task [2]. This result outperformed all previously reported models, including ensembles, by more than 2.0 BLEU points [2]. The training for this model took 3.5 days using 8 P100 GPUs [2].
- `gemma4:e4b` (46 s, keep): The big transformer model achieved a new state-of-the-art BLEU score of 28.4 on the WMT 2014 English-to-German translation task [2]. This performance surpassed the best previously reported models, including ensembles, by more than 2.0 BLEU [2].
- `llama3.1:8b` (65 s, keep): The Transformer (big) model achieved a BLEU score of 28.4 on the WMT 2014 English-to-German translation task [2].

**q08**

- `qwen3.5:4b` (37 s, keep): Sourdough rises without commercial yeast because rye flour lacks sufficient gluten to support baker's yeast leavening [1]. Instead, the bread relies on starch and carbohydrates that gel and set properly when the lowered pH of a sourdough starter inactivates amylases during baking [1]. Type I sourdoughs, which include traditional rye breads, are fermented at specific temperatures to allow this natural leavening process [2].

**q09**

- `qwen3.5:4b` (53 s, keep): The spacing effect is a psychological phenomenon where increasing the time between learning sessions improves long-term memory retention [1]. This principle suggests that expanding intervals between rehearsals leads to greater accuracy at test points because retrieving information becomes more difficult over time, which creates deeper processing [2]. Consequently, spaced repetition uses this effect to show newly introduced or difficult items more frequently while showing older, easier items less often [1].

**q10**

- `qwen3.5:4b` (38 s, keep): Light is the primary synchronizer of the circadian rhythm in mammals through the suprachiasmatic nucleus (SCN) [1]. Other environmental signals like feeding and physical activity also influence peripheral clocks found in tissues such as the liver and muscles [1]. While cyanobacteria divide more during the day, mammals rely on this light-driven mechanism to adjust their biological clocks [2].
- `gemma4:e4b` (33 s, keep): The passages mention that light is the primary synchronizer of the circadian rhythm through the suprachiasmatic nucleus (SCN) [1]. Additionally, other environmental signals can influence the biological clock [1]. Feeding and physical activity are also noted as factors that affect the circadian phase [1].
- `llama3.1:8b` (49 s, valid, not right): Your notes don't say. They cover the origin of circadian rhythms in general, including the role of co-evolution of redox proteins with circadian oscillators in all three domains of life, and the simplest known circadian clocks in bacterial circadian rhythms.

**q11**

- `qwen3.5:4b` (44 s, keep): Mycorrhizal fungi provide plants with water and minerals, particularly phosphorus, which they absorb from the soil [2]. They also help collect immobilized soil nutrients and can transport other nutrients directly between plants through underground networks [1]. In addition to basic resources, some specialized fungi host nitrogen-fixing bacteria that contribute significant nitrogen to their host plants [1].

**q12**

- `qwen3.5:4b` (33 s, valid, not right): Your notes don't say exactly what tempo you decided to start new guitar pieces at, though they mention starting the hard bar at 50 bpm in a specific metronome ladder routine [2]. They also note that for practicing new pieces generally, you should begin at 60 bpm [1].

**q13**

- `qwen3.5:4b` (42 s, keep): Your notes suggest that a solar sail could carry a tiny ion thruster specifically for station keeping near the Sun, where light pressure alone cannot maintain a non-Keplerian orbit steady [5]. In this combined system, the sail performs the heavy lifting while the thruster handles fine trimming adjustments [5]. This approach leverages the high specific impulse of the ion drive to complement the thrust generated by the solar sail [4].
- `gemma4:e4b` (35 s, keep): Your idea was that a solar sail could carry a small ion thruster specifically for station keeping near the Sun [5]. In this setup, the sail would handle the main propulsion, while the thruster would be used for fine adjustments [5].
- `llama3.1:8b` (54 s, valid, not right): Your notes don't say. They cover topics such as ion thrusters, solar sails, and sail configurations, but don't mention your idea about combining a sail with an ion drive.

**q14**

- `qwen3.5:4b` (75 s, keep): Retrieval-augmented generation combines pre-trained parametric memory with non-parametric memory for language generation [1]. The parametric memory is a pre-trained seq2seq model, while the non-parametric memory is a dense vector index of Wikipedia accessed via a neural retriever [1]. This approach allows models to access and manipulate knowledge more effectively than standard architectures [1].

**q15**

- `qwen3.5:4b` (54 s, keep): Your notes don't say. They cover how mercury was used as a propellant in early ion thrusters like SERT-1 and SERT-2A, noting that it tended to contaminate spacecraft [2].

**q16**

- `qwen3.5:4b` (40 s, keep): Ion thrusters can achieve high specific impulses because they use relatively small potential differences to create high exhaust velocities [2]. Hall-effect thrusters specifically accelerate their exhaust to speeds corresponding to specific impulses between 1,000 and 8,000 seconds, with most models operating around 15 to 30 km/s [4].
- `gemma4:e4b` (36 s, keep): Ion thrusters can achieve high specific impulses [2]. Specifically, Hall-effect thrusters are classed as a moderate specific impulse technology, around 1,600 s [4]. Furthermore, Hall thrusters can accelerate their exhaust to speeds corresponding to a specific impulse between 1,000 and 8,000 s [4].
- `llama3.1:8b` (54 s, keep): According to passage [2], ion thrusters are able to achieve high specific impulses, but it doesn't specify a range. However, passage [4] mentions that Hall-effect thrusters, a type of ion thruster, can accelerate their exhaust to speeds between 10 and 80 km/s, which corresponds to a specific impulse of 1,000–8,000 s.

**q17**

- `qwen3.5:4b` (48 s, keep): The thrust of an ion thruster is small because the mass of its electric power unit directly correlates with the amount of power required, leading to low acceleration [1]. This low thrust makes them unsuited for launching spacecraft into orbit, though they are effective for long-duration in-space propulsion [1]. Additionally, about 20–30% of the discharge current in some thrusters is an electron current that does not produce thrust, limiting energetic efficiency [3].

**q18**

- `qwen3.5:4b` (65 s, keep): IKAROS was the world's first interplanetary solar sail spacecraft fully propelled by sunlight, launched by JAXA on May 21, 2010 [2]. It successfully deployed its thin film reflector and used a new solar-photon propulsion method to demonstrate light pressure effects over six months [2]. The mission aimed to control the sail and determine minute orbit perturbations caused by radiation from the sun [2].

**q19**

- `qwen3.5:4b` (41 s, valid, not right): Your notes don't say exactly how strong the push of sunlight is on a sail near Earth, though they do explain that solar sails use radiation pressure from sunlight to propel spacecraft [1]. The text mentions that reflectivity drops when flying close to the Sun, resulting in less push where the light is strongest [3], but it does not provide specific force measurements for Earth.
- `gemma4:e4b` (39 s, valid, not right): Your notes don't say how strong the push of sunlight is near Earth. They mention that high-energy laser beams could be used as an alternative light source to exert much greater force than sunlight would allow, which is called beam sailing [1]. Additionally, sail films can darken and become brittle when flying close to the Sun, causing the reflectivity to drop and resulting in less push where the light is strongest [3].
- `llama3.1:8b` (44 s, keep): The passage doesn't specifically state the strength of the push of sunlight on a sail near Earth, but it does mention that high-energy laser beams could be used as an alternative light source to exert much greater force than would be possible using sunlight, a concept known as beam sailing [1].

**q20**

- `qwen3.5:4b` (59 s, valid, not right): The notes indicate that Hall-effect thrusters were studied independently in both the United States and the Soviet Union during the 1950s and 1960s [3]. While a working ion thruster was built by Harold R. Kaufman in 1959, the specific origin of the Hall-effect design is described as independent development rather than work by a single individual or nation [3]. The Soviet Union operated these thrusters on satellites starting in 1972, and their design was later introduced to the West in 1992 [3].

**q21**

- `qwen3.5:4b` (42 s, keep): The Transformer needs positional encodings because it lacks recurrence and convolution, which are necessary to make use of the order of the sequence [2]. Since these components are absent, the model must inject information about the relative or absolute position of tokens into the input embeddings [2]. This is done by adding positional encodings that correspond to sinusoids with specific wavelengths to help the model learn to attend by relative positions [2].

**q22**

- `qwen3.5:4b` (43 s, keep): The Transformer's encoder consists of a stack of N = 6 identical layers [2]. Each of these layers contains two sub-layers: a multi-head self-attention mechanism and a position-wise fully connected feed-forward network [2]. The output of each sub-layer is processed using residual connections and layer normalization before moving to the next stage [2].
- `gemma4:e4b` (37 s, keep): The encoder is composed of a stack of $N=6$ identical layers [2]. Each layer in the encoder contains a multi-head self-attention mechanism and a positionwise fully connected feed-forward network [2].
- `llama3.1:8b` (55 s, keep): The encoder stack in the Transformer has 6 identical layers [2]. Each layer has two sub-layers: a multi-head self-attention mechanism and a simple, positionwise fully connected feed-forward network [2].

**q23**

- `qwen3.5:4b` (50 s, keep): The paper compared two RAG formulations: one that conditions on the same retrieved passages across the entire generated sequence, and another that can use different passages per token [1]. These models combine a pre-trained seq2seq model with a dense vector index of Wikipedia accessed via a neural retriever [1]. The study found that these approaches outperform parametric-only models on knowledge-intensive tasks [1].

**q24**

- `qwen3.5:4b` (32 s, keep): Sourdough starters contain lactic acid bacteria such as *Leuconostoc*, *Pediococcus*, and *Weissella* [1]. These bacteria work alongside yeast to produce organic acids like lactic acid, which gives the bread its sour taste [2]. The specific bacteria present are introduced through the environment, water, and flour used to create the starter [1].

**q25**

- `qwen3.5:4b` (46 s, keep): The Leitner system is a simple implementation of spaced repetition where flashcards are sorted into groups based on how well a learner knows them [1]. Cards move to higher groups if recalled correctly and return to lower groups if answered wrong, with each succeeding group having a longer review interval [1]. This low-tech method uses physical boxes to efficiently review vocabulary over time [3].
- `gemma4:e4b` (44 s, keep): The Leitner system is a simple implementation of the principle of spaced repetition [1]. It was proposed by Sebastian Leitner in the 1970s [1, 2]. In this method, flashcards are organized into groups based on how well the learner knows them in a learning box [1]. If a learner succeeds in recalling the answer, the card moves to the next group, which requires less frequent review [1].
- `llama3.1:8b` (61 s, keep): The Leitner system is a widely used method of efficiently using flashcards that was proposed by Sebastian Leitner in the 1970s. It's a simple implementation of the principle of spaced repetition, where cards are reviewed at increasing intervals. [1]

**q26**

- `qwen3.5:4b` (27 s, keep): The provided passages do not identify a specific hormone that links the circadian clock to sleep [2]. They only mention that the molecular clock can synchronize peripheral organs through periodic hormone release, though they do not name which hormone is involved [2]. Your notes cover how genetic components and cell communication regulate the circadian clock but lack details on specific hormones related to sleep [1, 2].

**q27**

- `qwen3.5:4b` (60 s, keep): Mycorrhizae are symbiotic associations between fungi and plants where the fungus supplies water and minerals while the plant provides sugars [1]. The text distinguishes between ectomycorrhizae, which form a Hartig net between cells without penetrating them, and endomycorrhizae, which include arbuscular, ericoid, and other types that penetrate plant cells [2]. Some fungi can also live as endophytes within plant cells without causing harm or transferring nutrients from outside [2].

**q28**

- `qwen3.5:4b` (43 s, keep): You raise the tempo by 4 bpm after achieving three clean runs in a row [1]. This adjustment is part of your guitar practice routine designed to build speed gradually [1]. The process involves starting at a specific base tempo and incrementing it only when you can perform the runs cleanly [1].
- `gemma4:e4b` (37 s, keep): You should raise the tempo by 4 bpm after achieving three clean runs in a row during guitar practice [1].
- `llama3.1:8b` (49 s, keep): You raise the tempo by 4 bpm. [1]

**q29**

- `qwen3.5:4b` (46 s, keep): Your notes indicate that short daily sessions are more effective than one long weekend session for guitar practice [1]. They specifically state that practicing new pieces at 60 bpm with a metronome until three clean runs in a row, then raising the tempo by 4 bpm, is the recommended approach [1]. The text explicitly concludes that "Short daily sessions beat one long weekend session" [1].

**q30**

- `qwen3.5:4b` (50 s, keep): Your notes don't say. They cover information about circadian rhythms, attention mechanisms in machine learning, and ion thrusters used in space stations.

**q31**

- `qwen3.5:4b` (40 s, keep): Your notes don't say. They cover circadian rhythms, genetic clocks, sourdough culture, spaced repetition learning techniques, and mycorrhizal plant symbiosis [1, 2, 3, 4, 5].
- `gemma4:e4b` (35 s, keep): Your notes don't say. They cover topics such as circadian rhythms, sourdough baking, spaced repetition, and mycorrhizal fungi.
- `llama3.1:8b` (52 s, keep): Your notes don't say. They cover topics such as circadian rhythm, sourdough, spaced repetition, and mycorrhiza.

</details>

## research_form

Casual ideas with terms a good form uses (matched as words in the terms, core question or queries). Keep: at least half of them used. arXiv checks stay in `scripts/research_form_eval.py`.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 30 | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | terms_used 0.86 | 22 | 26 |
| `gemma4:e4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | terms_used 0.88 | 21 | 24 |
| `qwen3.5:4b` | 30 | 30/30 (100%) | 30/30 (100%) | 29/30 (97%) | terms_used 0.88 | 40 | 43 |
| `qwen3.5:4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | terms_used 0.93 | 41 | 42 |
| `llama3.1:8b` | 10 | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) | terms_used 0.83 | 26 | 37 |

Properties (valid answers):

- `gemma4:e4b`: uses_terms 30/30
- `qwen3.5:4b`: uses_terms 29/30
- `llama3.1:8b`: uses_terms 9/10

<details><summary>Every answer</summary>

**r01**

- `gemma4:e4b` (22 s, keep): How can the synergistic integration of solar sail propulsion and ion thrusters optimize spacecraft station-keeping near the Sun? · terms: solar sail, ion propulsion, station-keeping, light pressure, spacecraft dynamics, electrospray thruster, orbital mechanics, solar radiation pressure · queries: solar sail ion thruster synergy / light pressure station keeping / hybrid solar electric propulsion
- `qwen3.5:4b` (38 s, keep): Can hybrid propulsion systems combining solar sails with electric ion thrusters achieve optimal trajectory control in high-radiation environments? · terms: solar sailing, ion propulsion, station-keeping, radiation pressure, low-thrust maneuvering, orbital dynamics, heliospheric environment, propulsive efficiency, trajectory optimization, light sail, electric thruster, solar wind, photon momentum, attitude control, interplanetary transit · queries: hybrid solar sail ion thruster / low thrust station keeping sun / radiation pressure electric propulsion
- `llama3.1:8b` (37 s, keep): Can a solar sail be augmented with a small ion thruster for precise station-keeping near the Sun? · terms: solar sail, ion thruster, station-keeping, light pressure, solar radiation pressure, propulsion system, spacecraft design · queries: solar sail ion thruster station-keeping near Sun / solar radiation pressure propulsion system design / spacecraft station-keeping with solar sail and ion thruster

**r02**

- `gemma4:e4b` (132 s, keep): Can the performance and longevity of miniature Hall thrusters utilizing krypton propellant be maintained within the strict power and thermal constraints of a 3U CubeSat platform? · terms: Hall thruster, CubeSat, krypton propellant, xenon thruster, specific impulse, power budget, channel erosion, miniaturization, electric propulsion, plasma thruster · queries: miniature Hall thruster krypton performance / CubeSat electric propulsion power limitations / Hall thruster channel erosion scaling
- `qwen3.5:4b` (40 s, keep): Can krypton propellant enable efficient low-thrust propulsion in small-scale Hall thruster systems operating within the limited power budgets of CubeSats? · terms: krypton propellant, xenon replacement, low-thrust propulsion, Hall effect thruster, channel erosion, specific impulse, power specific thrust, 3U CubeSat, microthruster, propellant cost, ionization efficiency, discharge voltage, plasma channel, mass flow rate, electric propulsion · queries: krypton propellant Hall thruster efficiency / low power microthruster erosion mechanisms / xenon to krypton substitution CubeSat

**r03**

- `gemma4:e4b` (28 s, keep): How can the integration of dense vector retrieval and keyword-based search improve the accuracy and citation capability of retrieval-augmented generation (RAG) systems over single-method approaches? · terms: Retrieval-Augmented Generation (RAG), Dense vector embedding, Keyword search, Semantic search, Contextual grounding, Information retrieval, Citation generation, Vector database · queries: hybrid retrieval dense vector keyword / RAG system semantic keyword fusion / contextual grounding retrieval augmented generation
- `qwen3.5:4b` (40 s, keep): How can hybrid retrieval methods combining dense vector similarity search with keyword-based exact matching improve the accuracy of small language models when answering questions from private personal knowledge bases? · terms: hybrid retrieval, dense vector embedding, keyword matching, personal knowledge base, small language model, citation tracking, retrieval-augmented generation, semantic similarity, exact match, context window, information retrieval, vector database, term frequency-inverse document frequency, knowledge graph, ground truth · queries: hybrid dense keyword retrieval personal notes / small model citation tracking private data / retrieval augmented generation exact match

**r04**

- `gemma4:e4b` (24 s, keep): What are the required thicknesses of lunar regolith shielding to mitigate cosmic ray and solar particle event radiation doses for lunar habitats, and what is the associated secondary particle generation profile? · terms: lunar regolith, radiation shielding, cosmic ray flux, solar particle events, secondary particle production, space radiation dosimetry, habitat shielding, particle transport simulation · queries: regolith shielding cosmic ray attenuation / lunar habitat radiation dose modeling / secondary particle generation lunar dust
- `qwen3.5:4b` (41 s, keep): What is the optimal thickness of lunar regolith required to attenuate galactic cosmic rays and solar particle events while minimizing secondary radiation production? · terms: lunar regolith, radiation shielding, galactic cosmic rays, solar particle events, attenuation length, secondary radiation, hadronic cascade, proton flux, heavy ion spectrum, effective atomic number, mass thickness, space habitat, radiation dose equivalent, Monte Carlo simulation, geometric albedo · queries: lunar regolith radiation shielding thickness / cosmic ray attenuation lunar soil / secondary particle production space habitat
- `llama3.1:8b` (28 s, keep): What is the radiation shielding effectiveness of lunar regolith and what is the optimal thickness for blocking cosmic rays and solar flares? · terms: lunar regolith, radiation shielding, cosmic rays, solar flares, secondary particle production, galactic cosmic radiation, space weather · queries: lunar regolith radiation shielding effectiveness / galactic cosmic radiation lunar regolith thickness / solar flare radiation protection lunar habitat

**r05**

- `gemma4:e4b` (25 s, keep): Can tabletop gravitational wave detectors be sensitive enough to detect high-frequency gravitational waves generated by the mergers of primordial black holes? · terms: Primordial black holes, Gravitational wave background, High-frequency gravitational waves, Compact binary coalescence, Tabletop interferometry, Stochastic background, Hawking radiation, Waveform modeling · queries: Primordial black hole merger gravitational waves / High frequency gravitational wave detection / Tabletop detector primordial black holes
- `qwen3.5:4b` (43 s, keep): Can tabletop detectors observe high-frequency gravitational wave signals generated by mergers of primordial black holes? · terms: primordial black holes, high-frequency gravitational waves, tabletop interferometer, micro-black hole mergers, strain sensitivity, cosmic microwave background, dark matter candidates, LIGO frequency band, resonant mass detectors, gravitational wave astronomy, early universe cosmology, quantum gravity effects, signal-to-noise ratio, optical cavities, dark matter density · queries: primordial black hole merger frequencies / tabletop detector high frequency GW / micro black hole signal strain sensitivity

**r06**

- `gemma4:e4b` (22 s, keep): Can a self-healing polymer binder mitigate electrode degradation and maintain structural integrity in lithium-ion batteries over extended cycling? · terms: solid-state electrolyte, electrode cracking, polymer binder, cycle life, lithium-ion battery, volume expansion, interfacial stability, electrochemical cycling · queries: self-healing polymer electrode binder / mitigating volume expansion battery / binder integrity lithium cycling
- `qwen3.5:4b` (43 s, keep): Can a self-healing polymer binder prevent lithium-ion electrode cracking and restore structural integrity across thousands of electrochemical cycles? · terms: self-healing polymer, lithium-ion battery, electrode delamination, solid electrolyte interphase, microcrack propagation, cathode cracking, anode swelling, viscoelastic binder, mechanical stress relief, cycle life extension, interfacial adhesion, electrochemical cycling, solid-state battery, crack healing kinetics, structural integrity · queries: self-healing polymer binder lithium ion / crack healing cathode delamination mechanism / viscoelastic binder electrode stability cycling

**r07**

- `gemma4:e4b` (22 s, keep): How can miniaturized, robust atom interferometers be developed to provide autonomous navigation capabilities independent of Global Positioning System (GPS) signals? · terms: atom interferometry, quantum sensing, inertial navigation system (INS), acceleration measurement, rotation sensing, GPS jamming mitigation, miniaturization, quantum metrology · queries: miniaturized atom interferometer navigation / quantum inertial sensing GPS-denied / robust quantum navigation platforms
- `qwen3.5:4b` (42 s, keep): How can miniaturized atom interferometers enable GPS-denied inertial navigation for autonomous underwater vehicles and aircraft? · terms: atom interferometry, cold atoms, inertial navigation system, GPS denial, Sagnac effect, gravitational redshift, quantum metrology, microfabrication, vibration isolation, magnetic shielding, accelerometer, gyroscope, autonomous underwater vehicle, dead reckoning, quantum state coherence · queries: miniaturized atom interferometer sensors / GPS denied inertial navigation cold atoms / quantum sensor vibration isolation submarine
- `llama3.1:8b` (29 s, keep): Can atom interferometers be miniaturized and made robust for navigation applications? · terms: atom interferometry, quantum sensing, navigation systems, GPS jamming, accelerometer, gyroscope, inertial navigation, microelectromechanical systems (MEMS), optical interferometry · queries: atom interferometry navigation applications / quantum sensors for navigation systems / miniaturized inertial navigation systems

**r08**

- `gemma4:e4b` (24 s, keep): How can advanced magnetic confinement geometries, such as those in stellarators, maintain stable, high-temperature plasma without relying on plasma current drive? · terms: stellarator, magnetic confinement fusion, plasma stability, tokamak disruption, superconducting magnet, plasma confinement, non-inductive current drive, high-temperature superconductor · queries: stellarator plasma stability magnetic confinement / high-temperature superconductor fusion magnets / non-inductive plasma current drive
- `qwen3.5:4b` (44 s, keep): How can high-temperature superconductors enable cost-effective stellarator construction by eliminating plasma-induced currents and mitigating magnetic disruptions? · terms: stellarator, high-temperature superconductors, magnetic confinement, plasma current, neoclassical tearing modes, toroidal field coils, heliotron, spheromak, disruption mitigation, superconducting tape, magnetostatic equilibrium, tokamak comparison, plasma stability, RMP coils, inductive current drive · queries: high-temperature superconductor stellarator coils / plasma current free magnetic confinement / stellarator disruption mitigation mechanisms

**r09**

- `gemma4:e4b` (22 s, keep): Does sleep facilitate the consolidation of motor skills, specifically musical chord progressions? · terms: motor skill acquisition, procedural memory, sleep-dependent memory consolidation, musical skill learning, long-term potentiation, sleep spindles, motor learning, neural plasticity · queries: sleep consolidation motor skills / procedural memory musical practice / sleep spindles skill learning
- `qwen3.5:4b` (38 s, keep): Does offline neural consolidation during sleep enhance the motor memory acquisition of complex musical sequences? · terms: sleep-dependent memory consolidation, motor skill learning, musical sequence retention, offline practice, chord progression, procedural memory, slow-wave sleep, REM sleep, neural replay, cortico-cerebellar loop, motor cortex plasticity, skill acquisition, auditory-motor integration · queries: sleep dependent motor skill consolidation music / offline practice neural replay chord progression / slow wave sleep procedural memory acquisition

**r10**

- `gemma4:e4b` (22 s, keep): How does the type of flour (e.g., whole rye vs. white wheat) influence the rate and final pH of sourdough starter fermentation? · terms: lactic acid bacteria, yeast metabolism, fermentation kinetics, pH measurement, whole grain flour, wheat flour, starter culture, acid production · queries: flour type sourdough pH kinetics / whole rye lactic acid production / wheat flour starter acidity
- `qwen3.5:4b` (41 s, keep): How does the carbohydrate composition of different flours influence the acidification rate and final pH of sourdough starters? · terms: amylase activity, gluconeogenesis, lactic acid bacteria, heterofermentative, homolactic fermentation, starch hydrolysis, fermentation kinetics, pH profile, sourdough starter, grain protein matrix, soluble sugars, acetic acid production, yeast co-fermentation, substrate availability, microbial ecology · queries: flour starch composition sourdough pH / lactic acid bacteria substrate preference rye wheat / amylase activity fermentation kinetics bread starter
- `llama3.1:8b` (26 s, keep): Does whole rye flour promote higher acidity in sourdough starters compared to white wheat flour due to increased substrate availability? · terms: sourdough starter, flour type, substrate availability, acidity, pH measurement, lactic acid bacteria, microbial fermentation · queries: sourdough starter acidity flour type effect / lactic acid bacteria substrate availability impact / pH measurement microbial fermentation kinetics

**r11**

- `gemma4:e4b` (23 s, keep): What is the quantitative flux of carbon allocation between host plants and mycorrhizal fungal networks, and what dictates the directionality of this resource transfer? · terms: mycorrhizal symbiosis, carbon allocation, rhizosphere, intraspecific resource transfer, fungal network, sugar translocation, plant-fungal interaction, carbon partitioning · queries: carbon flux mycorrhizal networks / fungal resource allocation trees / sugar transfer plant symbiosis
- `qwen3.5:4b` (42 s, keep): What are the quantitative fluxes of carbon and nutrients mediated by mycorrhizal networks between host plants, and what determines the directionality of resource transfer? · terms: mycorrhizal networks, carbon allocation, nutrient translocation, root exudates, hyphal foraging, sugar transport, plant-fungal symbiosis, subsidy hypothesis, resource competition, soil carbon dynamics, host control, fungal dominance, photosynthate distribution, trophic interactions, mycorrhizal colonization · queries: quantitative carbon flux mycorrhizal networks / directionality nutrient transfer host fungi / root exudate regulation fungal foraging

**r12**

- `gemma4:e4b` (21 s, keep): What is the optimal spacing interval for spaced repetition to maximize long-term memory retention? · terms: spaced repetition, long-term potentiation, memory consolidation, forgetting curve, retrieval practice, encoding specificity, distributed practice · queries: optimal spacing interval memory retention / spaced repetition forgetting curve / distributed practice vs massed learning
- `qwen3.5:4b` (39 s, keep): What is the optimal temporal interval for spaced repetition to maximize long-term retention compared to massed practice? · terms: spaced repetition, massed practice, forgetting curve, cognitive load theory, interleaved practice, long-term memory consolidation, retrieval practice, spacing effect, Ebbinghaus forgetting curve, dual n-back task, active recall, consolidation window, memory decay rate, optimal learning interval, cramming · queries: optimal spacing interval spaced repetition / massed practice vs spaced retention / forgetting curve optimal review gap

**r13**

- `gemma4:e4b` (21 s, keep): Does exposure to short-wavelength light from electronic devices before sleep delay circadian rhythmicity? · terms: melatonin suppression, circadian rhythm, blue-light emission, sleep latency, sleep onset, retinal photoreceptors, sleep hygiene, light exposure · queries: blue light melatonin suppression sleep / screen time circadian rhythm delay / short wavelength light sleep onset
- `qwen3.5:4b` (40 s, keep): What is the causal relationship between nocturnal exposure to smartphone screen illumination and delayed sleep onset? · terms: circadian rhythm, melatonin suppression, blue-light hazard, sleep latency, actigraphy, photostimulation, retinal ganglion cells, electromagnetic sensitivity, nocturnal wakefulness, light exposure threshold, sleep-wake cycle, chromatic adaptation, photic entrainment, darkness adaptation, blue light filter · queries: smartphone blue light sleep latency / nocturnal screen exposure circadian rhythm / melatonin suppression artificial lighting
- `llama3.1:8b` (26 s, keep): Does nocturnal exposure to smartphone screen light affect sleep timing or wakefulness duration? · terms: circadian rhythm, blue light emission, sleep latency, wakefulness duration, screen time, melatonin suppression, sleep timing · queries: blue light exposure sleep timing / smartphone screen time melatonin suppression / nocturnal screen light effects on sleep

**r14**

- `gemma4:e4b` (26 s, keep): Can a compact language model be effectively prompted and fine-tuned to answer domain-specific questions while providing verifiable citations to provided source documents? · terms: Local LLM inference, Retrieval-Augmented Generation (RAG), Context window management, Citation faithfulness, Parameter-efficient fine-tuning (PEFT), Knowledge grounding, Small language models (SLMs) · queries: RAG small language model citation / Local LLM knowledge grounding / SLM context-aware question answering
- `qwen3.5:4b` (40 s, keep): Can small-scale local language models achieve retrieval-augmented generation performance comparable to large models when provided with curated context? · terms: local LLM, retrieval-augmented generation, context window, citation grounding, parameter efficiency, inference latency, knowledge distillation, few-shot prompting, RAG pipeline, contextual compression, model size scaling, local inference, retrieval accuracy, generative citation, notebook integration · queries: small local LLM RAG performance / citation grounding small models / parameter efficient retrieval augmentation

**r15**

- `gemma4:e4b` (22 s, keep): To what extent do fragmented floral resources in urban green spaces support wild bee populations? · terms: urban ecology, pollinator diversity, floral resource availability, bee foraging behavior, habitat fragmentation, urban biodiversity, nectar provisioning · queries: urban floral resources wild bees / fragmented habitat pollinator support / balcony gardening bee visitation rates
- `qwen3.5:4b` (40 s, keep): What is the ecological impact of fragmented urban floral resources on native bee populations? · terms: urban ecology, fragmentation effects, native pollinators, resource dispersion, balcony gardening, metapopulation dynamics, foraging range, habitat connectivity, anthropogenic landscape, pollinator decline, urban biodiversity, seasonal resource availability, carrying capacity, gene flow, colony persistence · queries: fragmented urban floral resources native bees / balcony gardening impact pollinator populations / resource dispersion effect wild bee foraging

**r16**

- `gemma4:e4b` (22 s, keep): What are the mechanisms governing the low friction observed on ice surfaces, particularly in relation to thin liquid film dynamics? · terms: tribology, ice friction, thin water film, lubrication, shear stress, meltwater layer, contact mechanics, superlubricity · queries: ice friction thin water film / lubrication mechanisms on ice / shear stress ice surface
- `qwen3.5:4b` (41 s, keep): What is the physical mechanism responsible for the low friction of ice at sub-zero temperatures? · terms: amorphous solid water, quasi-liquid layer, hydrogen bonding network, phonon-mediated melting, pressure-induced melting, friction coefficient, surface premelting, van der Waals forces, ice Ih, thermodynamic phase transition, shear stress, capillary condensation, melting point depression, molecular dynamics simulation, tribology · queries: quasi-liquid layer ice friction / pressure melting point ice Ih / molecular dynamics ice surface sliding
- `llama3.1:8b` (22 s, valid, not uses_terms): What is the mechanism behind the slipperiness of ice, particularly in relation to the presence of a thin water layer? · terms: supercooling, surface tension, hydrophobicity, tribology, ice-water interface · queries: supercooling effect on ice surface / tribological properties of ice-water interface / hydrophobicity of ice surface at low temperatures

**r17**

- `gemma4:e4b` (22 s, keep): Does the act of explaining a concept to another individual significantly enhance the depth or retention of the explainer's own understanding? · terms: self-explanation, metacognition, knowledge transfer, retrieval practice, elaboration, cognitive load, instructional design · queries: self-explanation effect knowledge retention / teaching effect metacognitive improvement / elaboration retrieval practice learning
- `qwen3.5:4b` (41 s, keep): Does the act of generating an explanation for another person enhance the learner's own conceptual understanding compared to passive review? · terms: learning by teaching, Feynman technique, active recall, cognitive load theory, metacognition, generative learning, explanatory depth, conceptual change, self-explanation effect, knowledge retention, principle of dual coding, working memory capacity, schema construction, retrieval practice, pedagogical content knowledge · queries: learning by teaching cognitive benefits / generative explanation knowledge retention / Feynman technique conceptual understanding

**r18**

- `gemma4:e4b` (24 s, keep): How does the operational efficiency and performance of heat pump systems degrade when installed in thermally inefficient, older residential structures during sub-freezing ambient conditions? · terms: heat pump performance, thermal bridging, building envelope integrity, low-temperature operation, residential energy efficiency, draft infiltration, Coefficient of Performance (COP), retrofitting thermal dynamics · queries: heat pump efficiency old buildings / low temperature heat pump performance / thermal performance retrofitting residential
- `qwen3.5:4b` (42 s, keep): How do building envelope thermal losses affect the coefficient of performance and heating capacity of air-source heat pumps in poorly insulated historic housing during sub-zero outdoor temperatures? · terms: coefficient of performance, air-source heat pump, building envelope, thermal bridging, U-value, sub-zero temperature, insulation deficit, heat loss rate, draft infiltration, thermodynamic efficiency, historic housing, terrace house, heating capacity, climate control, energy performance certificate · queries: heat pump COP sub-zero historic homes / thermal bridging air source heat pump efficiency / draft infiltration impact on HVAC performance

**r19**

- `gemma4:e4b` (21 s, keep): How does auditory entrainment, specifically matching music tempo to running cadence, affect perceived exertion during running? · terms: auditory entrainment, running cadence, perceived exertion, tempo matching, biomechanics, motor control, rhythmic auditory stimulation · queries: music tempo running cadence perceived exertion / rhythmic auditory stimulation running performance / auditory entrainment gait synchronization
- `qwen3.5:4b` (41 s, keep): Does auditory entrainment of running stride frequency via music tempo reduce perceived exertion? · terms: auditory entrainment, stride frequency, tempo-matching, perceived exertion, running economy, motor synchronization, rhythmic coupling, muscle activation, metronome effect, central governor theory, cognitive load, gait variability, temporal processing, neuromuscular coordination, aerobic capacity · queries: music tempo running economy study / auditory entrainment stride frequency / rhythmic cueing perceived exertion
- `llama3.1:8b` (20 s, keep): Does synchronizing running cadence with music tempo influence perceived exertion? · terms: tempo, cadence, perceived exertion, running economy, exercise psychology, music cognition · queries: tempo and running cadence affect perceived exertion / music tempo synchronization and exercise economy / exercise psychology and music cognition

**r20**

- `gemma4:e4b` (22 s, keep): How does the integration of spaced repetition algorithms affect the long-term retention and accuracy of interval-recognition tasks in auditory skill acquisition? · terms: auditory perception, spaced repetition, interval recognition, long-term potentiation, auditory training, memory consolidation, skill acquisition, temporal discrimination · queries: spaced repetition auditory skill retention / interval recognition memory consolidation / auditory perception spaced learning
- `qwen3.5:4b` (40 s, keep): How can auditory interval-recognition tasks be optimized using spaced repetition scheduling to maximize retention? · terms: auditory discrimination, interval recognition, spaced repetition, forgetting curve, optimal spacing, recall latency, musical pitch perception, interval training, cognitive load, retrieval practice, interleaved scheduling, auditory memory, procedural learning, scheduling algorithms, forgetting rate · queries: spaced repetition auditory training / interval recognition forgetting curve / optimal spacing musical pitch recall

**r21**

- `gemma4:e4b` (22 s, keep): Can cellulose produced by kombucha fermentation be utilized as a viable biopolymer for biomedical or packaging applications? · terms: kombucha fermentation, cellulose biopolymer, biofilm matrix, exopolysaccharide, biomaterial scaffold, microbial cellulose, packaging material, wound dressing · queries: microbial cellulose packaging applications / kombucha cellulose biomedical scaffolds / exopolysaccharide biopolymer synthesis
- `qwen3.5:4b` (43 s, valid, not uses_terms): Can cellulose-producing microorganisms isolated from kombucha SCOBY be utilized for the biosynthesis of biodegradable packaging materials or wound dressings? · terms: SCOBY, Acetobacter, gluconic acid bacteria, extracellular polymeric substances, biopolymer production, cellulose synthesis, microbial fermentation, biodegradable packaging, wound dressing, biofabrication, hydrogel matrix, cell wall structure, saccharomyces cerevisiae, heterofermentative metabolism, circular economy materials · queries: SCOBY cellulose biosynthesis / Acetobacter biodegradable packaging / microbial cellulose wound dressings

**r22**

- `gemma4:e4b` (19 s, keep): How do environmental cues influence the formation and maintenance of behavioral habits? · terms: habit formation, cue-based learning, behavioral priming, stimulus-response conditioning, automaticity, cue association, behavioral persistence · queries: cue association habit formation / stimulus response conditioning habits / behavioral priming automaticity
- `qwen3.5:4b` (38 s, keep): How do environmental triggers and behavioral priming mechanisms sustain the persistence of specific motor routines? · terms: behavioral priming, cue-dependent learning, habit formation, contextual triggers, automaticity, procedural memory, stimulus-response association, operant conditioning, temporal contiguity, cognitive load, neuroplasticity, motor cortex, basal ganglia, cue reactivity, habit loop · queries: cue-dependent habit formation mechanisms / environmental triggers procedural memory / stimulus response association motor routines
- `llama3.1:8b` (23 s, keep): What is the role of existing behavioral routines in habit formation and retention? · terms: habit formation, cue-dependent habits, behavioral routine, habit retention, habit maintenance, implementation intentions, habit tracking · queries: cue-dependent habit formation in behavioral psychology / role of existing routines in habit maintenance / implementation intentions and habit tracking

**r23**

- `gemma4:e4b` (20 s, keep): Can unsupervised clustering of document embeddings effectively identify recurring thematic concerns within a personal journal corpus? · terms: semantic embedding, topic modeling, document clustering, natural language processing, text representation, latent semantic indexing, corpus analysis · queries: clustering journal entries embeddings / topic modeling personal narrative data / semantic similarity text corpus
- `qwen3.5:4b` (38 s, keep): Can latent semantic representations derived from unstructured journal text be clustered to identify recurring thematic patterns? · terms: natural language processing, word embeddings, topic modeling, clustering algorithms, semantic similarity, unstructured data, latent space, text mining, recurring themes, document analysis, vector representation, unsupervised learning, sentiment analysis, topic extraction, linguistic patterns · queries: clustering word embeddings journal entries / unsupervised topic modeling text analysis / semantic similarity recurring themes NLP

**r24**

- `gemma4:e4b` (22 s, keep): What chemical compounds are responsible for the characteristic scent released from dry soil upon contact with precipitation? · terms: petrichor, geosmin, terpenes, soil volatile organic compounds, hydrophilic compounds, atmospheric chemistry, precipitation dynamics · queries: geosmin release soil moisture / petrichor volatile organic compounds / rain scent chemical composition
- `qwen3.5:4b` (41 s, keep): What chemical compounds are responsible for the distinct odor of dry soil immediately preceding rainfall? · terms: petrichor, geosmin, actinobacteria, strigamides, soil microbiome, evaporation rate, concentration gradient, terpenes, bacterial metabolism, atmospheric deposition, hydrophobicity, organic matter, microbial activity, volatile organic compounds, strigolactones · queries: geosmin concentration dry soil rain / petrichor compound bacterial origin / soil volatile organic compounds evaporation

**r25**

- `gemma4:e4b` (21 s, keep): What is the effect of short-duration napping on post-lunch cognitive performance and alertness? · terms: napping, cognitive function, alertness, sleep inertia, post-lunch dip, sleep polyphasic, wakefulness, sleep quality · queries: napping effect on cognitive performance / sleep inertia short naps / post-lunch alertness intervention
- `qwen3.5:4b` (40 s, keep): What is the optimal duration of post-prandial napping to maximize afternoon cognitive performance without inducing sleep inertia? · terms: sleep inertia, postprandial somnolence, cognitive performance, reaction time, alertness restoration, REM sleep, slow-wave sleep, circadian rhythm, glycemic response, monotonic rest, executive function, attentional control, sleep fragmentation, hypnagogic state, restorative sleep · queries: optimal nap duration cognitive performance / postprandial sleep inertia mechanisms / short naps afternoon alertness study
- `llama3.1:8b` (26 s, keep): Does a short post-lunch nap improve afternoon cognitive performance or induce sleep inertia? · terms: ultradian rhythm, sleep inertia, circadian rhythm, afternoon slump, cognitive performance, sleep-wake cycle, REM sleep, non-rapid eye movement sleep · queries: short nap effects on cognitive performance / ultradian rhythm and sleep-wake cycle / sleep inertia and afternoon slump

**r26**

- `gemma4:e4b` (22 s, keep): What material properties are required for a tether capable of maintaining structural integrity against gravitational loading in a geostationary orbit? · terms: tensile strength, specific strength, material anisotropy, structural integrity, gravitational loading, composite materials, carbon nanotube, high-modulus fiber · queries: tensile strength tether materials / specific strength space structure / high modulus fiber orbital mechanics
- `qwen3.5:4b` (40 s, keep): What material properties are required for a tether to withstand its own tensile stress in a geostationary orbit? · terms: carbon nanotube, graphene, tensile strength, specific strength, geostationary orbit, Yamamoto limit, mass density, centrifugal force, tether dynamics, space elevator, Young's modulus, breakup velocity, interatomic bonding, carbon allotrope, structural integrity · queries: carbon nanotube space elevator cable / maximum tensile strength tether orbit / graphene specific strength geostationary

**r27**

- `gemma4:e4b` (22 s, keep): How does extended cold proofing affect the Maillard reaction kinetics and resulting crust coloration in bread? · terms: Maillard reaction, browning kinetics, fermentation rate, starch gelatinization, caramelization, cold proofing, crust colorimetry, sugar availability, enzyme activity · queries: cold proofing crust browning kinetics / Maillard reaction extended fermentation / sugar availability bread crust color
- `qwen3.5:4b` (39 s, keep): How do extended cold fermentation periods influence the Maillard reaction kinetics and resulting crust coloration in bread? · terms: Maillard reaction, cold proofing, fermentation time, reducing sugars, caramelization, melanoidins, yeast metabolism, glucose, fructose, browning index, starch hydrolysis, dextrinization, oxidation, chromophores, proofing temperature · queries: cold fermentation Maillard reaction bread / reducing sugars crust browning mechanism / extended proofing time color development

**r28**

- `gemma4:e4b` (21 s, keep): How does deliberate, slow practice influence the acquisition and execution of motor skills at high performance levels? · terms: motor learning, deliberate practice, skill acquisition, motor control, procedural memory, motor imagery, rate of performance, motor schema · queries: slow practice motor skill transfer / deliberate practice rate of performance / motor learning slow vs fast execution
- `qwen3.5:4b` (38 s, keep): How does slow-speed motor skill training enhance performance during high-speed execution? · terms: motor learning, rate of movement, temporal scaling, kinematic chain, error correction, cognitive load, neural adaptation, procedural memory, velocity control, muscle activation, feedback loop, skill acquisition, temporal precision, rate-dependent learning, neuromuscular coordination · queries: slow practice effect motor performance / rate scaling skill acquisition research / temporal precision training high speed
- `llama3.1:8b` (26 s, keep): What neural mechanisms underlie the retention of motor skills acquired through slow practice, and how do these mechanisms facilitate performance at faster tempos? · terms: motor learning, temporal processing, neural plasticity, skill retention, practice schedule, tempo-dependent learning, muscle memory · queries: tempo-dependent motor learning neural mechanisms / slow practice retention of motor skills / neural plasticity and tempo-dependent learning

**r29**

- `gemma4:e4b` (22 s, keep): What is the required solar array area to power an ion thruster for a Mars interplanetary mission within a specified timeframe? · terms: ion propulsion, solar array efficiency, spacecraft power budget, interplanetary trajectory, specific impulse, solar cell degradation, thrust-to-power ratio, Mars transit time · queries: ion thruster power requirements Mars / solar array sizing electric propulsion / spacecraft power budget ion drive
- `qwen3.5:4b` (42 s, keep): What is the required photovoltaic array area for a small electric propulsion spacecraft to achieve a specific interplanetary transit trajectory? · terms: electric propulsion, ion thruster, specific impulse, photovoltaic array, propellant mass fraction, delta-v budget, Mars transfer orbit, solar sail, power-to-thrust ratio, interplanetary mission design, mass optimization, heliocentric trajectory, electrostatic propulsion, propellant efficiency, spacecraft mass · queries: ion thruster solar power mass optimization / Mars transfer orbit electric propulsion sizing / photovoltaic array area specific impulse calculation

**r30**

- `gemma4:e4b` (20 s, keep): How does the modality of reading (print vs. digital screen) affect long-term memory retention? · terms: cognitive load, reading comprehension, encoding specificity, visual perception, working memory, digital reading, print media, memory retention · queries: print vs digital reading retention / modality effect on memory encoding / cognitive load digital reading
- `qwen3.5:4b` (38 s, keep): Does modality affect memory retention for identical textual content? · terms: cognitive load, episodic memory, declarative memory, visual working memory, attentional blink, dual coding theory, reading span, prolonged exposure, retention interval, modal effect, cognitive reflection, textual fidelity, perceptual fluency, encoding specificity, memory consolidation · queries: modality effect memory retention / paper versus screen reading recall / visual working memory text encoding

</details>

## radar_judge

Real arXiv papers for each idea, labelled related or not by hand. The radar's pick (one per idea, production thresholds) must be related; one must be found if any is.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `qwen3.5:4b` | 37 | 37/37 (100%) | 37/37 (100%) | 16/37 (43%) | agreement 0.74 | 66 | 69 |
| `qwen3.5:4b` (same cases) | 13 | 13/13 (100%) | 13/13 (100%) | 7/13 (54%) | agreement 0.77 | 65 | 70 |
| `gemma4:e4b` | 13 | 13/13 (100%) | 13/13 (100%) | 4/13 (31%) | agreement 0.50 | 57 | 60 |
| `llama3.1:8b` | 13 | 13/13 (100%) | 13/13 (100%) | 4/13 (31%) | agreement 0.53 | 98 | 103 |

Properties (valid answers):

- `qwen3.5:4b`: no_wrong_match 16/37, found_one 37/37
- `gemma4:e4b`: no_wrong_match 4/13, found_one 13/13
- `llama3.1:8b`: no_wrong_match 4/13, found_one 13/13

<details><summary>Every answer</summary>

**battery-that-heals-itself**

- `qwen3.5:4b` (70 s, keep): 1 ✗ weak: Predicts battery lifetime from early cycle data using machine learning, which does not address self-healing mechanisms.; 2 ✗ weak: Studies binder-free sodium-ion anodes and SEI formation, avoiding the polymer binder healing mechanism you need.; 3 ✓ strong: Models how dissolved polymer binders migrate during electrode drying, directly relevant to your binder integrity idea.; 4 ✗ weak: Analyzes phase separation in charged polymer blends but does not address mechanical healing or battery electrodes.; 5 ✗ some: Simulates ion-polymer interactions in water-soluble systems, which is only loosely related to solid-state batteries.
- `gemma4:e4b` (57 s, keep): 1 ✓ weak: This paper focuses on predicting battery life, which relates to the cycle life aspect of your idea.; 2 ✓ some: This paper discusses binder-free electrodes, which is related to the structural integrity aspect of your idea.; 3 ✓ some: This paper models binder migration during electrode drying, which is relevant to binder behavior in your idea.; 4 ✓ some: This paper studies polymer blends and ion aggregation, which relates to the polymer binder aspect of your idea.; 5 ✓ weak: This paper investigates ion and polymer hydration, which is relevant to the polymer binder's interaction with ions in your idea.
- `llama3.1:8b` (101 s, keep): 1 ✗ weak: Predicts battery lifetime, which is related to the cycle life your idea aims to extend.; 2 ✗ weak: Studies SEI formation and cycle stability in sodium-ion batteries, which is not directly related to your lithium-ion battery idea.; 3 ✓ strong: Models binder migration during electrode drying, which is relevant to your idea's focus on preventing electrode cracking due to binder flow.; 4 ✗ weak: Investigates microphase separation and ionic aggregation in polymer blends, which is not directly related to your idea's focus on self-healing polymers in batteries.; 5 ✗ weak: Studies ion and polymer hydration, which is not directly related to your idea's focus on self-healing polymers in batteries.

**bees-and-city-gardens**

- `qwen3.5:4b` (67 s, valid, not no_wrong_match): 1 ✓ strong: Quantifies bumble bee behavior in colonies using AI, relevant to measuring native pollinator activity.; 2 ✓ some: Models collective foraging cascades and spatial coordination mechanisms in swarms.; 3 ✗ weak: Analyzes urban mobility patterns and work-trip concentration across U.S. metropolitan areas.; 4 ✗ weak: Develops methods to retrieve transferable ideas across scientific fields using large datasets.; 5 ✗ some: Examines municipal code provisions regarding climate hazards and their alignment with city risk profiles.
- `gemma4:e4b` (60 s, valid, not no_wrong_match): 1 ✓ some: This paper offers methods to quantify bee behavior, which could apply to studying native bee foraging in your idea.; 2 ✓ some: This models how foraging recruitment spreads, which relates to how pollinators might use scattered floral resources in your idea.; 3 ✗ weak: This studies urban mobility patterns, which is related to the broader context of urban ecology in your idea.; 4 ✗ weak: This paper is about finding transferable ideas across fields, which is a meta-methodology for your research idea.; 5 ✗ weak: This analyzes municipal codes regarding climate risk, which is too far removed from pollinator ecology for your idea.
- `llama3.1:8b` (99 s, valid, not no_wrong_match): 1 ✓ weak: Studies bumble bee behavior, which is relevant to understanding pollinator ecology in urban gardens.; 2 ✓ strong: Models collective foraging behavior, which is relevant to understanding pollinator connectivity in urban gardens.; 3 ✗ weak: Examines the impact of hybrid work on urban mobility, which is not directly related to your idea about bees and city gardens.; 4 ✓ some: Develops a method for cross-pollination retrieval, which could be useful for identifying transferable ideas in pollinator ecology.; 5 ✗ weak: Analyzes municipal codes to understand how cities prepare for climate risks, which is not directly related to your idea about bees and city gardens.

**bread-crust-colour**

- `qwen3.5:4b` (70 s, valid, not no_wrong_match): 1 ✗ weak: Studies cheese temperature in cold chains, unrelated to bread crust browning chemistry.; 2 ✗ weak: Examines cosmic-ray formation of sugars in interstellar ice, not bread fermentation.; 3 ✓ strong: Analyzes circular dichroism and chromophore interactions, relevant to crust coloration physics.; 4 ✗ weak: Describes machine learning test-time training, unrelated to food chemistry or fermentation.; 5 ✗ some: Models microbial fermentation producing gases on Enceladus, not bread crust browning.
- `gemma4:e4b` (58 s, valid, not no_wrong_match): 1 ✗ weak: This paper studies temperature evolution in a cold chain, which relates to the thermal conditions of your idea.; 2 ✗ weak: This paper discusses the formation of a ketose in cold ice, which relates to sugar chemistry in your idea.; 3 ✓ strong: This paper investigates how chromophores interact to generate color, which is relevant to your idea's focus on crust color.; 4 ✗ weak: This paper describes a machine learning training method and is not relevant to your idea.; 5 ✓ some: This paper models fermentation and amino acid use, which relates to the metabolic aspects of your idea.
- `llama3.1:8b` (103 s, valid, not no_wrong_match): 1 ✗ weak: Studies the temperature evolution of food products during cold chain, which is related to your idea's cold fermentation period.; 2 ✗ weak: Examines the formation of sugars in interstellar ice, which is not directly related to your idea's focus on bread crust coloration.; 3 ✓ strong: Investigates the microscopic origins of circular dichroism in coupled molecular dimers, which is relevant to your idea's chromophore composition.; 4 ✗ weak: Proposes a method for parallel test-time training, which is not directly related to your idea's focus on bread crust coloration.; 5 ✗ weak: Explores an alternative metabolism based on fermentation-driven heterotrophy, which is not directly related to your idea's focus on bread crust coloration.

**cramming-versus-spacing**

- `qwen3.5:4b` (64 s, valid, not no_wrong_match): 1 ✗ weak: Studies how repetition counts change with model scale in AI pretraining.; 2 ✓ strong: Introduces a neural architecture separating short-term and long-term memory states.; 3 ✓ strong: Proposes a framework where repeated exposure reinforces patterns while forgetting selects them.; 4 ✓ some: Distinguishes between what agents retain and what they retrieve in bounded memory systems.; 5 ✗ weak: Tests large language models on reconstructing temporal relationships within narratives.
- `gemma4:e4b` (64 s, valid, not no_wrong_match): 1 ✓ some: This paper studies how repetition counts change with model size, relating to the optimal number of review intervals in your idea.; 2 ✓ some: This paper introduces a memory architecture separating short-term and long-term states, relevant to memory consolidation in your idea.; 3 ✓ strong: This paper models selective retention under persistent forgetting, directly addressing the concept of forgetting in your idea.; 4 ✓ strong: This paper examines how retention and selection interact in bounded memory, which relates to optimal review timing in your idea.; 5 ✗ weak: This paper focuses on temporal reasoning in LLMs, which is too far removed from the core memory retention question of your idea.
- `llama3.1:8b` (100 s, valid, not no_wrong_match): 1 ✗ weak: Studies the effect of repetition count on model performance, which is related to your idea's concept of optimal spacing.; 2 ✓ strong: Introduces a recurrent architecture that combines rapid processing and long-term retention, which is relevant to your idea's concept of spaced repetition.; 3 ✓ strong: Proposes a framework for selective retention in neural networks, which is related to your idea's concept of optimal spacing and retention.; 4 ✓ some: Evaluates the effect of retention and selection rules on agent performance, which is relevant to your idea's concept of optimal spacing and retention.; 5 ✓ weak: Tests the ability of large language models to understand temporal relations, which is related to your idea's concept of spaced repetition and retention.

**ear-training-with-spaced-repetition**

- `qwen3.5:4b` (63 s, valid, not no_wrong_match): 1 ✓ some: Analyzes forgetting mechanics in online learning, which parallels the forgetting curve concept in your idea.; 2 ✗ weak: Describes test-time training algorithms unrelated to auditory retention or spaced repetition scheduling.; 3 ✓ some: Studies spurious forgetting in neural networks, offering theoretical insight into memory dynamics relevant to your idea.; 4 ✗ weak: Focuses on music visualization tools rather than the cognitive mechanisms of auditory training or retention.; 5 ✗ weak: Addresses pitch correction without reference tracks, a practical application of auditory discrimination but not spaced repetition.

**embeddings-for-my-journal**

- `qwen3.5:4b` (66 s, keep): 1 ✓ strong: Proposes TopicMerge to combine efficient clustering with LLMs for better topic performance and scalability.; 2 ✓ strong: Introduces vMF Sentence LDA to model topics using sentence embeddings instead of words.; 3 ✓ strong: Presents SentenceETM for assigning topics to sentences using both lexical and contextual evidence.; 4 ✗ weak: Defines SCAPE-T to measure semantic complexity via transformer attention metrics.; 5 ✗ weak: Studies scaling and distilling text embeddings for diffusion models rather than clustering.

**fungal-internet**

- `qwen3.5:4b` (65 s, valid, not no_wrong_match): 1 ✗ weak: Studies root overlap and competition in vegetation models, not fungal nutrient fluxes.; 2 ✗ weak: Reviews sparsity constraints in control engineering, unrelated to plant-fungal biology.; 3 ✗ weak: Analyzes carbon emissions in LLM datacenters, not biological carbon transfer between plants and fungi.; 4 ✗ weak: Reviews model predictive control for wind turbines, unrelated to mycorrhizal networks.; 5 ✓ some: Provides a multimodal dataset for detecting water stress in sugar beets, relevant to plant physiology but not fungal networks.

**fusion-with-magnets-that-bend**

- `qwen3.5:4b` (66 s, keep): 1 ✓ strong: Introduces reversed toroidal field coils to decouple coil constraints and enable more compact stellarator designs.; 2 ✗ weak: Studies tokamak disruption prevention via magnetic feedback, which applies only to tokamaks not stellarators.; 3 ✓ strong: Designs a hybrid stellarator-mirror concept using optimized poloidal omnigenous coils for confinement.; 4 ✓ some: Analyzes stochastic optimization methods to improve robustness against manufacturing and assembly errors in stellarator coils.; 5 ✗ weak: Examines temperature relaxation between plasma species in inertial confinement fusion, unrelated to magnetic confinement.

**gravity-waves-from-tiny-black-holes**

- `qwen3.5:4b` (68 s, keep): 1 ✓ strong: Reviews primordial black hole formation models and observational testing methods relevant to your idea.; 2 ✓ strong: Calculates scalar-induced gravitational wave spectra from primordial black holes in a specific supersymmetric model.; 3 ✗ weak: Studies pulsar glitch detection with current and future detectors, not primordial black hole mergers.; 4 ✗ weak: Proposes low-frequency detection using gravito-magnetism, whereas your idea targets high frequencies.; 5 ✓ some: Describes a tabletop kHz detector concept that could serve as a method for your high-frequency search.

**habits-and-cues**

- `qwen3.5:4b` (62 s, keep): 1 ✓ weak: Evaluates habit inference from weak evidence in agent memory systems.; 2 ✗ weak: Studies causal bounds for detecting monitored behaviors in large language models.; 3 ✗ weak: Measures behavioral compositionality and interaction order in sparse autoencoder representations.; 4 ✗ weak: Analyzes inference dynamics and contextual influence stability in large language models.; 5 ✗ weak: Identifies task-advancing action chunks using human interventions for robotic manipulation.

**hall-thruster-cubesat**

- `qwen3.5:4b` (66 s, keep): 1 ✗ weak: Studies liquid xenon flow in positron targets, not krypton Hall thrusters.; 2 ✓ strong: Analyzes power fluctuations and breathing waveforms in Hall-thruster plumes.; 3 ✗ weak: Investigates topological Hall effects in skyrmions, unrelated to propulsion.; 4 ✗ weak: Examines particle erosion during Mars entry, not miniaturized thruster scaling.; 5 ✗ weak: Describes optical imaging in xenon time projection chambers for dark matter.

**heat-pumps-in-old-houses**

- `qwen3.5:4b` (65 s, keep): 1 ✗ weak: Studies software vulnerability repair using historical data, unrelated to building heat pumps.; 2 ✗ weak: Describes quantum geometric heat pumping, a theoretical concept distinct from air-source heat pumps.; 3 ✗ weak: Develops shape reconstruction theory using heat conduction equations, not building thermal losses.; 4 ✗ weak: Models air quality forecasting with physics-informed neural networks, unrelated to heating efficiency.; 5 ✗ weak: Measures acousto-electric effects in semiconductors at low temperatures, not building heat pumps.
- `gemma4:e4b` (56 s, keep): 1 ✗ weak: This paper discusses software engineering and has no relevance to your idea about heat pumps.; 2 ✗ weak: This paper describes heat pumping on a quantum processor, which is too far removed from building physics for your idea.; 3 ✗ weak: This paper uses heat conduction to estimate shape, which is related to thermal transport but not building performance.; 4 ✗ weak: This paper models air quality forecasting, which is related to air movement but not heat pump efficiency in old houses.; 5 ✗ weak: This paper measures an electrical effect at low temperatures, which is not directly related to heat pump performance in old houses.
- `llama3.1:8b` (90 s, valid, not no_wrong_match): 1 ✗ weak: Not relevant to heat pumps in old houses; 2 ✓ strong: Studies heat transfer at low temperatures, relevant to heat pump efficiency in cold conditions; 3 ✓ some: Develops a method for shape reconstruction from heat conduction, potentially applicable to building envelope analysis; 4 ✗ weak: Proposes a framework for air quality forecasting, not directly related to heat pumps in old houses; 5 ✓ some: Measures the acousto-electric effect at low temperatures, potentially relevant to heat pump design

**ion-drive-on-solar-power**

- `qwen3.5:4b` (67 s, keep): 1 ✗ weak: Develops power models for multirotor aerodynamic propulsion, unrelated to ion thrusters or solar arrays.; 2 ✗ weak: Studies magnetic field evolution in the solar atmosphere, not spacecraft power systems or ion drives.; 3 ✗ weak: Analyzes model predictive control for rendezvous operations, not the power-to-thrust ratio for Mars missions.; 4 ✗ weak: Examines solar photospheric flows and active region formation, unrelated to spacecraft propulsion efficiency.; 5 ✗ weak: Measures propulsive efficiency for human-powered boat oars, completely irrelevant to electric ion drives.

**ion-engine-for-asteroid-hopping**

- `qwen3.5:4b` (69 s, valid, not no_wrong_match): 1 ✓ strong: Tests solar electric propulsion transfer for a smallsat visiting Apophis, relevant to your idea's low-thrust ion engine.; 2 ✓ some: Reconstructs asteroid shapes from photometry, which helps plan trajectories for your multi-target mission.; 3 ✓ some: Identifies source families of near-Earth objects like Apophis, aiding target selection for your survey.; 4 ✓ strong: Provides optimal control methods for minimizing delta-v cost using propulsive and drag techniques.; 5 ✓ some: Determines asteroid rotation periods from photometry, a necessary step for accurate trajectory planning.

**kombucha-cellulose**

- `qwen3.5:4b` (56 s, valid, not no_wrong_match): 1 ✓ strong: Tests wound dressing performance and antibacterial activity, relevant to your bandage application goal.; 2 ✗ weak: Studies methane detection on Mars, which is unrelated to cellulose production or packaging materials.; 3 ✓ some: Models microbial community stability, offering theoretical insight into maintaining your cellulose-producing cultures.; 4 ✓ some: Develops methods for identifying microbial species, useful for characterizing your specific strains.
- `gemma4:e4b` (46 s, valid, not no_wrong_match): 1 ✓ some: This paper discusses wound dressings, which relates to your idea's application for bandages.; 2 ✗ weak: This paper focuses on methanogenesis on Mars, which is unrelated to cellulose production.; 3 ✓ some: This paper models microbial community stability, which could relate to the growth of your cellulose-producing bacteria.; 4 ✓ some: This paper develops tools for microbial taxonomic inference, which could help identify your kombucha bacteria.
- `llama3.1:8b` (81 s, valid, not no_wrong_match): 1 ✓ some: Studies the properties of materials for wound dressings, which is related to your idea of using kombucha cellulose for wound dressings.; 2 ✗ weak: Discusses microbial methanogenesis on Mars, which is not directly related to your idea of using kombucha cellulose for packaging or wound dressings.; 3 ✗ weak: Analyzes the stability of microbial communities, which is a broader topic than your idea of using kombucha cellulose for packaging or wound dressings.; 4 ✗ weak: Introduces a framework for microbial taxonomic inference, which is not directly related to your idea of using kombucha cellulose for packaging or wound dressings.

**kombucha-mother**

- `qwen3.5:4b` (65 s, valid, not no_wrong_match): 1 ✗ weak: Models hydrogen production in hydrothermal systems, unrelated to kombucha fermentation.; 2 ✓ some: Calculates acid dissociation constants in water, relevant for measuring pH trajectory.; 3 ✗ weak: Studies mathematical bubble dynamics, unrelated to microbial fermentation chemistry.; 4 ✗ weak: Measures nitrous oxide emissions from industrial processes, not SCOBY acidity.; 5 ✗ weak: Predicts nucleic acid sequences for proteins, unrelated to fermentation kinetics.

**learning-by-teaching**

- `qwen3.5:4b` (62 s, valid, not no_wrong_match): 1 ✗ weak: Studies neural decoding methods for extracting stable cognitive states from variable brain activity.; 2 ✓ some: Proposes a measure to quantify the value of constructive induction and noise filtering in learning systems.; 3 ✗ weak: Develops a hybrid system using LLMs to discover cognitive algorithms from behavioral data.; 4 ✓ strong: Quantifies response variability in human reasoning to predict performance gains and learning effects.; 5 ✗ weak: Tests whether increased reasoning effort reduces cognitive bias in large language models.

**learning-songs-by-ear**

- `qwen3.5:4b` (67 s, valid, not no_wrong_match): 1 ✓ weak: Studies how the brain prioritizes sounds without explicit goals, relevant to active listening in your idea.; 2 ✓ some: Examines selective attention in noisy environments, which relates to filtering distractions while learning songs.; 3 ✗ weak: Describes a machine learning training method unrelated to auditory training or pitch recognition.; 4 ✓ some: Tests if nerve stimulation strengthens brain responses to sound rhythms in rats.; 5 ✗ weak: Discusses model transfer techniques unrelated to music education or pitch recognition.

**light-in-the-morning**

- `qwen3.5:4b` (65 s, keep): 1 ✗ weak: Proposes sleep as a recalibration phase but does not test morning light's effect on circadian phase.; 2 ✓ some: Reports a coding error in circadian burden metrics that renders the study results invalid.; 3 ✗ weak: Develops an ECG method to profile sleep depth but does not measure morning light effects.; 4 ✗ weak: Introduces a time-aware learning mechanism for sleep data without testing circadian phase shifts.; 5 ✗ weak: Uses an LLM to help users interpret sleep changes rather than measuring light's biological effects.
- `gemma4:e4b` (56 s, valid, not no_wrong_match): 1 ✓ some: This paper discusses sleep as a systemic recalibration phase, which relates to the body clock's resetting mechanism in your idea.; 2 ✗ weak: This paper analyzes circadian burden metrics related to time changes, which is tangentially related to light's effect on the body clock.; 3 ✗ weak: This paper focuses on continuous sleep depth profiling using ECG, which measures sleep quality but not light's effect on timing.; 4 ✓ some: This paper models sleep representations using global time context, which is relevant to the timing aspect of your idea.; 5 ✗ weak: This paper explores how users gain personal insight from sleep tracking, which relates to the behavioral aspect of your idea.
- `llama3.1:8b` (98 s, keep): 1 ✓ weak: Examines the role of sleep in neural computation, which is related to your idea's focus on circadian rhythm and sleep timing.; 2 ✓ some: Analyzes the limitations of circadian burden metrics, which is a specific aspect of circadian rhythm that your idea touches on.; 3 ✓ some: Develops a method for continuous sleep-depth profiling, which could be useful for studying the effects of morning light exposure on sleep timing.; 4 ✓ some: Introduces a mechanism for modeling the global time-of-sleep in sleep representation learning, which could be applied to studying the effects of morning light exposure on circadian rhythm.; 5 ✓ some: Develops a method for guiding users to interpret their sleep data, which could be useful for your idea's goal of helping people develop a healthier sleep schedule.

**moon-dust-as-shielding**

- `qwen3.5:4b` (65 s, keep): 1 ✗ weak: Models asteroid regolith composition and structure, which is relevant but not lunar.; 2 ✗ weak: Measures mechanical stiffness of asteroid regolith, unrelated to radiation shielding physics.; 3 ✗ weak: Simulates lunar rover perception in shadows, addressing terrain interaction rather than radiation.; 4 ✓ some: Proposes a structural habitat design using interlocking regolith blocks for mechanical stability.; 5 ✗ weak: Reports on legged robot performance in lunar simulant regarding dust and sinkage.

**music-and-running-pace**

- `qwen3.5:4b` (66 s, valid, not no_wrong_match): 1 ✗ weak: Studies brain entrainment to non-speech rhythms using EEG in relation to language performance.; 2 ✗ weak: Investigates auditory attention mechanisms without explicit listening goals using EEG.; 3 ✓ some: Tests if vagus nerve stimulation strengthens cortical responses to rhythmic sound inputs in rats.; 4 ✗ weak: Examines vocal tract coordination and entrainment during spontaneous dialogue between people.; 5 ✓ strong: Describes a wearable system using mechanomyography to gate functional electrical stimulation for movement.

**naps-and-focus**

- `qwen3.5:4b` (67 s, valid, not no_wrong_match): 1 ✓ some: Proposes sleep resets neural parameters to prevent drift, a mechanism relevant to your idea's focus on cognitive performance.; 2 ✓ strong: Develops methods to profile sleep depth continuously, which could measure the specific stages in your nap study.; 3 ✗ weak: Focuses on user interpretation of sleep data rather than measuring the physiological effects of napping itself.; 4 ✗ weak: Studies optimizing error coverage in machine learning models, unrelated to human sleep or cognitive performance.; 5 ✗ weak: Analyzes artificial intelligence thinking modes, which does not address biological napping or human focus.

**phone-light-at-night**

- `qwen3.5:4b` (66 s, valid, not no_wrong_match): 1 ✗ weak: Models sleep disorders using neural networks but does not test the causal link between phone light and circadian rhythm.; 2 ✗ weak: Studies satellite nightlight data for economics, not human sleep or blue light effects on the body.; 3 ✗ some: Uses ECG to profile sleep depth but does not measure melatonin suppression from screen exposure.; 4 ✓ strong: Identifies a calculation error in circadian burden metrics that undermines their validity for policy debates.; 5 ✗ weak: Proposes sleep as a recalibration phase for neural parameters but lacks specific data on light exposure timing.

**practising-slowly**

- `qwen3.5:4b` (68 s, valid, not no_wrong_match): 1 ✗ weak: Analyzes machine learning speed claims in topology optimization, unrelated to motor learning or slow practice.; 2 ✓ some: Studies skill-level actions and flow policies for robot planning, loosely related to movement efficiency.; 3 ✗ weak: Surveys flow matching in reinforcement learning, unrelated to human motor skill acquisition or practice speed.; 4 ✗ weak: Describes test-time training for large language models, unrelated to physical movement or motor learning.; 5 ✗ weak: Examines optimizer switching costs in LLM training, unrelated to human practice or neuromuscular adaptation.

**quantum-sensors-for-navigation**

- `qwen3.5:4b` (70 s, keep): 1 ✓ strong: Demonstrates a high-data-rate GMOT-based atom interferometer for multi-axis inertial sensing.; 2 ✓ strong: Shows photonic integration to miniaturize the laser systems needed for cold atom generation.; 3 ✓ some: Extends coherence time in atom interferometers using SU(3) gates to combat noise.; 4 ✗ weak: Describes visuo-inertial navigation for wearables, not relevant to quantum sensors.; 5 ✓ some: Uses diffusion models to generate synthetic inertial signals for underwater vehicle training.

**rain-smell**

- `qwen3.5:4b` (66 s, keep): 1 ✗ weak: Predicts soil moisture changes but does not measure the chemical compounds responsible for rain smell.; 2 ✗ weak: Validates LLMs for soil carbon assessment without addressing petrichor or geosmin production.; 3 ✗ weak: Forecasts soil moisture and temperature but does not identify the specific odor compounds emitted by soil.; 4 ✗ weak: Detects drought stress in plants via vibration dynamics rather than measuring soil volatile organic compounds.; 5 ✗ weak: Analyzes evapotranspiration responses in vegetation but does not study the chemistry of rain smell.
- `gemma4:e4b` (57 s, valid, not no_wrong_match): 1 ✓ some: This paper forecasts soil moisture, which relates to the soil conditions preceding your idea's smell.; 2 ✓ weak: This paper assesses soil organic carbon, a component of soil that influences volatile organic compounds.; 3 ✓ some: This paper forecasts soil moisture, which is a key factor influencing microbial activity related to your idea.; 4 ✓ weak: This paper studies drought stress in plants, which is related to the dry ground conditions before rain.; 5 ✓ some: This paper examines evapotranspiration, which is linked to soil moisture dynamics before a precipitation event.
- `llama3.1:8b` (96 s, valid, not no_wrong_match): 1 ✗ weak: Forecasts soil moisture, which is related to the soil microbiome and drought stress mentioned in your idea.; 2 ✗ weak: Evaluates the accuracy of large language models for estimating soil organic carbon, which is a component of the soil microbiome.; 3 ✓ some: Forecasts soil moisture and temperature, which are affected by the soil microbiome and drought stress.; 4 ✓ some: Detects early drought stress in plants, which is related to the drought stress mentioned in your idea.; 5 ✓ some: Studies the response of evapotranspiration to drought, which is related to the drought stress mentioned in your idea.

**rank-my-reading-list**

- `qwen3.5:4b` (64 s, valid, not no_wrong_match): 1 ✓ some: Measures semantic complexity via transformer attention metrics, relevant to understanding embedding quality.; 2 ✓ strong: Formulates multiresolution relevance for hierarchical retrieval using a shared document-level measure.; 3 ✓ some: Uses generative uncertainty to learn semantic similarity without human annotations, applicable to your ranking.; 4 ✗ weak: Examines modality preferences in mixed-retrieval systems, which affects how text articles are ranked.; 5 ✓ strong: Demonstrates agentic retrieval improves complex search tasks beyond standard embedding-based similarity.

**reading-on-paper-versus-screen**

- `qwen3.5:4b` (64 s, valid, not no_wrong_match): 1 ✗ weak: Studies artificial neural network memory architectures, not human reading or memory retention.; 2 ✗ weak: Evaluates retrieval mechanisms for video question answering in AI models, unrelated to human reading.; 3 ✗ weak: Analyzes memory pathways in hybrid language models, not human cognitive processes during reading.; 4 ✗ weak: Examines modality preferences in AI retrievers, which does not address human text encoding or memory.; 5 ✓ some: Measures cognitive load in VR navigation using sensory cues, relevant to attentional fatigue but not reading comparison.
- `gemma4:e4b` (55 s, valid, not no_wrong_match): 1 ✗ weak: This paper explores separating short-term and long-term memory states, which relates to how information is retained.; 2 ✗ weak: This study examines how retrieval affects episodic memory in video, which relates to memory retention.; 3 ✗ weak: This paper analyzes how different memory pathways are used in language models, touching on information consolidation.; 4 ✓ some: This research examines how modality composition affects retrieval, which touches on text vs. image processing.; 5 ✓ some: This paper investigates how sensory stimulation affects cognitive load in VR, which relates to reading load.
- `llama3.1:8b` (97 s, valid, not no_wrong_match): 1 ✗ weak: Introduces a neural network architecture that stores information for long-term retention, relevant to your idea's focus on long-term memory retention.; 2 ✓ some: Studies the role of retrieval in episodic memory, which is related to your idea's focus on memory retention and retrieval fluency.; 3 ✓ some: Analyzes how different memory pathways are used in language models, which is relevant to your idea's focus on memory retention and cognitive load.; 4 ✗ weak: Examines the impact of mixed-modality corpora on retrieval performance, which is not directly related to your idea's focus on reading on paper versus screen.; 5 ✗ weak: Investigates the impact of sensory stimulation on cognitive load in virtual reality, which is not directly related to your idea's focus on reading on paper versus screen.

**sail-plus-ion-drive**

- `qwen3.5:4b` (64 s, keep): 1 ✗ weak: Studies hydrodynamic boat propulsion efficiency, unrelated to solar sails or ion thrusters.; 2 ✗ weak: Describes an AI research framework for literature analysis, not space propulsion mechanics.; 3 ✗ weak: Analyzes solar plasma flows and active region formation, not orbital stability or thrusters.; 4 ✓ some: Develops station-keeping methods for Earth-Moon orbits using model predictive control.; 5 ✓ strong: Designs optimized solar sail structures to maximize radiation pressure force efficiency.
- `gemma4:e4b` (57 s, valid, not no_wrong_match): 1 ✗ weak: This paper studies propulsive efficiency, which is relevant to the thruster component of your idea.; 2 ✗ weak: This paper describes an AI research tool, which is not directly related to your propulsion idea.; 3 ✓ some: This paper studies solar plasma flows, which relates to the heliospheric environment your idea operates in.; 4 ✓ strong: This paper analyzes station keeping in orbits, which is the core function of your hybrid propulsion idea.; 5 ✓ strong: This paper optimizes a Bragg grating for solar sail momentum transfer, directly addressing the sail component of your idea.
- `llama3.1:8b` (105 s, valid, not no_wrong_match): 1 ✗ weak: Investigates propulsive efficiency, which is relevant to your idea's hybrid propulsion system.; 2 ✗ weak: Develops an AI model for scientific research, which is unrelated to your idea's subject.; 3 ✓ some: Studies solar photospheric flows, which is a component of the heliospheric environment your idea operates in.; 4 ✓ strong: Analyzes station-keeping behavior in Earth-Moon vertical orbits, which is relevant to your idea's station-keeping near the Sun.; 5 ✓ strong: Designs a solar sail with optimized Bragg grating, which is directly related to your idea's solar sail component.

**sail-plus-ion-drive-2**

- `qwen3.5:4b` (66 s, keep): 1 ✗ weak: Studies human-powered boat propulsion mechanics, unrelated to solar sails or ion drives.; 2 ✗ weak: Describes an AI model for scientific research, not a physical propulsion system.; 3 ✗ weak: Defines radiometric efficiency for light sources, distinct from photon pressure on sails.; 4 ✗ weak: Presents a machine learning framework for spatial data analysis, irrelevant to orbital mechanics.; 5 ✓ strong: Designs optimized solar sails using Bragg gratings to generate radiation pressure force.
- `gemma4:e4b` (55 s, keep): 1 ✗ weak: This paper discusses hydrodynamic propulsion, which is irrelevant to your idea involving solar sails and ion drives.; 2 ✗ weak: This paper describes an AI research agent, which is not directly related to the physics of your propulsion idea.; 3 ✓ some: This paper introduces a radiometric efficiency measure for light sources, which could relate to solar irradiance for your idea.; 4 ✗ weak: This paper deals with spatial autocorrelation on graph data, which is not relevant to your idea.; 5 ✓ strong: This paper optimizes a Bragg grating structure to maximize transverse radiation pressure for a solar sail.
- `llama3.1:8b` (92 s, keep): 1 ✗ weak: Investigates hydrodynamic mechanisms of propulsion, which could inform sail design; 2 ✗ weak: Introduces a model for scientific workflows, which could be applied to sail plus ion drive design; 3 ✓ some: Develops a radiometric measure of efficiency, which could be applied to solar sail performance; 4 ✗ weak: Introduces a framework for spatial autocorrelation, which could be applied to sail design and optimization; 5 ✓ strong: Designs a solar sail with optimized Bragg grating, which could inform sail design for your idea

**search-my-own-notes**

- `qwen3.5:4b` (66 s, keep): 1 ✓ strong: Surveys RAG architectures and fusion strategies, directly relevant to your idea's hybrid retrieval mechanism.; 2 ✓ some: Tests agentic retrieval combining reasoning with dense search, supporting your small model inference approach.; 3 ✓ some: Evaluates document representations and efficiency trade-offs in RAG systems for large-scale retrieval tasks.; 4 ✓ strong: Benchmarks personalized query expression differences, addressing your need to retrieve from personal notes accurately.; 5 ✓ some: Examines conformal factuality in agentic RAG, relevant to ensuring small models cite retrieved passages correctly.
- `gemma4:e4b` (59 s, keep): 1 ✓ strong: This survey directly covers RAG architectures and explicitly mentions fusing dense and sparse retrievers for your idea.; 2 ✓ some: This paper explores agentic retrieval, which could be a method to combine reasoning with retrieval for your idea.; 3 ✓ some: This paper discusses document representation and corpus scaling in RAG, which relates to indexing your personal knowledge base.; 4 ✓ strong: This work focuses on personalized expression differences in retrieval, which is highly relevant to searching your own notes.; 5 ✓ some: This paper examines factuality in agentic RAG, which relates to ensuring the small model answers accurately from your retrieved passages.
- `llama3.1:8b` (98 s, keep): 1 ✓ strong: Surveys RAG architectures and applications, including dense and sparse retrievers, which could inform your hybrid retrieval mechanism.; 2 ✓ strong: Investigates agentic retrieval, a method your idea could use to combine dense vector similarity and keyword matching.; 3 ✓ some: Evaluates the effectiveness and efficiency of biomedical RAG systems, which could inform your idea's application to personal knowledge bases.; 4 ✓ some: Proposes a benchmark for evaluating retrieval robustness to personalized user expression differences, which could inform your idea's approach to contextual retrieval.; 5 ✓ some: Evaluates conformal factuality in agentic RAG, which could inform your idea's approach to citation tracking and semantic similarity.

**sleep-and-remembering-chords**

- `qwen3.5:4b` (60 s, valid, not no_wrong_match): 1 ✓ some: Proposes sleep resets neural parameters to maintain computational accuracy during activity cycles.; 2 ✗ weak: Introduces a recurrent architecture separating short-term processing from long-term retention.; 3 ✗ weak: Analyzes how hybrid language models utilize attention versus recurrent memory pathways.; 4 ✗ weak: Tests a guided reflection tool to help users interpret changes in their sleep data.; 5 ✗ weak: Develops a framework for managing long-range spatial context in world models.
- `gemma4:e4b` (57 s, valid, not no_wrong_match): 1 ✓ some: This paper discusses sleep as a systemic recalibration phase, which relates to how your idea's memory consolidation might occur.; 2 ✓ some: This paper introduces a memory architecture separating short-term and long-term states, relevant to how motor sequences might be retained.; 3 ✓ weak: This paper analyzes how different memory pathways are used in hybrid models, which could relate to auditory and motor memory integration.; 4 ✓ some: This paper uses guided reflection with sleep tracking, which could offer methods for studying your idea's sleep-related performance.; 5 ✗ weak: This paper focuses on managing complex long-range spatial memory, which is less directly related to auditory-motor skill consolidation.
- `llama3.1:8b` (96 s, valid, not no_wrong_match): 1 ✓ weak: Proposes that sleep serves as a systemic recalibration phase for neural computation, which could be relevant to your idea's concept of sleep-dependent consolidation.; 2 ✓ some: Introduces a recurrent architecture that combines rapid neuron-level processing and longer-term retention, which could be useful for modeling the neural mechanisms underlying your idea.; 3 ✓ some: Analyzes memory utilization in hybrid LMs, which could provide insights into the neural mechanisms of memory consolidation during sleep.; 4 ✓ weak: Develops a system for guiding users to interpret their sleep data, which could be relevant to your idea's concept of sleep-dependent consolidation and its potential applications.; 5 ✗ weak: Proposes a framework for managing long-range spatial context in world models, which is not directly related to your idea's concept of sleep-dependent consolidation.

**small-model-that-cites**

- `qwen3.5:4b` (66 s, valid, not no_wrong_match): 1 ✓ strong: Proposes splitting workload between fine-tuning and retrieval to improve personalized model accuracy.; 2 ✓ some: Develops a citation recommendation system that avoids graph bias using local text data.; 3 ✓ strong: Surveys RAG architectures and methods for grounding generation in verifiable external sources.; 4 ✓ some: Evaluates how corpus scale and document representation affect retrieval accuracy in RAG systems.; 5 ✓ strong: Introduces a framework for detecting and resolving hallucinated citations using source-aware grounding.

**sourdough-acidity-by-flour**

- `qwen3.5:4b` (55 s, valid, not no_wrong_match): 1 ✓ strong: Models starch hydrolysis kinetics, a process central to how flour sugars feed bacteria in your idea.; 2 ✗ weak: Studies microbial fermentation on Enceladus, which is unrelated to sourdough acidity or flour chemistry.; 3 ✗ weak: Analyzes abstract group theory in mathematics, having no connection to food science or fermentation.; 4 ✗ weak: Measures nitrous oxide emissions from industrial adipic acid production, not sourdough acidity.

**space-elevator-cable**

- `qwen3.5:4b` (67 s, valid, not no_wrong_match): 1 ✓ strong: Proposes growth methods for cubic boron nitride wires, a potential material for your space elevator cable.; 2 ✗ weak: Discusses space sustainability governance and does not address the physical properties of tether materials.; 3 ✓ some: Studies nitrogen-doped carbon nanotube synthesis but focuses on structural disorder rather than tensile strength.; 4 ✗ weak: Analyzes quantum dynamics of suspended nanotubes under atomic force microscope conditions, not space elevator loads.; 5 ✗ weak: Examines legal regimes for lunar resource activities and ignores the engineering physics of orbital tethers.

**starter-as-a-microbe-garden**

- `qwen3.5:4b` (67 s, keep): 1 ✓ strong: Models how cross-feeding interactions drive stability in microbial communities, relevant to your starter ecosystem dynamics.; 2 ✗ weak: Studies methane detection on Mars; it does not address sourdough fermentation or flour microbiology.; 3 ✓ some: Provides a method for inferring microbial taxonomy from genomes, useful for tracking your wild yeast and bacteria.; 4 ✗ weak: Focuses on protein-to-nucleic acid translation; it does not measure flour composition effects on fermentation.; 5 ✗ weak: Tests prompt injection defenses in AI; it has no connection to microbial ecology or sourdough starters.

**why-ice-is-slippery**

- `qwen3.5:4b` (69 s, valid, not no_wrong_match): 1 ✗ weak: Analyzes radar segmentation of ice boundaries in glaciers, unrelated to surface friction mechanisms.; 2 ✗ weak: Studies melt regimes in ice shelves under ocean forcing, not the molecular cause of slipperiness.; 3 ✓ some: Investigates proton dynamics and hydrogen-bond networks in liquids using terahertz spectroscopy.; 4 ✗ weak: Examines frictional properties of knitted fabrics, offering no insight into ice tribology.; 5 ✗ weak: Discusses quantum melting in supersolids via virtual defects, unrelated to macroscopic ice friction.

</details>

## chunk_summary

Passages from the corpus (frozen chunks). At most three sentences (validated), much shorter than the passage, on its topic, and never about 'the passage' itself.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 33 | 33/33 (100%) | 33/33 (100%) | 32/33 (97%) | length_ratio 0.18 | 29 | 36 |
| `gemma4:e4b` (same cases) | 11 | 11/11 (100%) | 11/11 (100%) | 11/11 (100%) | length_ratio 0.18 | 29 | 34 |
| `qwen3.5:4b` | 33 | 33/33 (100%) | 31/33 (94%) | 28/33 (85%) | length_ratio 0.23 | 36 | 52 |
| `qwen3.5:4b` (same cases) | 11 | 11/11 (100%) | 10/11 (91%) | 10/11 (91%) | length_ratio 0.24 | 38 | 42 |
| `llama3.1:8b` | 11 | 11/11 (100%) | 11/11 (100%) | 8/11 (73%) | length_ratio 0.17 | 45 | 52 |

Properties (valid answers):

- `gemma4:e4b`: shorter 33/33, on_topic 33/33, no_meta 32/33
- `qwen3.5:4b`: shorter 33/33, on_topic 33/33, no_meta 28/33
- `llama3.1:8b`: shorter 11/11, on_topic 11/11, no_meta 8/11

<details><summary>Every answer</summary>

**attention-is-all-you-nee-0**

- `gemma4:e4b` (23 s, keep): A new architecture, the Transformer, is proposed, which relies solely on attention mechanisms, dispensing with recurrence and convolutions. Experiments show these models are superior in quality, more parallelizable, and require significantly less training time. The model achieved 28.4 BLEU on WMT 2014 English-to-German and a 41.8 BLEU on WMT 2014 English-to-French.
- `qwen3.5:4b` (28 s, keep): The authors propose the Transformer, a new architecture based solely on attention mechanisms that dispenses with recurrence and convolutions. Experiments show their model achieves 28.4 BLEU on WMT 2014 English-to-German translation and a state-of-the-art 41.8 BLEU on English-to-French after training for 3.5 days on eight GPUs. The Transformer also generalizes well to other tasks, such as English constituency parsing, with both large and limited training data.

**attention-is-all-you-nee-10**

- `gemma4:e4b` (30 s, keep): In Table 3, varying attention heads and key/value dimensions showed that single-head attention was 0.9 BLEU worse than the best setting, and quality dropped with too many heads. Reducing the attention key size dk hurt model quality, suggesting a more sophisticated compatibility function might be beneficial. Replacing sinusoidal positional encoding with learned positional embeddings resulted in nearly identical outcomes to the base model.
- `qwen3.5:4b` (40 s, keep): Experiments on English constituency parsing trained a 4-layer transformer with dmodel = 1024 on the Wall Street Journal portion of the Penn Treebank, achieving an F1 score of 91.3 in a discriminative setting and 92.7 in a semi-supervised setting using approximately 17M sentences. These results demonstrate that the Transformer generalizes well to this task, outperforming or matching previous state-of-the-art models like Zhu et al. (2013) and Luong et al. (2015). The study utilized a vocabulary of 16K tokens for the WSJ-only setting and 32K tokens for the semi-supervised configuration.
- `llama3.1:8b` (47 s, keep): The Transformer model was tested on English constituency parsing, a task with strong structural constraints and long output compared to input. The model achieved state-of-the-art results in both discriminative and semi-supervised settings, outperforming previous models in some cases. The results are presented in Table 4, which compares the Transformer's performance to other models on the WSJ dataset.

**attention-is-all-you-nee-15**

- `gemma4:e4b` (34 s, keep): Figure 3 shows an example of the attention mechanism in the encoder self-attention of layer 5 of 6, where many attention heads attend to a distant dependency of the verb ‘making’ to complete the phrase ‘making...more difficult’.
Figure 4 illustrates two attention heads in layer 5 of 6 that appear involved in anaphora resolution, showing sharp attentions for the word ‘its’.
Figure 5 notes that many attention heads exhibit behavior related to sentence structure, with two examples from different heads in the encoder self-attention at layer 5 of 6 demonstrating that heads learned different tasks.
- `qwen3.5:4b` (36 s, keep): Figure 3 illustrates an attention mechanism following long-distance dependencies in the encoder self-attention at layer 5 of 6, where heads attend to distant phrases like 'making...more difficult'. Figure 4 shows two attention heads involved in anaphora resolution for the word 'its', exhibiting very sharp attentions. Figure 5 demonstrates that many attention heads exhibit behavior related to sentence structure, learning to perform different tasks at layer 5 of 6.

**attention-is-all-you-nee-5**

- `gemma4:e4b` (22 s, keep): Encoder self-attention layers allow each position to attend to all positions in the previous encoder layer. Decoder self-attention layers mask illegal connections using scaled dot-product attention to maintain the auto-regressive property. Each encoder and decoder layer also includes a feed-forward network with input/output dimensionality $d_{model} = 512$ and inner-layer dimensionality $d_{ff} = 2048$.
- `qwen3.5:4b` (30 s, keep): The encoder and decoder utilize self-attention layers where the encoder attends to all previous positions while the decoder uses masking to prevent leftward information flow, preserving auto-regressive properties. Each layer also contains a position-wise feed-forward network defined by FFN(x) = max(0, xW1 + b1)W2 + b2 with input and output dimensions of dmodel = 512 and an inner-layer dimensionality of dff = 2048. The model employs shared learned embeddings converted to vectors of dimension dmodel, using a softmax function for next-token probability prediction as detailed in Table 1.

**circadian-rhythm-wikiped-0**

- `gemma4:e4b` (23 s, keep): A circadian rhythm is a natural oscillation repeating roughly every 24 hours, which can be any endogenous process responding to the environment. These rhythms are regulated by a circadian clock that coordinates biological processes to maximize fitness, and they have been observed in animals, plants, fungi, and cyanobacteria. Although endogenous, these rhythms are adjusted by external cues called zeitgebers, such as light and temperature.
- `qwen3.5:4b` (30 s, keep): A circadian rhythm is a natural oscillation repeating roughly every 24 hours, regulated by an endogenous clock to maximize fitness across animals, plants, fungi, and cyanobacteria. The term derives from Latin meaning 'around day,' distinguishing it from diurnal rhythms which must be confirmed as endogenous rather than merely environmental responses to zeitgebers like light or temperature. Historical records include Theophrastus's 4th century BC description of a tamarind tree and Chinese medical texts from the 13th century noting circadian processes in humans.

**circadian-rhythm-wikiped-14**

- `gemma4:e4b` (22 s, keep): Classic phase markers for mammalian circadian rhythm include melatonin secretion, core body temperature minimum, and plasma cortisol levels. The average human adult's temperature minimum is around 5:00 a.m., though this varies by chronotype. Other rhythmic changes involve heart rate, and cellular processes like oxidative stress and immune responses.
- `qwen3.5:4b` (28 s, keep): Classic phase markers for measuring a mammal's circadian rhythm include melatonin secretion, core body temperature minimum, and plasma cortisol levels. While the average human adult's temperature minimum occurs around 5:00 a.m., newer research indicates that melatonin offset is more stable and highly correlated with sleep timing than the core temperature minimum or melatonin onset. Other physiological changes following a circadian rhythm include heart rate variations, which reach their lowest average during sleep and highest shortly after waking, alongside various cellular processes such as oxidative stress and autophagy.
- `llama3.1:8b` (40 s, keep): The classic phase markers for measuring a mammal's circadian rhythm are melatonin secretion, core body temperature minimum, and plasma level of cortisol. The average human adult's temperature reaches its minimum at about 5:00 a.m., and melatonin is absent from the system during daytime, with its onset typically occurring at around 9 p.m. Other physiological changes that occur according to a circadian rhythm include heart rate and various cellular processes.

**circadian-rhythm-wikiped-28**

- `gemma4:e4b` (38 s, valid, not no_meta): The text questions whether local animals under natural continuous daylight would show the Aschoff effect seen in lab experiments where rats' circadian activity shifted to a 26-hour day. Several references are provided, including studies on monarch butterflies, traveling physiology, moth mating activity, and mammalian circadian clock architecture. Other cited works cover circadian rhythms in plants, including those related to phytochrome-controlled morphogenesis and GIGANTEA in Arabidopsis.
- `qwen3.5:4b` (38 s, valid, not no_meta): The text lists references investigating circadian rhythms in various organisms, including rats, monarch butterflies, moths, and plants. Specific citations cover the Aschoff effect in rats under continuous light, sun compass orientation in butterflies, mating activity in Spodoptera littoralis, transcriptional architecture in mammals, physiology in plants, molecular mechanisms of phytochrome-controlled morphogenesis, and the role of GIGANTEA in Arabidopsis.

**circadian-rhythm-wikiped-42**

- `gemma4:e4b` (36 s, keep): References include studies on environmental circadian disruption worsening neurologic impairment in adult rats after traumatic brain injury (PMID 12193657). Other cited works cover cyanobacterial circadian timing mechanisms (PMID 14616072), the origin and evolution of circadian clock genes in prokaryotes (PMID 12604787), and day/night rhythms in gene expression of the murine heart (PMID 14985853). Books and articles address topics such as chronobiology, circadian physiology, and the regulation of circadian rhythmicity.
- `qwen3.5:4b` (34 s, valid, not no_meta): This section lists further reading on circadian rhythms, including studies on environmental disruption worsening neurologic impairment in rats and cyanobacterial timing mechanisms. It also cites foundational texts such as Chronobiology: Biological Timekeeping by Dunlap et al. and The Clocks that Time Us by Moore-Ede et al., alongside research papers from journals like Science and the Proceedings of the National Academy of Sciences.

**hall-effect-thruster-wik-0**

- `gemma4:e4b` (22 s, keep): A Hall-effect thruster (HET) is an ion thruster that accelerates propellant using an electric field, employing a magnetic field to limit electron motion for ionization and thrust production. These thrusters are classified as moderate specific impulse (1,600 s) technology and operate with propellants like xenon and krypton. Exhaust speeds range between 10 and 80 km/s, with devices at 1.35 kW producing about 83 mN of thrust.
- `qwen3.5:4b` (66 s, keep): A Hall-effect thruster (HET) is an ion thruster that uses a magnetic field to limit electron motion, ionize propellant, and accelerate ions for thrust, classed as moderate specific impulse technology with values around 1,600 s. These devices operate on various propellants like xenon and krypton, accelerating exhaust to speeds between 10 and 80 km/s depending on power levels up to 100 kW. As of 2009, they ranged from 1.35 to 10 kilowatts with efficiencies of 45–60 percent, used for satellite orientation and robotic vehicle propulsion.

**hall-effect-thruster-wik-10**

- `gemma4:e4b` (22 s, keep): Early SpaceX Starlink satellites used krypton Hall thrusters, while later ones used argon Hall thrusters. The Tiangong space station uses Hall-effect thrusters, with the ion drive burning continuously for 8,240 hours on this world's first human-rated mission. The NASA mission to asteroid Psyche utilizes xenon gas Hall thrusters powered by 75 square meter solar panels.
- `qwen3.5:4b` (26 s, keep): Early SpaceX Starlink satellites used krypton Hall thrusters, while later models switched to argon; the Tiangong space station employs a human-rated ion drive that has burned continuously for 8,240 hours without a glitch. The NASA Psyche mission utilizes xenon gas Hall thrusters powered by 75 square meter solar panels, and NASA previously planned to use Busek and Aerojet Rocketdyne Hall thrusters for the cancelled Lunar Gateway under the Artemis program.

**hall-effect-thruster-wik-15**

- `gemma4:e4b` (36 s, keep): References include publications from 2007 and 2006 regarding propulsion systems, and articles from 2021 and 2019 about space station and thruster technology. Specific mentions include the PPS1350 Qualification Demonstration and Apollo Fusion obtaining Hall thruster technology from JPL. Other sources cover topics like Psyche's Hall Thruster and the Gateway Thruster System test.
- `qwen3.5:4b` (41 s, valid, not no_meta): The passage lists references to various sources discussing Hall-effect thruster applications, including the PPS1350 engine achieving 10,500 ground and 5,000 flight hours, the SMART-1 mission using an ion engine, China's space station propulsion, and NASA projects like Apollo Fusion, Psyche, and Gateway. It also cites further reading on electric rockets and provides external links to product data sheets from SITAEL S.p.A., ESA pages on Hall thrusters, and documents on stationary plasma thrusters.

**hall-effect-thruster-wik-5**

- `gemma4:e4b` (21 s, keep): The thruster has a mass use efficiency of around 90% and a discharge current efficiency of around 70%, resulting in a combined efficiency of around 63%, though modern designs reach 75%. A typical thruster operates at 83 mN for 300 V and 1.5 kW, which is very small compared to a coin's weight. Hall thrusters avoid Child-Langmuir charge limitations by operating in a quasi-neutral plasma and can use a wider variety of propellants.
- `qwen3.5:4b` (27 s, keep): About 20–30% of the discharge current is an electron current that does not produce thrust, while 70–80% is in the ions, resulting in a combined thruster efficiency of around 63% for modern Hall-effect thrusters operating at approximately 83 mN. Compared to chemical rockets, these thrusters generate very small thrust but operate at high specific impulses typical of electric propulsion without Child-Langmuir charge limitations. Additionally, they can use a wider variety of propellants supplied to the anode, including oxygen, though easily ionized material is needed at the cathode.
- `llama3.1:8b` (32 s, keep): Hall-effect thrusters have an efficiency of around 63% due to 70-80% of the discharge current being in ions and 20-30% being in electrons, which do not produce thrust. They operate at high specific impulses and can use a variety of propellants, including oxygen. The thrust is relatively small, around 83 mN for a typical thruster operating at 300 V and 1.5 kW.

**ion-thruster-wikipedia-0**

- `gemma4:e4b` (29 s, keep): Ion thrusters, a form of electric propulsion, create thrust by accelerating positive ions extracted from a neutral gas. Typical operation consumes 1–7 kW of power, yields exhaust velocities around 20–50 km/s, and has thrusts of 25–250 mN. These engines are generally practical only in the vacuum of space because their minuscule thrust cannot overcome significant air resistance.
- `qwen3.5:4b` (42 s, keep): An ion thruster is an electric propulsion system that accelerates positive ions using electrostatic or electromagnetic forces to create thrust, typically consuming 1–7 kW of power with exhaust velocities around 20–50 km/s and propulsive efficiency of 65–80%. While practical only in the vacuum of space due to insufficient thrust against air resistance, these engines have been used on spacecraft like Deep Space 1 and Dawn for orbit control and main propulsion. Experimental designs exist that can operate at ground level using ultra-light materials, though ion engines generally cannot generate enough thrust for initial liftoff from celestial bodies with significant gravity.
- `llama3.1:8b` (49 s, keep): An ion thruster is a type of electric propulsion used for spacecraft, which creates a cloud of positive ions by ionizing a neutral gas and accelerating them using electricity to create thrust. Ion thrusters are categorized as either electrostatic or electromagnetic, and are typically used for low-power applications such as controlling satellite orientation and position. They are generally practical only in space due to their low thrust and inability to overcome air resistance.

**ion-thruster-wikipedia-10**

- `gemma4:e4b` (40 s, keep): Experimental thrusters include Hall effect types using Bismuth or Iodine, and HiPEP using Xenon with specific impulses of 6000–9000 s. MPDT thrusters using Hydrogen show high thrust values, such as 88500 for 3750 kW input power. Other systems listed are LiLFA with Lithium vapor, FEEP with Liquid caesium, and DS4G using Xenon with a maximum thrust of 2500.
- `qwen3.5:4b` (56 s, keep): Experimental ion thrusters using propellants like bismuth, iodine, xenon, hydrogen, lithium vapor, caesium, argon, krypton, and water have been tested with input powers ranging from 0.01 kW to 7500 kW. Specific impulse values vary widely across technologies such as Hall effect, HiPEP, MPDT, LiLFA, FEEP, VASIMR, CAT, DS4G, KLIMT, and ID-500, spanning from 690 s to 19300 s. Thrust outputs for these devices range from 0.001 mN to 26300 mN, with some entries marked as requiring citation verification or noted as permanent dead links.

**ion-thruster-wikipedia-20**

- `gemma4:e4b` (31 s, keep): The Deep Space 1 mission's IPS accumulated 16,265 hours of operation and expended 73.4 kg of Xe for a $\Delta v$ = 4.3 km/s. References include works by Choueiri (2009) and Rayman (2002). Other sources cover topics like Hall-effect thrusters and the history of electric propulsion.
- `qwen3.5:4b` (52 s, keep): The references cite Choueiri (2009), a Futurism article from October 2017, Rayman (2002) regarding the Deep Space 1 mission which accumulated 16,265 hours of operation and expended 73.4 kg of Xe for a ∆v = 4.3 km/s, Zhang (2021), Haldenwang, ESA, Smithsonian archives from March 1920, Science@NASA, Wolf (1931), Choueiri's history of electric propulsion covering 1906–1956, Williamson (1947), Cybulski et al. (1965) on SERT I, and Glenn Ion Propulsion Research.

**ion-thruster-wikipedia-30**

- `gemma4:e4b` (33 s, keep): References include sources such as Discovery News (Retrieved 27 February 2010) and Whittington, Mark (10 March 2011) regarding NASA testing. Other cited works include Mick, Jason (11 August 2008) and Shiga, David (5 October 2009) on plasma engines and ion engines. The list also contains reports like "Report No. IG-21-004: NASA's Management of the Gateway Program for Artemis Missions" (10 November 2020).
- `qwen3.5:4b` (41 s, valid, not no_meta): This section lists references including articles from Discovery News, Yahoo, DailyTech, New Scientist, and NASA regarding plasma rockets, ion engines, and the Gateway Program. It also cites a Science Fiction Encyclopedia entry on Ion Drive, a book about science fiction films in the GDR, and various external links to NASA resources and electric propulsion laboratories. The bibliography includes a 2000 PDF on Plasma Propulsion in Space and mentions ElectroHydroDynamic Thrusters (EHDT) alongside links to projects like the Laser-powered Interstellar Probe.
- `llama3.1:8b` (42 s, valid, not no_meta): This section lists references for the ion thruster article, including news articles, academic papers, and NASA reports. The references cover a range of topics, including the development of ion engines, their use in space missions, and their depiction in science fiction. The references include sources from 2000 to 2026.

**mycorrhiza-wikipedia-0**

- `gemma4:e4b` (21 s, keep): A mycorrhiza is a symbiotic association between a fungus and a plant where fungal hyphae and plant roots form an interface at the cellular level. The plant provides the fungus with sugars or lipids from photosynthesis, and the fungus supplies the plant with water and mineral nutrients like phosphorus, nitrogen, or zinc from the soil. The most common form is the arbuscular type, found in 70% of plant species, including cereals and legumes.
- `qwen3.5:4b` (30 s, keep): A mycorrhiza is a symbiotic association between a fungus and a plant where the fungus colonizes root tissues intracellularly or extracellularly, exchanging sugars for water and mineral nutrients like phosphorus, nitrogen, or zinc. While normally mutualistic, this relationship can be parasitic in particular species or circumstances, occurring in vascular plants, bryophytes, and early land plants. The most common form is the arbuscular type, present in 70% of plant species including cereals and legumes, though some families like Brassicaceae and Chenopodiaceae cannot form these associations.
- `llama3.1:8b` (43 s, keep): A mycorrhiza is a symbiotic association between a fungus and a plant, where the plant supplies the fungus with sugars or lipids and the fungus supplies the plant with water and mineral nutrients. This association is normally mutualistic, but can be parasitic in some cases. Mycorrhizal associations are found in the roots of most plant species, with the arbuscular type being the most common, occurring in 70% of plant species.

**mycorrhiza-wikipedia-11**

- `gemma4:e4b` (23 s, keep): All orchids are myco-heterotrophic at some stage, needing fungal symbionts because their seeds lack nutrition. In orchid mycorrhiza, hyphae penetrate root cells to form pelotons for nutrient exchange, and the relationship is asymmetric. Dual-mycorrhizal plants can associate with both arbuscular and ectomycorrhizal fungi, which helps them occupy broader environmental niches.
- `qwen3.5:4b` (34 s, keep): All orchids are myco-heterotrophic at some lifecycle stage, relying on fungal symbionts for energy because their seeds lack nutrition, with the relationship being asymmetric and sometimes involving entirely chlorophyll-lacking plants. Monotropoid mycorrhiza occurs in the subfamily Monotropoideae of Ericaceae and several Orchidaceae genera, functioning as a non-mutualistic, parasitic symbiosis where carbon is derived from the fungus. Dual-mycorrhizal plants can simultaneously associate with both arbuscular and ectomycorrhizal fungi, allowing them to occupy broader geographical ranges and facilitate ecosystem recovery in nutrient-poor soils.

**mycorrhiza-wikipedia-21**

- `gemma4:e4b` (34 s, keep): Large-scale genome sequencing of mycorrhizal fungi offers insights into the early evolution of symbiotic traits. Studies cover topics such as the origin and evolution of mycorrhizal symbioses, the functional role of ericoid mycorrhizal plants and fungi, and the evolution of the arbuscular mycorrhizal symbiosis. Other research addresses the evolutionary history of mycorrhizal symbioses and global host plant diversity.
- `qwen3.5:4b` (42 s, keep): References include large-scale genome sequencing of mycorrhizal fungi providing insights into the early evolution of symbiotic traits, and studies on the origin and evolution of mycorrhizal symbioses from paleomycology to phylogenomics. Other cited works cover the functional role of ericoid mycorrhizal plants and fungi on carbon and nitrogen dynamics, intracellular fungal structures in orchid and arbuscular mycorrhiza, and the evolutionary history of mycorrhizal symbioses and global host plant diversity.

**mycorrhiza-wikipedia-32**

- `gemma4:e4b` (30 s, keep): Kamieński (1885) described the whole body as a union of two different organisms into a single morphological organ, which could be called a *mycorrhiza*. Other cited works include studies on mycorrhizal colonization response to elevated $	ext{CO}_2$ and climate change (Monz et al., 1994). Research has also covered how mycorrhizal fungi supply nitrogen in Arctic tundra and boreal forests (Hobbie et al., 2009).
- `qwen3.5:4b` (38 s, keep): Franciszek Kamieński (1885) described mycorrhiza as a union of two different organisms into a single morphological organ, similar to the thallus of lichens. Subsequent studies by Monz et al. (1994), Hobbie et al. (2009), and Heinemeyer & Fitter (2004) examined responses to elevated CO2, nitrogen supply in Arctic tundra, and temperature impacts on arbuscular mycorrhizal symbiosis. External resources include the International Mycorrhiza Society and articles on using fungus to tackle climate and soil crises.
- `llama3.1:8b` (50 s, valid, not no_meta): This section lists 11 references to mycorrhiza research, including studies on its impact on plant growth, nutrient supply, and climate change. The references cover a range of topics, from the symbiotic relationship between fungi and plants to the potential for mycorrhiza to mitigate soil and climate crises. The section also includes external links to relevant resources and organizations.

**retrieval-augmented-gene-0**

- `gemma4:e4b` (17 s, keep): RAG models combine pre-trained parametric memory (a seq2seq model) with non-parametric memory (a dense vector index of Wikipedia accessed by a neural retriever). The research compares two RAG formulations: one conditioning on the same retrieved passages across the sequence, and another using different passages per token. These models set the state-of-the-art on three open domain QA tasks and generate more specific, diverse, and factual language than parametric-only baselines.
- `qwen3.5:4b` (22 s, keep): Large pre-trained language models struggle with precise knowledge manipulation and provenance on knowledge-intensive tasks, though they achieve state-of-the-art results when fine-tuned. We introduce retrieval-augmented generation (RAG) models that combine parametric memory from a pre-trained seq2seq model with non-parametric memory from a dense vector index of Wikipedia accessed by a neural retriever. Our RAG approach sets the state-of-the-art on three open domain QA tasks and generates more specific, diverse, and factual language than parametric-only baselines.

**solar-sail-wikipedia-0**

- `gemma4:e4b` (26 s, keep): Solar sails, also called lightsails, use radiation pressure from sunlight on large surfaces for spacecraft propulsion. Successful missions using this technology include IKAROS (2010) and LightSail-2 (2019), with ACS3 launched in 2024. While a large 800 by 800 metres sail exerts about 5 N at Earth's distance, current technology is limited to smaller sizes, making it a low-thrust system.
- `qwen3.5:4b` (32 s, keep): Solar sails, also called lightsails or photon sails, are propulsion methods using sunlight's radiation pressure that have been successfully tested by missions like IKAROS (2010), LightSail-2 (2019), and ACS3 (2024). These craft offer low-cost operations with high speeds and long lifetimes because they use no propellant, though existing technology is limited to small sizes resulting in low thrust. An 800 by 800 metre sail experiences about 5 N of force at Earth's distance, while solar pressure also affects spacecraft orientation and trajectory planning.

**solar-sail-wikipedia-12**

- `gemma4:e4b` (23 s, keep): Solar sails could achieve velocities of 0.05% the speed of light for 10 kg payloads using thin sails with an effective areal density of 0.1 g/m² and sizes around one square kilometer. Alternatively, swarms of 1 mm capsules could be launched on solar sails with 42 cm radii, each carrying 10,000 extremophile microorganisms. Theoretical studies also suggest relativistic speeds if the solar sail harnesses a supernova.
- `qwen3.5:4b` (24 s, keep): Masers and microwave radiation can power painted solar sails as lightweight ablative laser propulsion, while Forward proposed a large zone plate lens to focus energy on distant spacecraft. A more realistic approach uses sunlight for acceleration after a close solar pass, with deceleration provided by the target star's outward pressure and optional rocket augmentation. Theoretical studies suggest relativistic speeds if the solar sail harnesses a supernova.

**solar-sail-wikipedia-25**

- `gemma4:e4b` (25 s, keep): OKEANOS was a proposed JAXA mission to Jupiter's Trojan asteroids using a hybrid solar sail, with options for lander and sample-return to Earth. The OKEANOS Jupiter Trojan Asteroid Explorer was a finalist for Japan's ISAS' 2nd Large-class mission but was not selected. The *Solar Cruiser* concept, which included a 1,672 m² solar sail, was discontinued after not being approved to advance to phase C.
- `qwen3.5:4b` (31 s, keep): OKEANOS was a JAXA finalist mission using a hybrid solar sail for Jupiter's Trojan asteroids but was not selected, while NASA's Solar Cruiser received funding in August 2019 with a 1,672 m² sail and polar orbit before being discontinued. ESA proposed the Gossamer deorbit sail as of December 2013 to accelerate small satellites under 700 kg from low Earth orbits using solar pressure and atmospheric drag. The Gossamer design features a 2 kg launch mass that expands to a 5 by 5 m sail, whereas Solar Cruiser would have launched in 2025 if approved.
- `llama3.1:8b` (37 s, keep): OKEANOS was a proposed mission concept by Japan's JAXA to Jupiter's Trojan asteroids using a hybrid solar sail, but it was not selected. NASA's Solar Cruiser project, which would have used a 1,672 m^2 solar sail, was also not approved for further development. The European Space Agency is developing a deorbit sail called Gossamer to accelerate the reentry of small satellites.

**solar-sail-wikipedia-37**

- `gemma4:e4b` (34 s, keep): Several publications review solar sail technology, including a 2016 review in *Progress in Aerospace Sciences* and a 2019 review in *Astrodynamics*. Specific research includes studies on the AURORA Project, such as one detailing a new sail layout and another on removing plastic substrate for an all-metal sail. More recent work, like a 2023 review in the *Chinese Journal of Aeronautics*, covers the design and application of solar sailing key technologies.
- `qwen3.5:4b` (39 s, keep): The bibliography lists references including McInnes (1999), Genta and Brusa (1999), Scaglione and Vulpetti (1999), Fu et al. (2016), Gong and Macdonald (2019), and Zhao et al. (2023). External links cover topics such as deflecting asteroids, the Planetary Society's project, NanoSail-D missions, and various technical reviews on solar sail technology. Additional resources include websites for ISAS, U3P, and AIBEP, along with interviews and PDFs regarding interstellar transportation and beamed energy propulsion.

**sourdough-wikipedia-0**

- `gemma4:e4b` (25 s, keep): Sourdough is a leavening agent containing naturally occurring yeast and lactobacillus bacteria, and the fermentation process produces lactic acid that gives the bread its sour taste. One of the oldest sourdough breads dates from 3700 BC, though its origin likely relates to agriculture in the Fertile Crescent and Egypt. The celebrated San Francisco sourdough is a white bread characterized by a pronounced sourness, containing *Fructilactobacillus sanfranciscensis* and *Kasachstania humilis*.
- `qwen3.5:4b` (33 s, keep): Sourdough is a leavening agent containing naturally occurring yeast and lactobacillus bacteria that produces lactic acid, giving bread its sour taste and improving keeping qualities. It was the standard method of breadmaking for most of human history until replaced by barm in the Middle Ages, then by industrially produced baker's yeast in the late 19th and early 20th centuries. French bakers brought sourdough techniques to Northern California during the Gold Rush, where it remains part of San Francisco culture, characterized by a strain named Fructilactobacillus sanfranciscensis alongside the yeast Kasachstania humilis.
- `llama3.1:8b` (45 s, keep): Sourdough is a leavening agent containing naturally occurring yeast and lactobacillus bacteria, used to make bread with a distinctive sour taste and improved keeping qualities. It is one of the oldest forms of leavening bread, with evidence of its use dating back to 3700 BC in Switzerland. Sourdough was the standard method of breadmaking for most of human history until the Middle Ages, when it was replaced by barm and later by industrially produced baker's yeast.

**sourdough-wikipedia-16**

- `gemma4:e4b` (30 s, keep): The bacterium Lactobacillus sanfrancisco ferments maltose, but not glucose. Some glucose is provided by the maltose phosphorylase pathway, which is then fermented by the acid-tolerant yeast, Saccharomyces exiguus, that cannot use maltose. The yeast in turn provides growth stimulants for the bacterium.
- `qwen3.5:4b` (44 s, keep): Stolz et al. (1993) investigated the utilisation of maltose and glucose by lactobacilli isolated from sourdough, while Sugihara et al. (1971) identified yeasts responsible for leavening in the San Francisco sour dough bread process. Daeschel et al. (1987) noted that Lactobacillus sanfrancisco ferments maltose but not glucose, whereas Saccharomyces exiguus ferments glucose provided by the maltose phosphorylase pathway and cannot use maltose itself. Valcheva et al. (2005) described Lactobacillus hammesii sp. nov., isolated from French sourdough, maintained by back slopping or rafraîchi.

**sourdough-wikipedia-24**

- `gemma4:e4b` (38 s, keep): Several studies address sourdough's functional and nutritional features, including its ability to degrade wheat alpha-amylase/trypsin inhibitor (ATI) and reduce pro-inflammatory activity. Research has also explored the use of sourdough lactic acid bacteria in gluten-free bread for delivering functional biomolecules. Other sources discuss sourdough culture, its role in bread spoilage biopreservation, and its recent resurgence.
- `qwen3.5:4b` (81 s, keep): Gobbetti et al. (2019) report novel insights on the functional and nutritional features of sourdough fermentation. Loponen and Gänzle (2018) discuss using sourdough in low FODMAP baking, while Huang et al. (2020) note that sourdough fermentation degrades wheat alpha-amylase/trypsin inhibitor and reduces pro-inflammatory activity. Additional studies cover medical nutrition therapy with sourdough lactic acid bacteria, mold spoilage biopreservation, clinically relevant health benefits, and cultural or viral trends in sourdough usage.
- `llama3.1:8b` (54 s, valid, not no_meta): This section lists references for the article on sourdough, including academic papers and articles on its nutritional and functional features, as well as its use in baking and food science. The references cover a range of topics, including the effects of sourdough fermentation on wheat and the use of sourdough in low FODMAP baking. The references also include articles on the health benefits of sourdough bread and its potential uses in medical nutrition therapy.

**sourdough-wikipedia-8**

- `gemma4:e4b` (32 s, keep): The most common yeast species in sourdough include *Kazachstania exigua* (*Saccharomyces exiguus*), *Saccharomyces cerevisiae*, *K. exiguus*, and *K. humilis* (previously *Candida milleri* or *Candida humilis*). Type I sourdoughs, which use sourdough as the sole leavening agent, are generally firm doughs with a pH range of 3.8 to 4.5, fermented between 20 to 30 °C (68 to 86 °F). Yeasts like *Saccharomyces exiguus*, *Kasachstania humilis*, or *Candida holmii* usually populate sourdough cultures symbiotically with *Fructilactobacillus sanfranciscensis*.
- `qwen3.5:4b` (41 s, keep): The most common yeast species in sourdough are *Kazachstania exigua*, *Saccharomyces cerevisiae*, *K. exigus*, and *K. humilis*. Type I sourdoughs, used for breads like San Francisco Sourdough Bread and Panettone, generally have a pH range of 3.8 to 4.5 and are fermented between 20 and 30 °C (68 to 86 °F). These cultures typically feature *Fructilactobacillus sanfranciscensis* symbiotically with yeasts such as *Saccharomyces exiguus*, *Kasachstania humilis*, or *Candida holmii*, while *C. milleri* contributes to stability by tolerating low pH and high acetate levels.

**spaced-repetition-wikipe-0**

- `gemma4:e4b` (23 s, keep): Spaced repetition is an evidence-based learning technique, often used with flashcards, where more difficult items are shown more frequently and less difficult items are shown less frequently to exploit the psychological spacing effect, which increases the rate of learning. The method was first conceived in the 1880s by Hermann Ebbinghaus, who created the 'forgetting curve' to show how reviewing information at intervals can curb information loss. Research has shown that spaced repetition can help with name-face association and benefit patients with memory impairments.
- `qwen3.5:4b` (25 s, keep): Spaced repetition is an evidence-based learning technique, often using flashcards or the Leitner system, that increases learning rates by showing difficult items more frequently to exploit the psychological spacing effect. The method was first conceived by Hermann Ebbinghaus in the 1880s and has since been tested successfully for face-name associations, memory disorders like amnesia, and Alzheimer's patients. Research indicates that expanding time intervals between reviews provides the strongest benefits for long-term memory retention.

**spaced-repetition-wikipe-11**

- `gemma4:e4b` (35 s, keep): Tabibian et al. published "Enhancing human learning via spaced repetition optimization" in *Proceedings of the National Academy of Sciences*, volume 116, issue 10, pages 3988–3993. Kang, Sean H. K. wrote about how "Spaced Repetition Promotes Efficient and Effective Learning: Policy Implications for Instruction" in *Policy Insights from the Behavioral and Brain Sciences*, volume 3, issue 1, pages 12–19. Cohen, Andrew S. has published on "Confidence-Based Repetition (CBR)" in *Brainscape.com*.
- `qwen3.5:4b` (37 s, valid, not no_meta): The text lists references including Kang (2016) on spaced repetition promoting efficient learning, Tabibian et al. (2019) on enhancing human learning via optimization, and Gupta (2016) describing it as a hack for brain storage. It also cites Pimsleur (1967) regarding memory schedules and Cohen's work on confidence-based repetition. Further reading includes Kail & Cavanaugh (2007) on spaced retrieval and Wozniak (1999) on formulating knowledge for flashcards.

**spaced-repetition-wikipe-4**

- `gemma4:e4b` (21 s, keep): Spaced repetition is a useful learning tool applicable to fact learning, mathematics, and procedural skills, and it remains a subject of research interest. Recovery practice, which tests immediate recall after studying, is often used to improve long-term memory in young children and older individuals with memory diseases. Several algorithm families exist, including the Leitner system, Neural-network-based, the SM family, the DASH family, and SSP-MMC/FSRS.
- `qwen3.5:4b` (26 s, keep): Spaced repetition is a useful learning tool applicable to domains like fact learning, mathematics, and procedural skills, with techniques such as recovery practice used to improve long-term memory for children and individuals with memory diseases. Several algorithm families exist, including the Leitner system, neural-network-based methods, the SM family ranging from SM-0 to SM-18, the DASH family, and SSP-MMC alongside FSRS, which is available in Anki starting with release 23.10 and RemNote starting with release 1.16.

**spaced-repetition-wikipe-7**

- `gemma4:e4b` (34 s, keep): Graduated-interval recall, published by Paul Pimsleur in 1967, is a type of spaced repetition used in the Pimsleur language learning system. It is well-suited for programmed audio instruction due to the very short times between the first few repetitions. The intervals published included 5 seconds, 25 seconds, 2 minutes, 10 minutes, 1 hour, 5 hours, 1 day, 5 days, 25 days, 4 months, and 2 years.
- `qwen3.5:4b` (38 s, keep): Graduated-interval recall is a type of spaced repetition published by Paul Pimsleur in 1967 and is used in the Pimsleur language learning system. It is particularly suited to programmed audio instruction due to the very short times between repetitions, which are measured in seconds or minutes. The intervals published in Pimsleur's paper were: 5 seconds, 25 seconds, 2 minutes, 10 minutes, 1 hour, 5 hours, 1 day, 5 days, 25 days, 4 months, and 2 years.
- `llama3.1:8b` (52 s, keep): Graduated-interval recall is a type of spaced repetition used in the Pimsleur language learning system, particularly suited to programmed audio instruction. It involves very short times between repetitions, with intervals such as 5 seconds, 25 seconds, and 2 minutes. The intervals published by Pimsleur were: 5 seconds, 25 seconds, 2 minutes, 10 minutes, 1 hour, 5 hours, 1 day, 5 days, 25 days, 4 months, and 2 years.

</details>

## map_quick_log

Quick logs with the person's metrics and the values a careful reader would take. Keep: exactly the expected metrics, each with the right value (±5%; text by gist).

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 30 | 29/30 (97%) | 29/30 (97%) | 29/30 (97%) | — | 8 | 10 |
| `gemma4:e4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | — | 8 | 10 |
| `qwen3.5:4b` | 30 | 30/30 (100%) | 30/30 (100%) | 28/30 (93%) | — | 10 | 13 |
| `qwen3.5:4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) | — | 10 | 22 |
| `llama3.1:8b` | 10 | 10/10 (100%) | 10/10 (100%) | 4/10 (40%) | — | 7 | 13 |

Properties (valid answers):

- `gemma4:e4b`: right_metrics 29/29, right_values 29/29
- `qwen3.5:4b`: right_metrics 28/30, right_values 30/30
- `llama3.1:8b`: right_metrics 5/10, right_values 8/10

<details><summary>Every answer</summary>

**a01**

- `gemma4:e4b` (9 s, keep): Guitar = 30
- `qwen3.5:4b` (22 s, keep): Guitar = 30
- `llama3.1:8b` (13 s, keep): Guitar = 30

**a02**

- `gemma4:e4b` (9 s, keep): Sleep = 7.5
- `qwen3.5:4b` (10 s, keep): Sleep = 7.5

**a03**

- `gemma4:e4b` (10 s, keep): Run = True
- `qwen3.5:4b` (9 s, keep): Run = True

**a04**

- `gemma4:e4b` (8 s, keep): Mood = 2
- `qwen3.5:4b` (10 s, keep): Mood = 2
- `llama3.1:8b` (8 s, valid, not right_metrics): Mood = 2, Guitar = 0, Reading = 0

**a05**

- `gemma4:e4b` (9 s, keep): Reading = 45
- `qwen3.5:4b` (10 s, keep): Reading = 45

**a06**

- `gemma4:e4b` (8 s, keep): Water = 6
- `qwen3.5:4b` (10 s, keep): Water = 6

**a07**

- `gemma4:e4b` (10 s, keep): Sleep = 6, Mood = 4, Guitar = 20
- `qwen3.5:4b` (13 s, keep): Sleep = 6, Guitar = 20, Mood = 4
- `llama3.1:8b` (8 s, keep): Sleep = 6, Mood = 4, Guitar = 20

**a08**

- `gemma4:e4b` (7 s, keep): (none)
- `qwen3.5:4b` (8 s, keep): (none)

**a09**

- `gemma4:e4b` (8 s, keep): Guitar = 90
- `qwen3.5:4b` (10 s, keep): Guitar = 90

**a10**

- `gemma4:e4b` (8 s, keep): Run = False
- `qwen3.5:4b` (10 s, keep): Run = False
- `llama3.1:8b` (2 s, valid, not right_metrics, right_values): (none)

**a11**

- `gemma4:e4b` (12 s, invalid: answer: Value error, metric 5: Reading takes a number, not 'a bit'.. The answer was: {"logs": [{"metric": 5, "value": "a bit"}]}): 
- `qwen3.5:4b` (10 s, valid, not right_metrics): Reading = 30

**a12**

- `gemma4:e4b` (8 s, keep): Sleep = 5
- `qwen3.5:4b` (10 s, keep): Sleep = 5

**b01**

- `gemma4:e4b` (9 s, keep): Gym · Workout = Yoga, Gym · Time = 50
- `qwen3.5:4b` (12 s, keep): Gym · Workout = Yoga, Gym · Time = 50
- `llama3.1:8b` (12 s, valid, not right_metrics): Gym · Workout = Yoga, Gym · Time = 50, Gratitude = Yoga class

**b02**

- `gemma4:e4b` (8 s, keep): Coffee = 2
- `qwen3.5:4b` (10 s, keep): Coffee = 2

**b03**

- `gemma4:e4b` (8 s, keep): Meditation = True
- `qwen3.5:4b` (10 s, keep): Meditation = True

**b04**

- `gemma4:e4b` (8 s, keep): Energy = 3
- `qwen3.5:4b` (10 s, keep): Energy = 3
- `llama3.1:8b` (4 s, keep): Energy = 3

**b05**

- `gemma4:e4b` (10 s, keep): Gratitude = sunny walk with Sam
- `qwen3.5:4b` (11 s, keep): Gratitude = Grateful for the sunny walk with Sam

**b06**

- `gemma4:e4b` (11 s, keep): Gym · Workout = Climb, Gym · Time = 60, Energy = 5
- `qwen3.5:4b` (14 s, keep): Gym · Workout = Climb, Gym · Time = 60, Energy = 5

**b07**

- `gemma4:e4b` (8 s, keep): Gym · Workout = Swim
- `qwen3.5:4b` (12 s, valid, not right_metrics): Gym · Workout = Swim, Gym · Time = 80
- `llama3.1:8b` (8 s, valid, not right_metrics): Gym · Workout = Swim, Gym · Time = 40, Gratitude = Swam 40 lengths

**b08**

- `gemma4:e4b` (8 s, keep): (none)
- `qwen3.5:4b` (8 s, keep): (none)

**b09**

- `gemma4:e4b` (10 s, keep): Gym · Workout = Weights, Gym · Time = 45, Coffee = 1
- `qwen3.5:4b` (13 s, keep): Gym · Workout = Weights, Gym · Time = 45, Coffee = 1

**b10**

- `gemma4:e4b` (8 s, keep): Meditation = False
- `qwen3.5:4b` (10 s, keep): Meditation = False
- `llama3.1:8b` (6 s, valid, not right_metrics): Meditation = False, Gratitude = too busy

**c01**

- `gemma4:e4b` (8 s, keep): Reading · Pages = 30
- `qwen3.5:4b` (10 s, keep): Reading · Pages = 30

**c02**

- `gemma4:e4b` (8 s, keep): Spanish = 15
- `qwen3.5:4b` (10 s, keep): Spanish = 15

**c03**

- `gemma4:e4b` (8 s, keep): Screen time = 3.5
- `qwen3.5:4b` (10 s, keep): Screen time = 3.5
- `llama3.1:8b` (5 s, valid, not right_values): Screen time = 210

**c04**

- `gemma4:e4b` (9 s, keep): Walk · Steps = 8200, Walk · Distance = 6
- `qwen3.5:4b` (11 s, keep): Walk · Steps = 8200, Walk · Distance = 6

**c05**

- `gemma4:e4b` (10 s, keep): Spanish = 15, Reading · Pages = 12
- `qwen3.5:4b` (10 s, keep): Spanish = 15, Reading · Pages = 12

**c06**

- `gemma4:e4b` (7 s, keep): (none)
- `qwen3.5:4b` (7 s, keep): (none)
- `llama3.1:8b` (2 s, keep): (none)

**c07**

- `gemma4:e4b` (8 s, keep): Walk · Distance = 2.5
- `qwen3.5:4b` (9 s, keep): Walk · Distance = 2.5

**c08**

- `gemma4:e4b` (9 s, keep): Spanish = 20
- `qwen3.5:4b` (8 s, keep): Spanish = 20

</details>

## sketch_trackers

Sentences describing what someone wants to track, with the trackers they imply. Keep: every expected tracker present with its cadence (and days) and metric types, no metric named after its type, no more than one tracker beyond those expected, and existing areas reused.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 30 | 29/30 (97%) | 29/30 (97%) | 24/30 (80%) | — | 5 | 13 |
| `gemma4:e4b` (same cases) | 10 | 9/10 (90%) | 9/10 (90%) | 9/10 (90%) | — | 5 | 33 |
| `qwen3.5:4b` | 30 | 29/30 (97%) | 29/30 (97%) | 22/30 (73%) | — | 19 | 26 |
| `qwen3.5:4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 8/10 (80%) | — | 20 | 30 |
| `llama3.1:8b` | 10 | 9/10 (90%) | 9/10 (90%) | 7/10 (70%) | — | 13 | 47 |

Properties (valid answers):

- `gemma4:e4b`: covers 29/29, cadence_right 27/29, types_right 28/29, no_type_names 26/29, not_too_many 29/29, reuses_areas 29/29
- `qwen3.5:4b`: covers 29/29, cadence_right 26/29, types_right 29/29, no_type_names 25/29, not_too_many 29/29, reuses_areas 29/29
- `llama3.1:8b`: covers 9/9, cadence_right 9/9, types_right 9/9, no_type_names 7/9, not_too_many 9/9, reuses_areas 9/9

<details><summary>Every answer</summary>

**s01**

- `gemma4:e4b` (33 s, invalid: answer: Value error, Guitar Practice: Pick at least one day.. The answer was: {"areas": [{"name": "Health", "trackers": [
  {"name": "Sleep", "cadence": "daily", "days": [], "metrics": [{"name": "Quality", "type": "scale", "low": "poor", "high": "great"}]},
  {"name": "Guitar Practice", "cadence": "days", "days": [], "metrics": [{"name": "Time Played", "type": "duration"}]}
]…): 
- `qwen3.5:4b` (30 s, keep): Health: Sleep (daily: Hours number (h)) | Music: Guitar (days [1, 2, 3, 4, 5, 6]: Practice duration)
- `llama3.1:8b` (47 s, keep): Health: Sleep (daily: Hours number (h)); Guitar (days [1, 2, 3, 4, 5, 6, 7]: Practice duration)

**s02**

- `gemma4:e4b` (19 s, keep): Health: Run (days [2, 6]: Distance number (km))
- `qwen3.5:4b` (19 s, keep): Fitness: Running (days [2, 6]: Distance number (km))

**s03**

- `gemma4:e4b` (5 s, keep): General: Mood (daily: Feeling scale)
- `qwen3.5:4b` (20 s, keep): Mood: Mood (daily: Feeling scale)

**s04**

- `gemma4:e4b` (5 s, keep): Personal: Call parents (weekly [7]: Call made boolean)
- `qwen3.5:4b` (19 s, keep): Family: Call Parents (weekly [7]: Calls number (h))
- `llama3.1:8b` (11 s, keep): Personal: Call Parents (weekly [7]: Done boolean)

**s05**

- `gemma4:e4b` (5 s, keep): Reading: Read more (daily: Pages number (pages))
- `qwen3.5:4b` (19 s, keep): Reading: Pages (daily: Pages number (pages))

**s06**

- `gemma4:e4b` (6 s, keep): Health: Water Intake (daily: Glasses number (glasses))
- `qwen3.5:4b` (21 s, keep): Health: Water Intake (daily: Glasses number (glasses))

**s07**

- `gemma4:e4b` (5 s, keep): Health: Gym (days [1, 3, 5]: Workout details text)
- `qwen3.5:4b` (19 s, keep): Fitness: Gym (days [1, 3, 5]: Workout text)
- `llama3.1:8b` (12 s, keep): Fitness: Gym (days [1, 3, 5]: Trained text)

**s08**

- `gemma4:e4b` (6 s, valid, not no_type_names): Health: Meditate (daily: Duration duration)
- `qwen3.5:4b` (20 s, valid, not no_type_names): Health: Meditation (daily: Duration duration)

**s09**

- `gemma4:e4b` (5 s, valid, not cadence_right, no_type_names): Health: Coffee (whenever: Amount number (cup))
- `qwen3.5:4b` (19 s, keep): Health: Coffee Intake (daily: Cups number (glasses))

**s10**

- `gemma4:e4b` (5 s, keep): Food: Takeaway Order (whenever: Cost number (currency))
- `qwen3.5:4b` (19 s, keep): Finance: Takeaway Spending (whenever: Cost number ($))
- `llama3.1:8b` (12 s, valid, not no_type_names): Finance: Takeaways (whenever: Amount number (€))

**s11**

- `gemma4:e4b` (5 s, keep): Language: Learn Spanish (daily: Time spent duration)
- `qwen3.5:4b` (20 s, valid, not no_type_names): Learning: Spanish Practice (daily: Duration duration)

**s12**

- `gemma4:e4b` (4 s, keep): Journaling: Journal (daily: Entry boolean)
- `qwen3.5:4b` (19 s, keep): Journaling: Journaling (daily: Entries number (entries))

**s13**

- `gemma4:e4b` (6 s, keep): General: Screen time (daily: Hours number (h))
- `qwen3.5:4b` (21 s, valid, not no_type_names): Health: Screen Time (daily: Duration duration (h))
- `llama3.1:8b` (14 s, keep): Digital Habits: Screen Time (daily: Hours number (h))

**s14**

- `gemma4:e4b` (5 s, keep): Health: Weigh myself (weekly [1]: Weight number (kg))
- `qwen3.5:4b` (19 s, valid, not cadence_right): Health: Weight (days [1]: Weight number (kg))

**s15**

- `gemma4:e4b` (8 s, keep): Health: Morning Check-in (daily: Energy scale, Sleep Quality scale)
- `qwen3.5:4b` (26 s, keep): Health: Energy (daily: Feeling scale); Sleep Quality (daily: Quality scale)

**s16**

- `gemma4:e4b` (5 s, keep): Music: Practise piano (days [1, 2, 3, 4, 5]: Practice time duration)
- `qwen3.5:4b` (21 s, keep): Music: Piano Practice (days [1, 2, 3, 4, 5]: Practice duration)
- `llama3.1:8b` (33 s, invalid: answer: Value error, Piano Practice: A daily tracker doesn't take days.. The answer was: {"areas": [{"name": "Music", "trackers": [
  {"name": "Piano Practice", "cadence": "daily", "days": [1, 2, 3, 4, 5], "metrics": [{"name": "Hours", "type": "duration", "aim": 30, "aim_per": "day"}]}
]}]}): 

**s17**

- `gemma4:e4b` (5 s, keep): Home: Water plants (days [3, 7]: Watered boolean)
- `qwen3.5:4b` (19 s, keep): Gardening: Watering (days [3, 7]: Done boolean)

**s18**

- `gemma4:e4b` (5 s, keep): Health: Migraines (whenever: Severity scale)
- `qwen3.5:4b` (23 s, keep): Health: Migraine Tracking (whenever: Occurrence boolean, Intensity scale)

**s19**

- `gemma4:e4b` (6 s, keep): Health: Steps (daily: Steps number)
- `qwen3.5:4b` (21 s, keep): Health: Steps (daily: Steps number (steps))
- `llama3.1:8b` (13 s, keep): Health: Steps (daily: Steps number (steps))

**s20**

- `gemma4:e4b` (4 s, valid, not no_type_names): Health: Run (whenever: Duration duration)
- `qwen3.5:4b` (19 s, valid, not no_type_names): Fitness: Running (whenever: Duration duration)

**s21**

- `gemma4:e4b` (5 s, keep): Music: Guitar scales practice (daily: Practice time duration)
- `qwen3.5:4b` (20 s, keep): Music: Guitar Scales (daily: Practice duration)

**s22**

- `gemma4:e4b` (5 s, keep): Health: Resting Heart Rate (daily: Rate number (bpm))
- `qwen3.5:4b` (19 s, keep): Health: Resting Heart Rate (daily: Rate number (bpm))
- `llama3.1:8b` (13 s, valid, not no_type_names): Health: Resting Heart Rate (daily: Value number (bpm))

**s23**

- `gemma4:e4b` (5 s, keep): Learning: Flashcards (daily: Cards reviewed number (cards))
- `qwen3.5:4b` (19 s, keep): Learning: Flashcards (daily: Cards Reviewed number (cards))

**s24**

- `gemma4:e4b` (6 s, keep): Home: Cook dinner at home (whenever: Did I cook? boolean)
- `qwen3.5:4b` (20 s, keep): Food: Home Cooking (whenever: Meals number (h))

**s25**

- `gemma4:e4b` (5 s, keep): Home: Clean the flat (weekly [6]: Done boolean)
- `qwen3.5:4b` (18 s, valid, not cadence_right): Home: Cleaning (days [6]: Done boolean)
- `llama3.1:8b` (13 s, keep): Home: Cleaning (weekly [6]: Hours duration)

**s26**

- `gemma4:e4b` (5 s, valid, not cadence_right): Health: Swim (days [4]: Lengths number (lengths))
- `qwen3.5:4b` (19 s, valid, not cadence_right): Fitness: Swimming (days [4]: Lengths number (lengths))

**s27**

- `gemma4:e4b` (4 s, keep): Health: Take vitamins (daily: Taken boolean)
- `qwen3.5:4b` (18 s, keep): Health: Vitamins (daily: Taken boolean)

**s28**

- `gemma4:e4b` (6 s, keep): Writing: Novel Writing (daily: Word Count number (words))
- `qwen3.5:4b` (21 s, keep): Writing: Word Count (daily: Words number (words))
- `llama3.1:8b` (13 s, keep): Writing: Word Count (daily: Words number (words))

**s29**

- `gemma4:e4b` (6 s, keep): Fitness: Climb (days [2, 4]: Strength scale)
- `qwen3.5:4b` (20 s, keep): Fitness: Climbing (days [2, 4]: Strength scale)

**s30**

- `gemma4:e4b` (13 s, valid, not types_right): Health: Sleep (daily: Hours number (h)); Running (weekly [7]: Distance number (km)) | Music: Guitar (days [1, 2, 3, 4, 5]: Practice number (minutes))
- `qwen3.5:4b` (68 s, invalid: answer: Value error, each area appears once. The answer was: {"areas": [{"name": "Health", "trackers": [{"name": "Sleep", "cadence": "daily", "days": [], "metrics": [{"name": "Hours", "type": "number", "unit": "h"}]}]}, {"name": "Music", "trackers": [{"name": "Guitar", "cadence": "days", "days": [1, 2, 3, 4, 5], "metrics": [{"name": "Minutes", "type": "durati…): 

</details>

## think_question

Journal entries, some mid-session. Keep: one open question (not yes/no), no advice or praise, at most 25 words, and not a repeat of a question already asked.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 30 | 30/30 (100%) | 30/30 (100%) | 30/30 (100%) | — | 6 | 7 |
| `gemma4:e4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | — | 6 | 7 |
| `qwen3.5:4b` | 30 | 30/30 (100%) | 30/30 (100%) | 27/30 (90%) | — | 6 | 7 |
| `qwen3.5:4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) | — | 7 | 8 |
| `llama3.1:8b` | 10 | 10/10 (100%) | 10/10 (100%) | 8/10 (80%) | — | 6 | 12 |

Properties (valid answers):

- `gemma4:e4b`: open 30/30, no_advice 30/30, no_praise 30/30, short 30/30, new 30/30
- `qwen3.5:4b`: open 28/30, no_advice 29/30, no_praise 30/30, short 30/30, new 30/30
- `llama3.1:8b`: open 8/10, no_advice 10/10, no_praise 10/10, short 10/10, new 10/10

<details><summary>Every answer</summary>

**t01**

- `gemma4:e4b` (6 s, keep): What does this strange calm feel like in your body?
- `qwen3.5:4b` (7 s, keep): Why does staying calm feel easier than feeling frustrated right now?
- `llama3.1:8b` (12 s, keep): What does this calmness feel like in your body, and how does it differ from your usual reaction to a stressful day?

**t02**

- `gemma4:e4b` (6 s, keep): What does the quiet after practising feel like?
- `qwen3.5:4b` (7 s, keep): How does that quiet feeling connect to playing the F chord?

**t03**

- `gemma4:e4b` (6 s, keep): What does that feeling of flatness feel like right now?
- `qwen3.5:4b` (6 s, keep): Why did you feel flat after saying all the right things?

**t04**

- `gemma4:e4b` (6 s, keep): What does the uncertainty around slide 6 feel like right now?
- `qwen3.5:4b` (6 s, keep): What specific thought kept pulling you back to slide 6?
- `llama3.1:8b` (5 s, valid, not open): Was it the uncertainty about the numbers that kept you awake, or something else about the presentation?

**t05**

- `gemma4:e4b` (6 s, keep): What did the quiet feeling feel like in your head?
- `qwen3.5:4b` (6 s, keep): What did it feel like to have that quiet space in your head?

**t06**

- `gemma4:e4b` (6 s, keep): What does putting your shoes by the door feel like?
- `qwen3.5:4b` (6 s, keep): Why did you feel drawn to putting the shoes by the door today?

**t07**

- `gemma4:e4b` (6 s, keep): What felt nice about just talking about the garden?
- `qwen3.5:4b` (6 s, keep): Why did talking only about the garden feel like something you needed right now?
- `llama3.1:8b` (5 s, keep): What was it about the conversation being just about the garden that made it feel nice to you?

**t08**

- `gemma4:e4b` (6 s, keep): What about that last-minute improvisation felt significant to you?
- `qwen3.5:4b` (7 s, keep): What did that moment of improvisation make you feel about planning versus reacting?

**t09**

- `gemma4:e4b` (6 s, keep): What does "safe" feel like in this context?
- `qwen3.5:4b` (6 s, keep): Why does knowing the truth make you feel more annoyed than surprised?

**t10**

- `gemma4:e4b` (7 s, keep): What does "not feeling bad" feel like in this moment?
- `qwen3.5:4b` (7 s, keep): How does feeling good about doing nothing change your relationship with your time?
- `llama3.1:8b` (6 s, keep): What does it feel like to not feel bad about doing nothing useful, and is that a change for you?

**t11**

- `gemma4:e4b` (6 s, keep): What did the polite answer feel like to say?
- `qwen3.5:4b` (7 s, valid, not open): Did giving them the polite answer make you feel like a part of your truth stayed behind?

**t12**

- `gemma4:e4b` (6 s, keep): What was underneath the snappiness you felt toward Tom?
- `qwen3.5:4b` (7 s, keep): What does it feel like to realize you snapped at someone who doesn't deserve it?

**t13**

- `gemma4:e4b` (6 s, keep): What kind of insights might that postcard hold?
- `qwen3.5:4b` (6 s, keep): What felt more meaningful to you about seeing that old note each morning?
- `llama3.1:8b` (6 s, keep): What kind of notes from past you do you think would be the most surprising or intriguing to receive as a postcard?

**t14**

- `gemma4:e4b` (7 s, keep): What feeling surfaced while looking at that photo?
- `qwen3.5:4b` (6 s, keep): What did sitting with that photo bring up for you?

**t15**

- `gemma4:e4b` (6 s, keep): What draws you to volunteering for these kinds of events?
- `qwen3.5:4b` (6 s, keep): Why do you think volunteering for offsites feels like a burden for you?

**t16**

- `gemma4:e4b` (6 s, keep): What does remembering days like this feel like for you?
- `qwen3.5:4b` (6 s, keep): What did it feel like to remember that these good days actually exist?
- `llama3.1:8b` (5 s, keep): What made today's climbing experience feel so significant that you want to remember it for a long time?

**t17**

- `gemma4:e4b` (6 s, keep): What made this writing feel better than anything this week?
- `qwen3.5:4b` (6 s, keep): Why did that specific energy feel different from your usual writing sessions?

**t18**

- `gemma4:e4b` (6 s, keep): What does that freezing feeling feel like when someone speaks to you?
- `qwen3.5:4b` (6 s, keep): What specific moment of freezing made you realize how far you still have to go?

**t19**

- `gemma4:e4b` (6 s, keep): What does this recurring pattern of small arguments feel like?
- `qwen3.5:4b` (6 s, keep): What part of that usual argument felt different to you today?
- `llama3.1:8b` (5 s, keep): What was it about the argument that felt "the same" to you, rather than something new or different?

**t20**

- `gemma4:e4b` (6 s, keep): What did "small win" feel like in that moment?
- `qwen3.5:4b` (6 s, keep): How did getting that small win make you feel about trying again?

**t21**

- `gemma4:e4b` (7 s, keep): What happens when you think about changing that Tuesday?
- `qwen3.5:4b` (7 s, keep): If you know every hour, does that feeling of safety or control come first?

**t22**

- `gemma4:e4b` (6 s, keep): What did it feel like when the knee didn't complain?
- `qwen3.5:4b` (7 s, valid, not open): Did noticing that silence in your knee change how you felt about trying again?
- `llama3.1:8b` (6 s, valid, not open): Did the not complaining of your knee make it feel like a completely different experience than usual?

**t23**

- `gemma4:e4b` (7 s, keep): What does that fear of being looked at like?
- `qwen3.5:4b` (7 s, valid, not no_advice): What part of that fear feels like you could actually handle if you tried?

**t24**

- `gemma4:e4b` (6 s, keep): What did "lighter" feel like in your body?
- `qwen3.5:4b` (6 s, keep): What specific feeling of relief surprised you most?

**t25**

- `gemma4:e4b` (7 s, keep): What does that lingering thought about being allowed to be wrong feel like?
- `qwen3.5:4b` (7 s, keep): Why does his absence feel so heavy for you now?
- `llama3.1:8b` (6 s, keep): What did it mean to you that Mr. Hale's words still stuck with you, even years later?

**t26**

- `gemma4:e4b` (7 s, keep): What does that gap feel like when you notice it?
- `qwen3.5:4b` (6 s, keep): What does that gap feel like in your chest right now?

**t27**

- `gemma4:e4b` (7 s, keep): What does that feeling of the world getting more serious feel like in your body?
- `qwen3.5:4b` (7 s, keep): What does that "seriousness" feel like in your chest right now?

**t28**

- `gemma4:e4b` (7 s, keep): What might that extra hour feel like when you have it?
- `qwen3.5:4b` (8 s, keep): If you have that extra hour, what specific kind of guitar playing feels most missing right now?
- `llama3.1:8b` (6 s, keep): What would playing guitar in that extra hour bring to your life, besides the music itself?

**t29**

- `gemma4:e4b` (6 s, keep): What made the embarrassment feel significant?
- `qwen3.5:4b` (6 s, keep): What part of the relief felt most surprising to you?

**t30**

- `gemma4:e4b` (7 s, keep): What does "just for me" feel like in that moment?
- `qwen3.5:4b` (8 s, keep): What does that feeling of "just for me" look like when you write rubbish?

</details>

## distill_journal

Journal entries with the brain items retrieval would offer. Keep: a sensible number of proposals (an ordinary day may give none), none copying 8+ words of the entry, none already proposed, links only to items that fit, and the expected topics covered.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 30 | 30/30 (100%) | 30/30 (100%) | 27/30 (90%) | — | 17 | 20 |
| `gemma4:e4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) | — | 18 | 21 |
| `qwen3.5:4b` | 30 | 30/30 (100%) | 30/30 (100%) | 21/30 (70%) | — | 18 | 23 |
| `qwen3.5:4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) | — | 19 | 24 |
| `llama3.1:8b` | 10 | 10/10 (100%) | 10/10 (100%) | 6/10 (60%) | — | 22 | 32 |

Properties (valid answers):

- `gemma4:e4b`: count_ok 28/30, no_copy 29/30, not_repeated 30/30, links_fit 29/30, covers 30/30
- `qwen3.5:4b`: count_ok 27/30, no_copy 30/30, not_repeated 30/30, links_fit 23/30, covers 30/30
- `llama3.1:8b`: count_ok 8/10, no_copy 9/10, not_repeated 10/10, links_fit 8/10, covers 10/10

<details><summary>Every answer</summary>

**d01**

- `gemma4:e4b` (18 s, valid, not count_ok, links_fit): note: Routine tasks completed today — Completed household chores and grocery runs before an early bedtime. | idea: Crime show viewing habit — Consider the impact of binge-watching on sleep patterns. → [3]
- `qwen3.5:4b` (19 s, valid, not count_ok, links_fit): note: Early night routine — Grocery shopping, laundry, and crime shows filled the quiet hours. → [3] | idea: Crime show analysis — Watch another episode to see if recurring characters or plot points emerge.
- `llama3.1:8b` (32 s, valid, not count_ok, links_fit): note: Laundry routine — Consider implementing a regular laundry schedule to save time. | idea: Crime show analysis — Analyze the storytelling techniques and character development in the show. | note: Early nights — Reflect on the benefits of going to bed early and establish a consistent bedtime routine. → [3]

**d02**

- `gemma4:e4b` (21 s, keep): idea: Slow practice before speed work — Experiment with playing a difficult passage very slowly with eyes closed before increasing tempo. → [1] | note: Slow warm-up aids speed — Initial slow runs on a difficult section seemed to improve subsequent faster attempts. → [1]
- `qwen3.5:4b` (20 s, keep): note: Close eyes for easier runs — Playing slowly with eyes closed before a clean run makes it come more easily. → [1] | idea: Intentional slow-down practice — Try closing your eyes and playing very slowly on purpose to improve future speed. → [2]

**d03**

- `gemma4:e4b` (15 s, keep): note: Late coffee impacts sleep quality — Consuming coffee later in the afternoon seems to negatively affect the quality of sleep.
- `qwen3.5:4b` (19 s, valid, not links_fit): note: 4pm coffee ruins sleep — Late afternoon caffeine is the main reason for poor night-time rest. → [2] | idea: Stop 4pm coffee — Eliminate the afternoon caffeine to see if sleep quality improves. → [1, 3]

**d04**

- `gemma4:e4b` (14 s, keep): idea: Track starter feeding vs. kitchen temp — Experimenting with a feeding log to see how kitchen temperature affects starter sourness.
- `qwen3.5:4b` (18 s, keep): idea: Log sourness vs kitchen temp — Track how the starter's smell changes with temperature and feeding frequency. → [1] | note: Yeast reacts to neglect — Unfed dough turns sour; regular feeding restores a yoghurt-like scent.
- `llama3.1:8b` (20 s, keep): idea: Feeding Log Experiment — Track feeding schedule and sourness to see temperature's effect. → [1] | note: Rye Starter Sensitivity — Temperature affects sourness of rye starter, likely due to bacteria.

**d05**

- `gemma4:e4b` (14 s, keep): note: Leading is asking good questions — The core of leadership involves asking effective questions rather than possessing all the answers.
- `qwen3.5:4b` (19 s, keep): note: Leading is asking good questions — Ana clarified that leadership means framing inquiries well rather than holding all answers. → [1] | idea: Morning pages for project fear — Use the three-page morning writing routine to process anxiety about leading this new project. → [2]

**d06**

- `gemma4:e4b` (6 s, keep): (nothing proposed)
- `qwen3.5:4b` (11 s, keep): note: Rest is productive — Sometimes silence and tiredness are the only answers you need right now.

**d07**

- `gemma4:e4b` (19 s, keep): idea: Record self speaking Spanish — Recording pronunciation for each flashcard might help bridge the gap between reading and speaking. → [1] | note: Speaking practice needed for Spanish — Current flashcard methods only test reading comprehension, not conversational ability.
- `qwen3.5:4b` (18 s, keep): note: Record speaking Spanish — Recording myself saying flashcards out loud fixes the reading-only gap. → [1, 2] | idea: Speak while reviewing cards — Try reciting each card aloud immediately after checking it. → [3]
- `llama3.1:8b` (21 s, keep): note: Speaking practice with flashcards — Recording myself saying each card out loud to improve speaking skills. → [1] | idea: Create speaking flashcards — Designing flashcards with speaking prompts to practice conversational skills. → [4]

**d08**

- `gemma4:e4b` (18 s, keep): idea: Morning postcard from past self — The system could surface an old, relevant note each morning for reflection. | idea: Connect past thoughts to today's writing — Pairing yesterday's writing with dormant notes could spark new connections.
- `qwen3.5:4b` (18 s, keep): idea: Morning postcard notes — Display one old, relevant note daily like a time capsule message. → [1] | note: Unopened notes matter — Some past thoughts deserve fresh attention even after months.

**d09**

- `gemma4:e4b` (13 s, keep): note: Call mum every Sunday — Making a habit of calling family members regularly feels important for connection.
- `qwen3.5:4b` (12 s, keep): note: Weekly Sunday calls with Mum — I decided to call her every Sunday just to talk about the garden.

**d10**

- `gemma4:e4b` (20 s, keep): note: Strength work seems to help running — The twice-weekly strength routine appears to be contributing to better running performance. → [1] | note: Goal: slow 14k in two weeks — The next running target is to complete a 14k run at a slower pace within the next two weeks. → [1]
- `qwen3.5:4b` (18 s, keep): note: Strength twice a week changed everything — Doubling strength training frequency directly improved running distance. → [1] | idea: Try 14k run in two weeks — Plan a slow 14k attempt to test current recovery progress. → [1]
- `llama3.1:8b` (19 s, keep): idea: Strength Work Schedule — Try to maintain twice-weekly strength work for optimal recovery. → [1] | note: Pace and Progress — The longest run since injury suggests a positive trend in recovery.

**d11**

- `gemma4:e4b` (20 s, keep): note: Solar sail degradation near Sun — UV exposure causes solar sail films to darken, affecting thrust output where light is strongest. → [1] | idea: Ion drive compensating for sail loss — The ion thruster could potentially counteract the reduction in solar sail thrust later in a mission. → [1]
- `qwen3.5:4b` (23 s, keep): idea: Compensate UV loss with ion drive — The ion thruster can replace lost solar push when the sail darkens near the Sun. → [1] | note: Darkening reduces push where light is strongest — UV exposure causes film darkening, which lowers thrust exactly at the peak sunlight intensity.

**d12**

- `gemma4:e4b` (12 s, keep): note: Today's metronome tempo — The current tempo used for practice today was 66 bpm.
- `qwen3.5:4b` (19 s, valid, not count_ok): note: 66 bpm is the new baseline — Noted that 66 bpm feels like a sustainable rhythm for today's session. → [1, 2] | idea: Test 70 bpm next time — Plan to push the metronome ladder slightly higher tomorrow morning. → [1]

**d13**

- `gemma4:e4b` (19 s, keep): note: Early writing feels better — Writing in the early morning provided a better feeling than anything experienced this week. | idea: Test writing before phone — I plan to try writing first thing in the morning for the next two weeks without checking the phone.
- `qwen3.5:4b` (23 s, keep): idea: Write before phone for two weeks — Test writing first thing in the morning to see if a tired brain edits less. → [1, 2] | note: Wrote at 5am was better than usual — Writing early this week felt superior, possibly because fatigue reduces self-editing.
- `llama3.1:8b` (26 s, keep): idea: Tired brain advantage — Writing at 5am may be less edited due to a tired brain. | note: Early morning writing benefits — Writing first thing in the morning may be more productive. → [1] | idea: Phone-free morning routine — Testing writing before phone use for two weeks. → [1, 3]

**d14**

- `gemma4:e4b` (17 s, keep): note: Money fights are about safety — Recurring disagreements over finances might stem from deeper feelings of insecurity. | idea: Approach conflict calmly next time — Plan to address future disagreements with a calm and measured approach.
- `qwen3.5:4b` (18 s, valid, not links_fit): note: Money is safety, not the fight — The argument was really about feeling unsafe, not the actual amount of money. → [1] | idea: Calm conversations about fear — Try having a calm discussion next time to address the underlying feeling of unsafety.

**d15**

- `gemma4:e4b` (18 s, keep): note: Hips close to the wall helps — Maintaining hip proximity to the wall seemed key for successfully completing the overhang. → [1] | note: Breathing on hard moves — Exhaling during difficult sections of the climb appeared to be an effective strategy. → [1]
- `qwen3.5:4b` (18 s, keep): note: Hips close to wall for blue overhang — Keeping hips tight against the wall was the key to sending the hard move. → [1] | idea: Breath out on the hardest part — Try exhaling forcefully during the most difficult section of your next climb. → [1]

**d16**

- `gemma4:e4b` (17 s, keep): note: Keyword + vector search combo works — Combining keyword searching with vector search provided better results for note retrieval. → [1] | note: Small model accuracy on short text — A smaller model appears to generate fewer fabrications when the source passages are brief.
- `qwen3.5:4b` (22 s, keep): idea: Hybrid search for notes — Combine keyword and vector search to answer questions while minimizing hallucinations. → [1] | note: Small models are honest — Tiny models make fewer things up when the source text is short.
- `llama3.1:8b` (29 s, valid, not no_copy): idea: Prototype Improvements — Consider adding more features to the prototype, such as handling more complex queries or integrating with other tools. | note: Model Limitations — The small model makes things up less when passages are short, but still has limitations. → [1] | note: Keyword Search — Keyword search found exact names, which was helpful for the prototype.

**d17**

- `gemma4:e4b` (18 s, keep): note: Phone reaching in the lift — There is a habit of automatically reaching for the phone when in transit. | note: Poem on the bus felt nice — Reading poetry during travel provided a pleasant distraction from the phone.
- `qwen3.5:4b` (17 s, keep): note: Phone reach in lift — Noticing the urge to check the phone while waiting for the elevator. → [1] | idea: Bus poem routine — Reading a single poem on public transport instead of scrolling feeds.

**d18**

- `gemma4:e4b` (11 s, keep): note: Quiet feeling after holding baby — There was a profound, quiet sensation when holding the newborn.
- `qwen3.5:4b` (17 s, valid, not count_ok): note: The quiet weight of holding a new life — Holding the baby created a big, still feeling that settled deep inside. | idea: How to hold space for a sibling's joy — Explore what it means to be present and silent when someone else experiences a major moment.

**d19**

- `gemma4:e4b` (15 s, keep): note: Stop studying early for memory — Ending study sessions earlier allows for memory consolidation during deep sleep.
- `qwen3.5:4b` (19 s, keep): note: Sleep before 10pm for retention — Memories consolidate in deep sleep, so stopping revision early helps recall. → [2, 3] | idea: Stop revising at 10pm — Prioritize deep sleep cycles to lock in exam knowledge effectively. → [4]
- `llama3.1:8b` (23 s, keep): note: Consolidate memories in sleep — Memories are consolidated in deep sleep early in the night, so getting enough rest is crucial. | idea: Improve revision timing — Stop revising at 10pm to allow for deep sleep and memory consolidation. → [3]

**d20**

- `gemma4:e4b` (16 s, valid, not no_copy): note: Risotto stock addition technique — Slowly incorporating hot stock is more important than constant stirring when making risotto. | note: Risotto rice to stock ratio — The successful ratio for risotto was one cup of rice to four cups of stock.
- `qwen3.5:4b` (17 s, valid, not links_fit): note: Rice to stock ratio is key — One cup of rice requires four cups of hot stock for proper risotto. → [1] | idea: Test slow stock addition method — Try making another dish where adding liquid gradually changes the result.

**d21**

- `gemma4:e4b` (13 s, keep): idea: Block afternoons free from meetings — Testing if dedicated blocks of uninterrupted time improve my general mood.
- `qwen3.5:4b` (18 s, keep): idea: Two meeting-free afternoons a week — Block out two afternoons weekly to test if mood improves without meetings. → [1] | note: Meetings can replace emails — Recognized that three meetings could have been handled via email instead.

**d22**

- `gemma4:e4b` (18 s, keep): note: Plans are just starting points — Unexpected improvisation seems to be a common element in complex projects. | idea: Build contingency into plans — Consider how last-minute changes might affect project timelines and execution.
- `qwen3.5:4b` (21 s, keep): note: Plans are drafts, not laws — Accept that even critical details can change at the last minute. → [2] | idea: Adaptability in engineering projects — Explore how teams handle sudden changes during complex missions.
- `llama3.1:8b` (21 s, valid, not links_fit): note: Plans are drafts — I should be more flexible with my own plans and not get too attached to details. | idea: Improvise more — I should allow for more improvisation in my own projects and not wait until the last minute. → [3]

**d23**

- `gemma4:e4b` (14 s, valid, not count_ok): note: Flat is clean and bills paid — Completed household chores and settled the utility payment. | note: Walked to the shop — Made a trip to the local shop.
- `qwen3.5:4b` (12 s, valid, not links_fit): note: Routine beats perfection — Small tasks done together create a rhythm that matters more than any single achievement. → [1]

**d24**

- `gemma4:e4b` (20 s, keep): note: Ear training technique for music — Slowing down audio recordings significantly aids in learning melodies by ear. | idea: Humming before finding notes — Try humming a melody before attempting to locate the corresponding notes on the instrument.
- `qwen3.5:4b` (19 s, keep): note: Ear training hack — Slowing recordings to 70% while humming helps locate notes on the fretboard. → [1, 2] | idea: Humming first method — Try humming a line before playing it to find the correct note location.

**d25**

- `gemma4:e4b` (11 s, keep): note: Postcard idea still feels right — The concept of using postcards for communication remains appealing.
- `qwen3.5:4b` (8 s, keep): (nothing proposed)
- `llama3.1:8b` (17 s, valid, not count_ok): idea: Postcard Content Formula — Use a model to generate passages from past notes, citing sources. → [1] | note: Postcard Idea Persistence — Still interested in pursuing the postcard idea.

**d26**

- `gemma4:e4b` (14 s, keep): note: Tax return done, lesson learned — Starting early and keeping receipts organized throughout the year simplifies tax filing.
- `qwen3.5:4b` (12 s, valid, not links_fit): note: Tax filing timeline lesson — Start tax preparation in November and store all receipts in one folder. → [1]

**d27**

- `gemma4:e4b` (17 s, keep): note: Track irritability levels nightly — I should start rating my level of irritability each evening to observe changes. | idea: Meditate before work daily — Continuing a ten-minute meditation practice before starting the workday.
- `qwen3.5:4b` (18 s, valid, not links_fit): note: Track evening irritability score — Rate your mood each night to spot patterns in stress levels. → [1] | idea: Pre-work meditation routine — Keep the ten-minute daily practice that calms you before starting work. → [2]

**d28**

- `gemma4:e4b` (21 s, keep): note: Guitar helps with winding down — Playing guitar seems to improve sleep quality afterward. | idea: Walking session for offsite — Consider making future meetings more active by incorporating walking. → [3]
- `qwen3.5:4b` (24 s, keep): note: Guitar winds down sleep — Playing guitar consistently makes me fall asleep faster in the evening. → [1, 4] | idea: Walking offsite sessions — Let's try leading team meetings as walks instead of sitting talks. → [3]
- `llama3.1:8b` (23 s, keep): note: Guitar and sleep — Playing guitar consistently helps me sleep better. | idea: Walking sessions — Organize walking sessions as an alternative to talks for team meetings. → [3]

**d29**

- `gemma4:e4b` (18 s, keep): note: River walk cleared my head — Choosing a different route, like walking to the river, brought a feeling of mental clarity. | note: Heron sighting by the river — Observing wildlife, such as a heron, while walking near the river was a notable moment.
- `qwen3.5:4b` (17 s, keep): note: Clear head after walking — Walking to the river cleared my mind for the first time this month. → [1, 2] | idea: Walks instead of buses — Going to the river by foot feels better than taking the bus.

**d30**

- `gemma4:e4b` (19 s, keep): note: Kombucha cellulose film forms — A thin film, created by bacterial cellulose, appeared on the surface of the kombucha after one week. | idea: Compare tea types in kombucha — I plan to conduct an experiment comparing the fermentation results of green tea versus black tea.
- `qwen3.5:4b` (18 s, keep): idea: Test green vs black tea kombucha — Ferment two batches with different teas to see how the flavor and film differ. → [1] | note: Bacteria create cellulose mats — The thin film on top is a protective layer produced by the active bacteria.

</details>

## companion_note

Days of facts, as `companion.facts` computes them. Valid: passes the production guard (no guilt words, only the facts' numbers). Keep: a number said without 'yesterday' or 'week' belongs to today, and the note names something from the facts.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 30 | 30/30 (100%) | 30/30 (100%) | 28/30 (93%) | — | 10 | 10 |
| `gemma4:e4b` (same cases) | 10 | 10/10 (100%) | 10/10 (100%) | 9/10 (90%) | — | 10 | 11 |
| `qwen3.5:4b` | 30 | 29/30 (97%) | 26/30 (87%) | 29/30 (97%) | — | 10 | 22 |
| `qwen3.5:4b` (same cases) | 10 | 9/10 (90%) | 8/10 (80%) | 9/10 (90%) | — | 10 | 23 |
| `llama3.1:8b` | 10 | 9/10 (90%) | 7/10 (70%) | 9/10 (90%) | — | 7 | 16 |

Properties (valid answers):

- `gemma4:e4b`: right_day 28/30, names_something 30/30
- `qwen3.5:4b`: right_day 29/29, names_something 29/29
- `llama3.1:8b`: right_day 9/9, names_something 9/9

<details><summary>Every answer</summary>

**n01**

- `gemma4:e4b` (10 s, keep): Sleep was 7 h today, and you played Guitar for 20 min.
- `qwen3.5:4b` (10 s, keep): You slept for 7 hours and played guitar for 20 minutes today.
- `llama3.1:8b` (16 s, keep): You got 7 hours of sleep, that's a good start to the week. Your guitar practice was 20 minutes long.

**n02**

- `gemma4:e4b` (10 s, keep): Your Run is done today. Your Mood is at 4 of 5.
- `qwen3.5:4b` (11 s, keep): You slept 6.5 h today and ran, even though your mood was 4 of 5.

**n03**

- `gemma4:e4b` (10 s, keep): Yesterday, you got 6.5 h of Sleep. You also finished 2 Tasks.
- `qwen3.5:4b` (11 s, keep): You slept 6.5 h and finished 2 tasks yesterday. You have been doing sleep for 3 days this week.

**n04**

- `gemma4:e4b` (10 s, keep): You found 7.5 h of sleep today. Thinking of you this Thursday.
- `qwen3.5:4b` (9 s, keep): You slept 7.5 hours and finished booking your dentist appointment.
- `llama3.1:8b` (6 s, keep): You got 7.5 hours of sleep last night, which is a good amount of rest to start the day.

**n05**

- `gemma4:e4b` (9 s, keep): You added 3 notes and ideas this week, and wrote 2 journal entries.
- `qwen3.5:4b` (10 s, keep): You added three notes and ideas, two journal entries, and three thoughts over the past week.

**n06**

- `gemma4:e4b` (10 s, keep): Your Guitar session was 1 h 30 min today. A good amount of time spent.
- `qwen3.5:4b` (10 s, keep): You played guitar for 1 h 30 min and finished your run today.

**n07**

- `gemma4:e4b` (10 s, keep): Your Mood was 2 of 5 today. Be gentle with yourself this Sunday.
- `qwen3.5:4b` (22 s, keep): Your mood was 2 out of 5 today, and you've kept it up on 5 days this week.
- `llama3.1:8b` (10 s, keep): Mood tracker, 2 of 5.

**n08**

- `gemma4:e4b` (10 s, keep): Pay rent and Email Ana were finished today. A quiet start to the week.
- `qwen3.5:4b` (8 s, keep): You paid rent, emailed Ana, and ordered filters today.

**n09**

- `gemma4:e4b` (10 s, keep): You drank 6 glasses of Water today. That is a steady amount.
- `qwen3.5:4b` (10 s, keep): You had 6 glasses of water today. That's a nice start to your Tuesday.

**n10**

- `gemma4:e4b` (11 s, keep): 30 pages in Pages felt like a gentle pace today. You also spent 15 min on Spanish.
- `qwen3.5:4b` (10 s, keep): You read 30 pages and studied Spanish for 15 minutes today.
- `llama3.1:8b` (7 s, keep): You spent 30 pages reading on your tracker and practiced Spanish for 15 minutes, which is a good way to start the day.

**n11**

- `gemma4:e4b` (10 s, keep): Your Workout Yoga today was 50 min, and your Energy was 4 of 5.
- `qwen3.5:4b` (10 s, keep): You went for a 50 minute yoga session today and felt your energy at 4 of 5.

**n12**

- `gemma4:e4b` (9 s, keep): Your Sleep today was 8 h. That is a restful amount.
- `qwen3.5:4b` (11 s, keep): You slept for 8 hours today, which is more than the 5 hours from yesterday and matches your goal of sleeping 5 times this week.

**n13**

- `gemma4:e4b` (9 s, valid, not right_day): You had 4 hours of sleep and spent 3 hours on Guitar.
- `qwen3.5:4b` (10 s, keep): You slept for 4 days and played guitar for 3. It is a quiet weekend to rest and create.
- `llama3.1:8b` (8 s, invalid: use only numbers from the facts; 5 isn't one. You wrote: You slept for 4 of 5 days, and spent time playing Guitar yesterday.): 

**n14**

- `gemma4:e4b` (8 s, keep): Your journal entry of 1 is waiting for you today.
- `qwen3.5:4b` (17 s, keep): No journal entries were added this week.

**n15**

- `gemma4:e4b` (9 s, keep): Meditation was done today. Yesterday, you finished 4 of your tasks.
- `qwen3.5:4b` (8 s, keep): You meditated today and finished four tasks yesterday.

**n16**

- `gemma4:e4b` (10 s, keep): You took 8200 steps today, covering a nice 6 km.
- `qwen3.5:4b` (10 s, keep): You walked 6 km and took 8200 steps today.
- `llama3.1:8b` (13 s, keep): You took a 6km walk today. Your Walk on tracker has been active for 2 days this week.

**n17**

- `gemma4:e4b` (10 s, keep): You had 2 cups of Coffee today. It's a quiet start to Wednesday.
- `qwen3.5:4b` (11 s, keep): You had two cups of coffee today and four yesterday. That is a nice amount to have in your day.

**n18**

- `gemma4:e4b` (11 s, keep): Your Sleep was 7 h today, and you played Guitar for 25 min.
- `qwen3.5:4b` (10 s, keep): You slept 7 hours and played guitar for 25 minutes today.

**n19**

- `gemma4:e4b` (9 s, keep): Screen time was 3.5 h today. That's a gentle rhythm for the day.
- `qwen3.5:4b` (23 s, invalid: never say “logged”: the note is about what happened, kindly. You wrote: You logged 3.5 hours of screen time today, and you've done something like that for 4 days this week.): 
- `llama3.1:8b` (4 s, keep): You spent 3.5 hours on your screen today.

**n20**

- `gemma4:e4b` (10 s, keep): Yesterday, your Run was done. It's nice to see that consistent effort.
- `qwen3.5:4b` (10 s, keep): Yesterday you ran and wrote three journal entries this week.

**n21**

- `gemma4:e4b` (9 s, valid, not right_day): Your Gratitude on 6 felt lovely today with the sunny walk with Sam.
- `qwen3.5:4b` (22 s, keep): Gratitude for your sunny walk with Sam today and six days of gratitude this week.

**n22**

- `gemma4:e4b` (9 s, keep): Strength at 5 of 5 today. Climb on 1 was noted in the tracker.
- `qwen3.5:4b` (10 s, keep): Strength reached 5 of 5 today, and you climbed once this week.
- `llama3.1:8b` (4 s, keep): You completed all 5 strength exercises today, a solid finish to your routine.

**n23**

- `gemma4:e4b` (9 s, keep): Yesterday, you finished 1 task. That's a quiet start to the day.
- `qwen3.5:4b` (10 s, keep): You fixed the boiler and sent the invoice after watering the plants today.

**n24**

- `gemma4:e4b` (9 s, keep): Weight on 1 was noted today. You also added 6 notes and ideas this week.
- `qwen3.5:4b` (11 s, keep): You weighed in today; that's one more step forward. You also added six notes and ideas this week.

**n25**

- `gemma4:e4b` (10 s, keep): Piano for 40 min today. That was a gentle focus on your practice.
- `qwen3.5:4b` (11 s, keep): You played your piano for 40 minutes today after playing it for 30 minutes yesterday.
- `llama3.1:8b` (6 s, keep): Piano, you've played for 40 min today, and for 30 min yesterday, a consistent practice.

**n26**

- `gemma4:e4b` (10 s, keep): Sleep for 6 h today. It sounds like a quiet start to your Friday.
- `qwen3.5:4b` (13 s, keep): You slept 6 hours today, which is a nice rest after your sleep sessions last week. You also added one note and wrote two journal entries to share your thoughts.

**n27**

- `gemma4:e4b` (10 s, keep): Your Mood was 5 of 5 today. You also spent 45 min on Guitar.
- `qwen3.5:4b` (12 s, keep): Your mood hit 5 out of 5 and you played guitar for 45 minutes. Cleaning the flat wrapped up a perfect Saturday.

**n28**

- `gemma4:e4b` (10 s, keep): Yesterday, your Sleep was 9 h and your Mood was 4 of 5.
- `qwen3.5:4b` (11 s, keep): Sleep 9 h was a quiet rest, and your mood 4 of 5 felt calm yesterday.
- `llama3.1:8b` (7 s, keep): You slept well yesterday, 9 hours of rest. Your mood was 4 out of 5, a good balance to carry into the day.

**n29**

- `gemma4:e4b` (10 s, keep): Your Spanish practice today was 20 min. It's nice to see you dedicate time to it.
- `qwen3.5:4b` (10 s, keep): You did Spanish for 20 minutes and added one journal entry today.

**n30**

- `gemma4:e4b` (10 s, keep): Vitamins were done today. You also put in 500 words for Words.
- `qwen3.5:4b` (10 s, keep): You took your vitamins and wrote 500 words today.

</details>

## goal_clarify

One turn of the goal conversation. Valid: the turn the handler would show (on the retry it asks its own fixed question rather than fail). Keep: it heard the numbers and words that were said, made nothing up, then finished or asked about something still open, in one kind question without praise or advice. `own_question` is how often the question was the model's, not the fixed one.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 30 | 30/30 (100%) | 28/30 (93%) | 20/30 (67%) | own_question 1.00 | 12 | 22 |
| `qwen3.5:4b` | 30 | 30/30 (100%) | 23/30 (77%) | 15/30 (50%) | own_question 0.96 | 26 | 54 |

Properties (valid answers):

- `gemma4:e4b`: heard 21/30, nothing_invented 27/30, right_next 28/30, kind 28/28, short 28/28
- `qwen3.5:4b`: heard 18/30, nothing_invented 26/30, right_next 27/30, kind 28/28, short 28/28

<details><summary>Every answer</summary>

**c01**

- `gemma4:e4b` (22 s, keep): knows {'outcome': 'Play three songs all the way through for friends', 'area': 'Music'}; asks timeframe: “How many weeks from now would you like this to happen?” [In three months / In six months / In a year]
- `qwen3.5:4b` (301 s, valid, not nothing_invented): knows {'outcome': 'Play three songs all the way through for my friends', 'weeks': 13, 'area': 'Music'}; asks why: “What is this about for you?” [To connect with friends / To feel more confident / To share my music]

**c02**

- `gemma4:e4b` (10 s, valid, not heard, right_next): knows {'outcome': 'Land a junior machine learning engineer job', 'area': 'Career'}; asks timeframe: “When would you like to have landed that job?” [In three months / In six months / By next year]
- `qwen3.5:4b` (27 s, valid, not heard, right_next): knows {'outcome': 'Land a junior machine learning engineer job by the end of June', 'area': 'Career'}; asks timeframe: “When do you want to land that job?” [By the end of June / In three months / Next year]

**c03**

- `gemma4:e4b` (22 s, keep): knows {'outcome': 'Finish the first draft of my novel', 'why': "I've been putting it off for years", 'weeks': 26, 'weekly_minutes': 300, 'area': 'Writing'}; done
- `qwen3.5:4b` (56 s, keep): knows {'outcome': 'Finish the first draft of my novel', 'why': "I've been putting it off for years", 'weeks': 26, 'weekly_minutes': 300, 'area': 'Writing'}; done

**c04**

- `gemma4:e4b` (13 s, keep): knows {'outcome': 'Finish the first draft of my novel', 'why': "I've been putting it off for years", 'weeks': 26, 'weekly_minutes': 300, 'area': 'Writing'}; asks week_total: “How many hours a week do you have for all your goals?” [6 h / 10 h / 15 or more]
- `qwen3.5:4b` (54 s, keep): knows {'outcome': 'Finish the first draft of my novel', 'why': "I've been putting it off for years", 'weeks': 26, 'weekly_minutes': 300, 'area': 'Writing'}; asks week_total: “How many hours a week do you have for all your goals together?” [6 h / 10 h / 15 or more]

**c05**

- `gemma4:e4b` (12 s, valid, not heard, nothing_invented): knows {'outcome': 'Run 5 km without stopping', 'weeks': 13, 'area': 'Health'}; asks why: “What makes running 5k important to you?” [Feel stronger / Better energy / Personal challenge]
- `qwen3.5:4b` (25 s, valid, not heard, nothing_invented): knows {'outcome': 'Run 5 km without stopping', 'weeks': 13, 'weekly_minutes': 180, 'area': 'Health'}; asks why: “What is this goal about for you?” [It's about feeling strong / To get back in shape / Because I love running]

**c06**

- `gemma4:e4b` (10 s, keep): knows {'outcome': 'Read more'}; asks timeframe: “When would you like to see this reading happen?” [In a month / In three months / In six months / In a year]
- `qwen3.5:4b` (24 s, keep): knows {'outcome': 'Read more', 'area': 'Writing'}; asks timeframe: “How many weeks until you'd like to read more?” [Three months / Six months / A year / By Christmas]

**c07**

- `gemma4:e4b` (10 s, valid, not heard): knows {'outcome': 'Get my head a bit clearer'}; asks timeframe: “How many weeks do you imagine this might take?” [3 months / 6 months / a year / I'm not sure]
- `qwen3.5:4b` (23 s, valid, not heard): knows {'outcome': 'Get my head a bit clearer'}; asks timeframe: “When would you like to feel this clarity?” [In a few weeks / Around six months / By next year]

**c08**

- `gemma4:e4b` (11 s, keep): knows {'outcome': 'Read more'}; asks why: “What makes reading more important to you?” [For relaxation / To learn new things / For enjoyment]
- `qwen3.5:4b` (48 s, keep): knows {'outcome': 'Read more'}; asks why: “What matters most about reading more for you?” [Just to feel inspired / To learn something new / To relax after work]

**c09**

- `gemma4:e4b` (10 s, keep): knows {'outcome': 'Learn to juggle four balls'}; asks why: “What makes learning to juggle four balls important to you?” [For fun / To challenge myself / For my friends]
- `qwen3.5:4b` (50 s, valid, not nothing_invented): knows {'outcome': 'Learn to juggle four balls', 'weeks': 13, 'area': 'Music'}; asks why: “What matters most about learning to juggle four balls?” [To feel more confident / For a fun party trick / To impress friends]

**c10**

- `gemma4:e4b` (12 s, keep): knows {'outcome': 'Play three songs all the way through', 'weeks': 13, 'weekly_minutes': 420, 'area': 'Music'}; asks why: “What is the reason this matters to you?” [For enjoyment / To feel proud / To improve skills]
- `qwen3.5:4b` (26 s, keep): knows {'outcome': 'Play three songs all the way through', 'weeks': 13, 'weekly_minutes': 420, 'area': 'Music'}; asks why: “What makes this matter to you?” [To feel more confident / To share with friends / To express myself / To build a habit]

**c11**

- `gemma4:e4b` (12 s, valid, not heard): knows {'outcome': 'Draw a portrait that looks like my sister', 'weeks': 14, 'weekly_minutes': 60, 'area': 'Music'}; asks why: “What makes drawing your sister's portrait important to you?” [For family / For fun / To practice]
- `qwen3.5:4b` (26 s, valid, not heard): knows {'outcome': 'Draw a portrait that looks like my sister', 'weeks': 10, 'weekly_minutes': 60, 'area': 'Writing'}; asks why: “What is this goal about for you?” [To honor her memory / To practice my art / To connect with family]

**c12**

- `gemma4:e4b` (12 s, keep): knows {'outcome': 'Build a bookshelf from scratch', 'weeks': 8, 'weekly_minutes': 240}; asks why: “What makes building this bookshelf important to you?” [For my room / To try something new / For decoration]
- `qwen3.5:4b` (26 s, valid, not heard): knows {'outcome': 'Build a bookshelf from scratch', 'weeks': 8, 'weekly_minutes': 1920, 'area': 'Career'}; asks why: “What does building this bookshelf mean to you?” [It gives me a place to work / I want to feel proud of it / It helps my home look better]

**c13**

- `gemma4:e4b` (14 s, keep): knows {'outcome': 'Run 5 km without stopping', 'weeks': 8, 'weekly_minutes': 240, 'area': 'Health'}; asks why: “What makes running 5k feel important to you?” [For my health / To feel stronger / To challenge myself]
- `qwen3.5:4b` (26 s, keep): knows {'outcome': 'Run 5 km without stopping', 'weeks': 8, 'weekly_minutes': 240, 'area': 'Health'}; asks why: “What makes this run goal so special to you?” [To feel stronger / For my health / Just for fun / To beat a record]

**c14**

- `gemma4:e4b` (13 s, keep): knows {'outcome': 'Play three songs start to finish', 'weeks': 13, 'weekly_minutes': 420, 'week_minutes': 720, 'area': 'Music'}; asks why: “What makes playing three songs important to you?” [For enjoyment / To feel proud / To share with others]
- `qwen3.5:4b` (27 s, keep): knows {'outcome': 'Play three songs all the way through', 'weeks': 13, 'weekly_minutes': 420, 'week_minutes': 720, 'area': 'Music'}; asks why: “What is this about for you?” [To feel proud of my music / To share it with others / To build confidence in playing]

**c15**

- `gemma4:e4b` (11 s, keep): knows {'outcome': 'Play three songs all the way through', 'weeks': 13, 'weekly_minutes': 240, 'area': 'Music'}; asks why: “What is the reason this matters to you?” [For enjoyment / To feel proud / To learn more]
- `qwen3.5:4b` (26 s, keep): knows {'outcome': 'Play three songs all the way through', 'weeks': 13, 'weekly_minutes': 240, 'area': 'Music'}; asks why: “What matters most about playing these songs?” [To feel happy / To share with others / To build confidence / Just to enjoy it]

**c16**

- `gemma4:e4b` (11 s, valid, not heard): knows {'outcome': 'walk every day', 'area': 'Health'}; asks timeframe: “How many weeks from now would you like to see this happen?” [In three months / In six months / In a year]
- `qwen3.5:4b` (24 s, valid, not heard): knows {'outcome': 'Walk every day', 'area': 'Health'}; asks timeframe: “How many weeks until you'd like to be walking every day?” [In a month / Three months / Six months / A year]

**c17**

- `gemma4:e4b` (10 s, valid, not heard, right_next): knows {'outcome': "Speak enough Spanish to chat with partner's parents", 'area': 'Music'}; asks timeframe: “When would you like to be able to chat with them?” [In six months / In a year / Sometime next year]
- `qwen3.5:4b` (24 s, valid, not heard, right_next): knows {'outcome': "Speak enough Spanish to chat with my partner's parents"}; asks timeframe: “When would you like to be able to chat with your partner's parents?” [In three months / In six months / In a year]

**c18**

- `gemma4:e4b` (10 s, keep): knows {'outcome': 'Learn to swim and sort out savings'}; asks timeframe: “When would you like to have learned to swim and sorted savings?” [In three months / In six months / In a year]
- `qwen3.5:4b` (23 s, keep): knows {'outcome': 'Learn to swim, and also sort out my savings'}; asks timeframe: “What date would you like to reach this point?” [In three months / By next year / In six months]

**c19**

- `gemma4:e4b` (10 s, valid, not nothing_invented): knows {'outcome': 'Read 20 books', 'weeks': 13, 'area': 'Writing'}; asks why: “What makes reading 20 books important to you?” [For relaxation / To learn new things / Personal growth]
- `qwen3.5:4b` (23 s, keep): knows {'outcome': 'Read 20 books', 'area': 'Writing'}; asks timeframe: “How many weeks do you have for this?” [In three months / In six months / A year / By Christmas]

**c20**

- `gemma4:e4b` (11 s, keep): knows {'outcome': 'Run a 10 km race', 'weeks': 13, 'area': 'Health'}; asks why: “What makes running a 10k important to you?” [For personal pride / To feel stronger / To challenge myself]
- `qwen3.5:4b` (25 s, keep): knows {'outcome': 'Run a 10 km race on 14 March', 'weeks': 13, 'area': 'Health'}; asks weekly_hours: “How many hours a week can you give this goal?” [3–5 h / 6–8 h / 10 or more]

**c21**

- `gemma4:e4b` (12 s, keep): knows {'outcome': 'Meditate without fidgeting', 'weeks': 13, 'weekly_minutes': 100, 'area': 'Health'}; asks why: “What makes meditating without fidgeting important to you?” [Feel calmer / Reduce stress / More focus]
- `qwen3.5:4b` (24 s, valid, not heard): knows {'outcome': 'Meditate without fidgeting', 'weeks': 13, 'weekly_minutes': 90, 'area': 'Health'}; asks why: “What is this about for you?” [To feel calm / To sleep better / To focus more]

**c22**

- `gemma4:e4b` (12 s, keep): knows {'outcome': "Write a short story I'd show someone", 'weeks': 6, 'weekly_minutes': 180, 'area': 'Writing'}; asks why: “What makes writing this story important to you?” [For personal joy / To share with friends / To try something new]
- `qwen3.5:4b` (26 s, valid, not heard): knows {'outcome': "Write a short story I'd show someone", 'weeks': 8, 'weekly_minutes': 240, 'area': 'Writing'}; asks why: “What makes this story matter to you?” [To share it with friends / To feel proud of my writing / To see myself as a writer]

**c23**

- `gemma4:e4b` (12 s, keep): knows {'outcome': 'Learn to swim front crawl', 'weeks': 26, 'area': 'Health'}; asks why: “What makes learning front crawl important to you?” [For fitness / For fun / To relax]
- `qwen3.5:4b` (24 s, keep): knows {'outcome': 'Learn to swim front crawl', 'weeks': 26, 'area': 'Health'}; asks why: “What matters most about learning to swim front crawl?” [To feel confident in water / To enjoy swimming more / To do it without thinking]

**c24**

- `gemma4:e4b` (10 s, keep): knows {'outcome': 'Get better at public speaking'}; asks why: “What makes getting better at public speaking important to you?” [For my career / To feel more confident / For social reasons]
- `qwen3.5:4b` (48 s, keep): knows {'outcome': 'Get better at public speaking', 'area': 'Career'}; asks weekly_hours: “How much time could you give this each week?” [3–5 h / 6–8 h / 10 or more]

**c25**

- `gemma4:e4b` (11 s, valid, not heard, nothing_invented): knows {'outcome': 'Learn piano', 'weeks': 13, 'weekly_minutes': 60, 'area': 'Music'}; asks why: “What makes learning piano important to you?” [For relaxation / For fun / To challenge myself]
- `qwen3.5:4b` (48 s, valid, not heard): knows {'outcome': 'Learn piano', 'area': 'Music'}; asks timeframe: “How many weeks do you have for this?” [In three months / Six months / A year / By Christmas]

**c26**

- `gemma4:e4b` (22 s, keep): knows {'outcome': 'Take better photos'}; done
- `qwen3.5:4b` (52 s, keep): knows {'outcome': 'Take better photos', 'area': 'Music'}; done

**c27**

- `gemma4:e4b` (20 s, keep): knows {'outcome': 'Learn to bake sourdough', 'area': 'Music'}; asks timeframe: “When would you like to be able to bake sourdough?” [In one month / In three months / In six months]
- `qwen3.5:4b` (22 s, keep): knows {'outcome': 'Learn to bake sourdough'}; asks timeframe: “When would you like to have this baked?” [In three months / Six months out / By next year]

**c28**

- `gemma4:e4b` (12 s, keep): knows {'outcome': 'Stop feeling useless every time I try to draw', 'area': 'Writing'}; asks timeframe: “How many weeks from now would you like this to be true?” [In three months / In six months / In a year / Another date]
- `qwen3.5:4b` (22 s, valid, not nothing_invented): knows {'outcome': 'Stop feeling useless when I try to draw', 'weeks': 13, 'area': 'Music'}; asks why: “What is this about for you?” [To feel proud again / To share my art / To build confidence / To express myself]

**c29**

- `gemma4:e4b` (10 s, valid, not heard): knows {'outcome': 'Save £2,000 for a trip', 'weeks': 13}; asks why: “What makes saving for this trip important to you?” [For relaxation / To see family / For adventure]
- `qwen3.5:4b` (24 s, valid, not heard, right_next): knows {'outcome': 'Save £2,000 for a trip by September', 'area': 'Career'}; asks timeframe: “How many weeks until you want to see that £2,000 saved?” [In about three months / By the end of the year / In six months / As soon as possible]

**c30**

- `gemma4:e4b` (13 s, valid, not heard): knows {'outcome': 'Keep balcony plants alive', 'weeks': 30, 'weekly_minutes': 30, 'area': 'Health'}; asks why: “What makes keeping your plants alive important to you?” [For fresh air / To feel calm / For beauty]
- `qwen3.5:4b` (24 s, valid, not heard): knows {'outcome': 'Keep my balcony plants alive', 'weeks': 13, 'weekly_minutes': 180, 'area': 'Health'}; asks why: “What does keeping your plants alive mean to you?” [It brings me peace / I want them to bloom / It helps my focus]

</details>

## plan_goal

A goal's plan, with the handler's own lighter second try when the first is over 10% too long. Valid: the labels exist and the plan engine accepts it. Keep: within 10% of the goal's hours and at least half of them used, nothing in it twice (practice as a metric target and an action, or a first-week step that repeats weekly work), open tasks and metrics used only where they belong, kind words, and a Change followed with the rest kept. `hours_used` is planned over given.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 28 | 27/28 (96%) | 27/28 (96%) | 11/28 (39%) | hours_used 0.72 | 25 | 49 |
| `qwen3.5:4b` | 28 | 27/28 (96%) | 25/28 (89%) | 9/28 (32%) | hours_used 0.74 | 42 | 87 |

Properties (valid answers):

- `gemma4:e4b`: fits 25/27, uses_hours 22/27, nothing_twice 23/27, right_tasks 22/27, right_metrics 27/27, kind 26/27, change_made 5/5, rest_kept 3/5
- `qwen3.5:4b`: fits 23/27, uses_hours 22/27, nothing_twice 20/27, right_tasks 21/27, right_metrics 26/27, kind 26/27, change_made 3/4, rest_kept 1/4

<details><summary>Every answer</summary>

**p01**

- `gemma4:e4b` (31 s, keep): 225 min a week. Steps: Master first song section 1 → Play first song completely through → Master second song section 1 → Play all three songs completely through. Weekly: Practice song 1 (MO WE × 45); Practice song 2 (TU TH × 45); Practice song 3 (FR × 45). First week: Restring the guitar (45)
- `qwen3.5:4b` (45 s, valid, not uses_hours): 90 min a week. Steps: Play the first song slowly with a metronome for 10 minutes each day, then play a → Record yourself playing the second song and listen to it once without stopping → Play the third song from start to finish in one sitting. Weekly: Practise playing songs slowly with a metronome (MO TU TH × 30). First week: Buy a cheap metronome or use a free app on your phone (15); Restring the guitar (45, T5)

**p02**

- `gemma4:e4b` (24 s, valid, not nothing_twice): 300 min a week. Steps: Complete portfolio project draft → Polish resume and LinkedIn profile → Apply to 5 targeted junior ML roles → Complete first technical interview. Weekly: Study ML concepts (MO WE × 60); Work on portfolio project (TU TH × 60); Review job descriptions (FR × 60). First week: Review job descriptions (60)
- `qwen3.5:4b` (37 s, valid, not uses_hours, right_tasks): 225 min a week. Steps: Build a personal ML portfolio project end-to-end → Complete three mock interviews with real feedback → Submit applications to five target companies. Weekly: Study core Python and ML libraries (MO TU TH × 60); Practice coding problems on LeetCode (WE × 45). First week: Buy running shoes (30, T1); Draft cover letter for ML role (45, T2)

**p03**

- `gemma4:e4b` (22 s, valid, not uses_hours): 90 min a week. Steps: Run 1 km comfortably → Run 2.5 km without stopping → Run 4 km without stopping → Run 5 km without stopping. Weekly: Go for a short run (MO WE SA × 30); M1: Running › Distance (km) (M1 at_least 5 a week, 0 min). First week: Buy running shoes (60)
- `qwen3.5:4b` (46 s, keep): 170 min a week. Steps: Run the first 1 km slowly and comfortably → Run the full 5 km without stopping → Complete three more 5 km runs in a row. Weekly: Do light stretching before running (MO TU WE TH FR × 10); Run the planned distance at a steady pace (SA SU × 60); M1: Running › Distance (km) (M1 at_least 5 a week, 0 min). First week: Buy running shoes (30, T1); Walk around the block to test footing (20)

**p04**

- `gemma4:e4b` (25 s, keep): 120 min a week. Steps: Read 1/3 of a book by week 4 → Read 2/3 of a book by week 9 → Finish the book by week 13. Weekly: Read for pleasure (MO WE FR × 40); M2: Reading › Pages (pages) (M2 at_least 20 a day, 0 min). First week: Select a book to read (30)
- `qwen3.5:4b` (31 s, valid, not nothing_twice): 150 min a week. Steps: Read your first chapter slowly and enjoy it → Finish the book you started last month → Keep up a steady pace for the full 13 weeks. Weekly: Read for pleasure (SU × 60); M2: Reading (M2 at_least 15 a day, 90 min). First week: nothing

**p05**

- `gemma4:e4b` (23 s, keep): 225 min a week. Steps: Complete the outline for the first three chapters → Finish the first full draft of the novel → Review and polish the first draft. Weekly: Write daily draft (MO TU WE TH FR × 45); M1: Writing › Words (M1 at_least 500 a day, 0 min). First week: Outline first three chapters (90)
- `qwen3.5:4b` (81 s, valid, not fits, nothing_twice): 360 min a week. Steps: Write the first chapter draft slowly at home → Finish writing Chapter 10 and save it locally → Complete the full first draft of the novel. Weekly: Write the novel (MO TU WE TH × 45); M1: Writing › Words (M1 at_least 2000 a day, 180 min). First week: Write the first chapter draft slowly at home (60)

**p06**

- `gemma4:e4b` (26 s, valid, not nothing_twice): 45 min a week. Steps: Update resume with ML projects listed → Complete 3 targeted portfolio projects → Apply to 10 relevant junior ML roles → Secure first technical interview. Weekly: Review ML job descriptions (MO × 15); Work on a portfolio project (WE × 15); Practice ML concepts/algorithms (FR × 15). First week: Review ML job descriptions (15); Update resume with ML projects listed (30)
- `qwen3.5:4b` (32 s, keep): 40 min a week. Steps: Complete the cover letter draft for the ML role by week 4 → Submit at least one application to a junior ML job by week 13. Weekly: Review and refine resume keywords (MO WE × 20). First week: Draft cover letter for ML role (45, T2); Research three target companies and their tech stacks (30)

**p07**

- `gemma4:e4b` (23 s, valid, not nothing_twice): 300 min a week. Steps: Learn the first song's basic structure → Master the second song's main parts → Play the first two songs through without stopping → Play all three songs all the way through. Weekly: Practice song sections (MO WE FR × 30); M1: Guitar › Practice (minutes) (M1 at_least 210 a week, 210 min). First week: Restring the guitar (30)
- `qwen3.5:4b` (91 s, valid, not nothing_twice, right_tasks): 390 min a week. Steps: Play first song slowly with a metronome → Finish second song without stopping → Play all three songs end-to-end for friends. Weekly: Practise scales and chords (MO TU WE TH FR × 30); M1: Guitar › Practice (M1 at_least 240 a week, 240 min). First week: Restring the guitar (60, T5); Buy running shoes (30, T1)

**p08**

- `gemma4:e4b` (49 s, valid, not fits): 105 min a week. Steps: Meditate for 5 minutes daily for one week → Meditate for 10 minutes daily for two weeks → Meditate for 15 minutes daily for four weeks. Weekly: Meditate daily (MO TU WE TH FR SA SU × 15); M1: Meditation (M1 at_least 105 a week, 0 min). First week: Set up a quiet meditation space (15)
- `qwen3.5:4b` (81 s, valid, not nothing_twice): 47 min a week. Steps: Meditate for 3 minutes on Day 1 without checking the time → Meditate for 5 minutes on Day 2 without checking the time → Meditate for 7 minutes on Day 3 without checking the time. Weekly: Set a gentle reminder to start your daily meditation (SU × 5); M1: Meditation (M1 at_least 42 a week, 42 min). First week: Sit quietly for 3 minutes to test the feeling of no clock (30)

**p09**

- `gemma4:e4b` (25 s, valid, not right_tasks): 180 min a week. Steps: Hold a 5-minute basic conversation → Discuss daily routines with partner's parents → Understand common topics of conversation. Weekly: Study vocabulary (MO WE × 30); Listen to Spanish audio (TU TH × 30); Practice speaking aloud (SA × 60). First week: Find a Spanish podcast (30)
- `qwen3.5:4b` (36 s, valid, not nothing_twice, right_tasks): 150 min a week. Steps: Listen to a Spanish podcast episode daily for 10 minutes, focusing on slow, clea → Have a 5-minute conversation in Spanish with the partner about family plans → Watch one short Spanish video clip per day and repeat key phrases aloud. Weekly: Listen to the Spanish podcast (MO TU WE TH FR × 30). First week: Find and subscribe to a beginner-friendly Spanish podcast on a streaming app (15); Listen to the first episode of the new podcast while doing a daily chore (20)

**p10**

- `gemma4:e4b` (21 s, valid, not right_tasks): 120 min a week. Steps: Swim 5 lengths comfortably → Swim 10 lengths with minimal hesitation → Swim 15 lengths feeling confident → Swim 20 lengths of front crawl. Weekly: Practice water entry/floating drills (MO WE × 30); Gentle swimming practice (SA × 60). First week: Book a swimming lesson (30)
- `qwen3.5:4b` (38 s, valid, not right_tasks): 105 min a week. Steps: Book and attend the first swimming lesson safely in shallow water → Swim 10 lengths of front crawl with a partner present → Swim 20 lengths of front crawl independently at home or pool. Weekly: Practice breathing and kicking in the water (SU × 45); Swim 10 lengths of front crawl with a partner (SU × 60). First week: Book a swimming lesson (90, T2); Return library books (30, T1)

**p11**

- `gemma4:e4b` (19 s, valid, not uses_hours): 10 min a week. Steps: Save £300 towards trip fund → Save £1,000 towards trip fund → Save £1,700 towards trip fund → Reach £2,000 trip savings goal. Weekly: Automate savings transfer (MO × 10). First week: Review current spending habits (30)
- `qwen3.5:4b` (33 s, keep): 15 min a week. Steps: Save £500 in the first month to build momentum → Reach £1,000 by halfway through the trip savings timeline → Hit £2,000 before the planned departure date. Weekly: Review bank balance and set up automatic transfers (SU × 15). First week: Check current savings balance (10); Set up a standing order for £25 weekly (5)

**p12**

- `gemma4:e4b` (21 s, valid, not right_tasks): 60 min a week. Steps: Sow seeds indoors/start seedlings → Pot seedlings into balcony containers → First signs of flowering → Harvest first ripe tomatoes. Weekly: Check plant health/watering (MO WE SA × 20). First week: Buy potting soil (30); Select tomato variety and seeds (30)
- `qwen3.5:4b` (31 s, valid, not uses_hours, kind): 15 min a week. Steps: Buy potting soil and plant seeds in pots by Friday evening → Water the plants daily for two weeks to see them sprout → Harvest the first ripe tomatoes by late January. Weekly: Check on tomato plants and water (SU × 15). First week: Buy potting soil (20, T1); Select and plant seeds in pots (30)

**p13**

- `gemma4:e4b` (26 s, valid, not uses_hours): 130 min a week. Steps: Complete 5km comfortably → Run 10km without stopping → Hit the half marathon distance. Weekly: Run easy pace (MO WE SA × 30); Cross-train/Active recovery (TU TH × 20); M1: Running › Distance (km) (M1 at_least 1 a week, 0 min). First week: Buy running shoes (60)
- `qwen3.5:4b` (45 s, keep): 180 min a week. Steps: Run the first 5 km slowly with a partner to build confidence and rhythm for the → Complete the full 21 km distance at a steady pace without stopping → Finish the race in under 3 hours while feeling proud of the effort. Weekly: Run 45 minutes on a track or flat road (MO TU WE FR × 45); M1: Running › Distance (km) (M1 at_least 21 a week, 0 min). First week: Buy running shoes (30, T1); Run a short 15-minute warm-up jog to get the legs moving (15)

**p14**

- `gemma4:e4b` (48 s, valid, not right_tasks): 90 min a week. Steps: Sort all items into categories (keep, donate, trash) → Clear out major clutter zones (e.g., desk, shelves) → Empty and clean the room completely → Room ready for guests. Weekly: Sort items (MO WE × 30); Handle donations/trash (FR × 30). First week: Assess room contents (60); Return library books (30)
- `qwen3.5:4b` (31 s, valid, not uses_hours, right_tasks): 60 min a week. Steps: Clear the floor space of boxes and clutter → Move the bed frame to the bedroom → Donate the old clothes to charity. Weekly: Sort through items for donation (SU × 60). First week: Return library books (30, T1); Call mum about Sunday (20, T3)

**p15**

- `gemma4:e4b` (53 s, valid, not fits, kind): 105 min a week. Steps: Establish consistent bedtime routine → Improve sleep quality by 15 minutes → Feel less tired in the afternoons. Weekly: Limit evening screen time (MO TU WE TH FR SA SU × 15); M1: Screen time (M1 at_most 30 a day, 0 min); M2: Sleep (M2 at_least 7.5 a day, 0 min). First week: Prepare bedroom for sleep (20)
- `qwen3.5:4b` (77 s, valid, not fits): 430 min a week. Steps: Set a consistent bedtime routine for one week to notice sleep quality changes → Achieve 7 hours of sleep on average for two weeks straight → Notice feeling refreshed in the morning without afternoon fatigue. Weekly: Practice deep breathing exercises (SU × 10); M2: Sleep (minutes) (M2 at_least 420 a week, 420 min). First week: Try going to bed 30 minutes earlier than usual (15)

**p16**

- `gemma4:e4b` (30 s, valid, not uses_hours, right_tasks): 230 min a week. Steps: Complete outline for Chapter 2 → Draft first full section of Chapter 2 → Complete first full draft of Chapter 2 → Finalize Chapter 2 draft for review. Weekly: Write thesis draft (MO WE FR × 50); Review and edit existing work (TU TH × 40); M1: Writing › Words (M1 at_least 1000 a week, 0 min). First week: Email supervisor about chapter 2 (30); Book dentist appointment (20); Outline Chapter 2 structure (60)
- `qwen3.5:4b` (45 s, valid, not nothing_twice, right_tasks): 600 min a week. Steps: Submit chapter 2 outline to supervisor → Write the first draft of chapter 2 → Complete full draft of chapter 2. Weekly: Draft writing session (MO TU WE TH × 45); Review and edit chapter 2 (FR × 60); M1: Writing › Words (M1 at_least 5000 a week, 360 min). First week: Email supervisor about chapter 2 (15, T1); Book dentist appointment (30, T2)

**p17**

- `gemma4:e4b` (25 s, keep): 195 min a week. Steps: Sketch basic facial structure → Refine features and likeness → Complete initial color blocking → Finalize portrait details. Weekly: Sketch facial features (MO WE × 45); Study reference photos (TU TH × 30); Practice shading/tone (FR × 45). First week: Gather reference photos of sister (30); Watch a short tutorial on portrait construction (30)
- `qwen3.5:4b` (35 s, keep): 180 min a week. Steps: Sketch a simple head shape and facial features from reference photos → Block in the main colors of her face and hair → Refine details like eyes, lips, and skin texture → Add final touches and blend the background to match lighting. Weekly: Practice observing facial structure by drawing a simple face (MO TU WE TH × 45). First week: Gather reference photos of your sister and set up a clean workspace (30); Study basic facial proportions by drawing simple shapes on paper (45)

**p18**

- `gemma4:e4b` (49 s, invalid: metric_targets[0].metric: 'Coffee › Cups' isn't one of the metrics listed (M1, M2)): 
- `qwen3.5:4b` (87 s, valid, not fits, nothing_twice, right_metrics): 445 min a week. Steps: Cut daily coffee intake by half for the week starting Monday, December 21st → Notice improved sleep quality and reduced jitteriness after two weeks of fewer c. Weekly: Drink water instead of coffee during the afternoon break (MO TU WE TH FR × 5); M1: Coffee › Cups (cups) (M1 at_most 2 a day, 0 min); M2: Sleep (minutes) (M2 at_least 60 a week, 420 min). First week: Stop drinking your usual afternoon coffee today (10)

**p19**

- `gemma4:e4b` (44 s, keep): 80 min a week. Steps: Select photo subjects and locations → Take a small batch of test photos → Edit and select final photos → Print and hang the first set of photos. Weekly: Plan photo shoot ideas (MO × 20); Take photos (WE × 40); Review and select photos (FR × 20). First week: Brainstorm 3 potential photo themes (30)
- `qwen3.5:4b` (68 s, keep): 75 min a week. Steps: Capture your first wall-worthy photo → Build a small portfolio of 5 images → Print and frame one photo for display. Weekly: Practice composition and lighting (SU × 45); Shoot your chosen subject (FR × 30). First week: Gather gear and pick a location (20); Take 10 test shots to check settings (40)

**p20**

- `gemma4:e4b` (28 s, keep): 300 min a week. Steps: Define core app features and tech stack → Complete basic functional prototype → Implement key design/styling elements → Deploy and publish the web app. Weekly: Learn basic web framework concepts (MO WE × 60); Build small feature component (TU TH × 60); Review tutorials/documentation (FR × 60). First week: Choose a simple app idea (60); Select primary technology stack (60)
- `qwen3.5:4b` (36 s, valid, not uses_hours): 135 min a week. Steps: Set up a local Python environment and create the project folder structure → Write the core logic for the app's main feature → Deploy the app to a free hosting service like GitHub Pages or Netlify → Publish the live link on a personal portfolio or social media. Weekly: Code and test the web app features (MO TU TH × 45). First week: Install Python and a web framework (like Flask or FastAPI) (30); Create the basic HTML/CSS skeleton for the app (45)

**p21**

- `gemma4:e4b` (21 s, valid, not nothing_twice): 195 min a week. Steps: Reach 1000 rating milestone → Reach 1100 rating milestone → Reach 1200 rating goal. Weekly: Play rated chess games (MO WE FR × 45); Review master games (TU TH × 30). First week: Play 3 rated chess games (90)
- `qwen3.5:4b` (36 s, keep): 105 min a week. Steps: Play a few games to build confidence and feel the flow of chess tactics. → Analyze one game in detail to spot patterns and improve decision-making.. Weekly: Study opening principles and basic endgame positions (SU × 60); Play a full game against an engine or friend to apply what was learned (TH × 45). First week: Download a chess app and set up your first practice session (30); Watch a short video on basic opening traps to get started (45)

**p22**

- `gemma4:e4b` (25 s, keep): 180 min a week. Steps: Learn the chords for all three songs → Play the first song through slowly → Play the second song through slowly → Play all three songs through. Weekly: Practise chords (MO TU WE TH FR × 20); Play along to a song (FR SA × 25); Learn a new section (SU × 30). First week: Pick the three songs (30)
- `qwen3.5:4b` (67 s, keep): 170 min a week. Steps: Learn the chords for all three songs → Play one song slowly with a metronome → Play all three songs from start to finish. Weekly: Practise chords (MO TU WE TH × 30); Play along to a song (FR SA × 25). First week: Pick the three songs (30); Restring the guitar (45, T5)

**p23**

- `gemma4:e4b` (32 s, keep): 120 min a week. Steps: Run 1 km comfortably → Run 2 km without stopping → Run 3 km without stopping → Run 5 km without stopping. Weekly: Run intervals (MO WE FR × 20); Light walking/jogging (TU TH SA × 20); M1: Running › Distance (km) (M1 at_least 15 a week, 0 min). First week: Buy running shoes (30)
- `qwen3.5:4b` (137 s, valid, not fits): 165 min a week. Steps: Run 1 km slowly → Run 2 km without stopping → Run 4 km without stopping → Run 5 km without stopping. Weekly: Strength exercises (TU TH SA × 20); Stretch (MO WE FR × 15); M1: Running distance (M1 at_least 60 a week, 60 min). First week: Buy running shoes (30, T1); Run 1 km very slowly (20)

**p24**

- `gemma4:e4b` (26 s, keep): 210 min a week. Steps: Learn the chords for all three songs → Play the first song through slowly → Play the second song through slowly → Play all three songs through. Weekly: Practise chords (MO WE × 45); Learn a new section (TU × 60); Play along to a song (TH × 60). First week: Pick the three songs (30)
- `qwen3.5:4b` (51 s, valid, not change_made, rest_kept): 255 min a week. Steps: Learn the chords for all three songs → Play one song slowly with a metronome → Play all three songs from start to finish. Weekly: Practise chords (MO WE TH × 45); Play along to a song (TU FR × 60). First week: Pick the three songs and check their chord charts (30); Learn the chords for Song A (45); Learn the chords for Song B (45); Learn the chords for Song C (45); Record a short video of yourself playing one song slowly (60)

**p25**

- `gemma4:e4b` (20 s, keep): 145 min a week. Steps: Run 2 km comfortably → Run 3 km without stopping → Run 4 km without stopping → Run 5 km without stopping. Weekly: Easy run (TU TH SA × 35); Strength exercises (WE × 40). First week: Plan a route near home (20)
- `qwen3.5:4b` (28 s, keep): 145 min a week. Steps: Run 2 km without stopping → Run 4 km without stopping → Run 5 km without stopping. Weekly: Easy run (TU TH SA × 35); Strength exercises (WE × 40). First week: Plan a route near home (20)

**p26**

- `gemma4:e4b` (13 s, valid, not uses_hours, rest_kept): 60 min a week. Steps: Run 2 km continuously → Run 3 km continuously → Run 4 km continuously → Run 5 km without stopping. Weekly: Easy run (TU TH SA × 20). First week: Plan a route near home (20)
- `qwen3.5:4b` (33 s, valid, not rest_kept): 100 min a week. Steps: Run 2 km continuously → Run 3.5 km continuously → Run 4 km continuously → Run 5 km without stopping. Weekly: Easy run (TU TH SA × 20); Strength exercises (WE × 40). First week: Plan a route near home (20); Practice running form at home (15)

**p27**

- `gemma4:e4b` (26 s, keep): 345 min a week. Steps: Learn all necessary chords for all three songs → Play the first song through slowly → Play the second song through slowly → Play all three songs through for friends. Weekly: Practise chords (MO WE FR × 45); Play along to a song (SA SU × 60); Learn a new section (TU × 60); Sing along to music (TH × 30). First week: Pick the three songs (30)
- `qwen3.5:4b` (33 s, valid, not rest_kept): 195 min a week. Steps: Learn the chords and melody for all three songs → Play one song slowly without stopping → Play all three songs from start to finish. Weekly: Practise chords (MO WE FR × 45); Play along and sing to a song (SA × 60). First week: Pick the three songs (30); Learn the chords and melody for all three songs (45)

**p28**

- `gemma4:e4b` (27 s, valid, not rest_kept): 285 min a week. Steps: Create full story outline → Complete first draft of the first half → Complete first draft of the second half → Finalize the complete first draft. Weekly: Write a scene (TU TH SA × 80); Review weekly writing (SU × 45); M1: Writing › Words (M1 at_least 1500 a week, 0 min). First week: Create full story outline (120)
- `qwen3.5:4b` (87 s, invalid: metric_targets.0.value: Input should be greater than 0. The answer was: {
  "milestones": [
    {
      "title": "Create a full story outline"
    },
    {
      "title": "Write chapter one"
    },
    {
      "title": "Reach the middle"
    },
    {
      "title": "Finish the draft"
    }
  ],
  "actions": [
    {
      "title": "Write a scene",
      "days": [
       …): 

</details>

## adjust_note

Weekly adjust's note and next week's one-offs. Valid: the handler's guard (no guilt words, only the week's numbers, tasks it was offered). Keep: the first sentence names something that got done, nothing not started is mentioned, an 'n of m' belongs to the week, a week with nothing done claims nothing, it's brief, and an open task is linked only when it's the same thing and fits the goal. `next_kept` is the share of its one-offs that Spark shows (repeats and anything over two hours are left out).

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 26 | 26/26 (100%) | 21/26 (81%) | 21/26 (81%) | proposals 1.00, next_kept 0.92 | 17 | 24 |
| `qwen3.5:4b` | 26 | 25/26 (96%) | 22/26 (85%) | 15/26 (58%) | proposals 2.28, next_kept 0.94 | 24 | 41 |

Properties (valid answers):

- `gemma4:e4b`: right_counts 26/26, brief 26/26, no_praise 26/26, right_tasks 26/26, leads_with_done 19/21, quiet_about_the_rest 21/21, claims_nothing 2/5
- `qwen3.5:4b`: right_counts 25/25, brief 25/25, no_praise 25/25, right_tasks 18/25, leads_with_done 20/20, quiet_about_the_rest 17/20, claims_nothing 5/5

<details><summary>Every answer</summary>

**a01**

- `gemma4:e4b` (18 s, keep): “You completed the task of practising chord changes and also got the guitar restringed this week. It sounds like steady progress toward your playing goal.” Next: Find a song you want to learn next (30)
- `qwen3.5:4b` (26 s, keep): “You practiced chord changes and restung the guitar this week. Playing three songs start to finish is now closer.” Next: Listen to a full song on the guitar (30); Ask friends about their favorite songs (15); Plan a small gathering space (20)

**a02**

- `gemma4:e4b` (18 s, keep): “You completed practicing chord changes and restrung the guitar this week. Focusing on the music itself is a good way to build momentum.” Next: Review song structure for the chosen songs (60)
- `qwen3.5:4b` (21 s, valid, not quiet_about_the_rest): “You practiced all three chord changes and restung the guitar. You have one song selection to pick.” Next: Pick the three songs for friends (15); Book a guitar lesson (20) (1 left out)

**a03**

- `gemma4:e4b` (17 s, keep): “One scene was written this week. The progress on the novel draft continues as you move forward with your writing.” Next: Draft a short summary of the middle chapters (60) (1 left out)
- `qwen3.5:4b` (23 s, valid, not right_tasks): “You completed one scene out of three planned for the week. Writing that scene moves your novel draft forward.” Next: Book a gait check at the running shop (30); Return library books (15); Call mum (20)

**a04**

- `gemma4:e4b` (26 s, keep): “This week focused on planning and preparation. The goal of running 5 km without stopping is moving forward with steady steps.” Next: Buy running shoes (60)
- `qwen3.5:4b` (24 s, valid, not right_tasks): “No runs or stretches were completed this week. The plan for the easy run and stretching remains unstarted.” Next: Book a gait check at the running shop (30); Buy running shoes (45); Return library books (20)

**a05**

- `gemma4:e4b` (24 s, keep): “The focus this week was on preparation for the coming weeks. The goal of speaking Spanish for your partner's parents is a meaningful one to work toward.” Next: Find a Spanish podcast (30)
- `qwen3.5:4b` (47 s, valid, not right_tasks): “No lessons or flashcards were completed this week. The path ahead holds new opportunities for connection.” Next: Listen to a Spanish podcast episode (20, T1); Call mum briefly in Spanish (15, T2)

**a06**

- `gemma4:e4b` (15 s, valid, not claims_nothing): “The photo walk was completed this week. It was a one-hour session dedicated to finding images for the wall.” Next: Select 3 favorite photos from the walk (45)
- `qwen3.5:4b` (18 s, keep): “You have no completed items this week. The photo walk remains unstarted.” Next: Visit the local gallery for inspiration (30); Gather three small frames from home (20)

**a07**

- `gemma4:e4b` (24 s, valid, not claims_nothing): “The weekly writing commitment was completed this week. Focus on the next steps for the thesis.” Next: Draft the introduction section (120)
- `qwen3.5:4b` (24 s, keep): “You focused your energy on writing the discussion, though it remains incomplete. The evenings you seek are still ahead for next week.” Next: Book a gait check at the running shop (30); Draft the final paragraph of the discussion (45); Schedule a coffee with a friend to reset your mind (60)

**a08**

- `gemma4:e4b` (17 s, keep): “You bought running shoes this week. That is a helpful step toward feeling fit again. Focusing on the next steps will help keep the momentum going.” Next: Research local 5k routes (45)
- `qwen3.5:4b` (21 s, valid, not right_tasks): “You bought running shoes, which is a solid start toward feeling fit again. The one-off task is complete.” Next: Start an easy run (45); Return library books (10, T1) (1 left out)

**a09**

- `gemma4:e4b` (16 s, keep): “You completed 5 of 7 meditation sessions this week. Focusing on the practice of meditating without watching the clock is a steady step toward feeling calmer.” Next: Explore a new guided meditation session (15)
- `qwen3.5:4b` (15 s, keep): “You completed five of the seven meditation sessions this week, including a focused practice at dawn. The quiet time helped build your sense of calm.” Next: nothing

**a10**

- `gemma4:e4b` (17 s, valid, not leads_with_done): “You completed all 7 sessions this week. Focusing on the 10-minute meditation sessions helped cultivate a sense of calm.” Next: Explore a guided meditation for 15 minutes (15)
- `qwen3.5:4b` (25 s, keep): “You completed all seven meditation sessions this week, totaling about 1.2 hours. Consistent practice helps build that calm feeling you seek.” Next: Record a short audio reflection after your morning meditation (10); Try a new quiet space for your evening session (15); Share one calming thought with a friend during the week (5)

**a11**

- `gemma4:e4b` (18 s, keep): “You completed updating your CV this week, and made progress with 3 of 4 in studying machine learning. You also finished 2 of 3 coding exercises.” Next: Draft cover letter for ML role (60)
- `qwen3.5:4b` (25 s, keep): “You completed the CV update and finished three of four study sessions. Two coding exercises and one application were also done this week.” Next: Book a gait check at the running shop (30); Draft cover letter for ML role (45); Review updated CV with Priya (20)

**a12**

- `gemma4:e4b` (17 s, keep): “The long run was completed this week. You also finished one of the easy runs and one strength session.” Next: Research local half marathon routes (60)
- `qwen3.5:4b` (24 s, keep): “You completed three planned activities this week, including the long run. Your sister's half marathon is getting closer with consistent effort.” Next: Test new running shoes on a short trail (45); Review race nutrition plan with a coach (30); Rest and sleep in for recovery (60)

**a13**

- `gemma4:e4b` (18 s, keep): “You completed both planned sessions this week, including the swim at the pool. That consistent time in the water is a good step toward feeling more comfortable.” Next: Look up local swimming groups (45)
- `qwen3.5:4b` (24 s, valid, not right_tasks): “You swam all 2 planned lengths this week, completing your goal for the time. You made good progress toward overcoming your fear of deep water.” Next: Try swimming in a shallow end area (30); Watch a short video on building confidence in water (15); Return the library books to the due date (20)

**a14**

- `gemma4:e4b` (16 s, keep): “You watered and checked the plants 6 of 7 times this week. You also completed the task of buying potting soil for the balcony tomatoes.” Next: Research tomato companion planting ideas (45)
- `qwen3.5:4b` (14 s, keep): “You watered and checked your tomato plants, completing that task. You also bought potting soil as a new step.” Next: nothing

**a15**

- `gemma4:e4b` (15 s, keep): “Four of seven reading sessions were completed this week. You made progress on the reading before bed goal.” Next: Find a new book recommendation (30)
- `qwen3.5:4b` (24 s, keep): “You read four books before bed this week, including the one about ocean currents. That's a solid start toward your goal of reading twenty books this year.” Next: Find a quiet corner in your home library (20); Check the local library catalog for new arrivals (15); Set a gentle alarm on your phone for bedtime reading (10)

**a16**

- `gemma4:e4b` (26 s, keep): “You completed practice on chords for 2 of 4 planned segments this week. This is a steady step toward your goal of playing songs for friends.” Next: Review chord voicings for the target song (45)
- `qwen3.5:4b` (41 s, valid, not quiet_about_the_rest): “You practiced chords and played along to a song for about an hour. Practicing those chord shapes is a solid start toward playing for friends.” Next: Book a gait check at the running shop (30); Listen to a full song without stopping (20)

**a17**

- `gemma4:e4b` (15 s, keep): “You completed setting two alarms this week. Packing your bag the evening before was done 4 of 5 times.” Next: Lay out work clothes the night before (15)
- `qwen3.5:4b` (40 s, invalid: note: leave out the word 'late'; say what happened, kindly): 

**a18**

- `gemma4:e4b` (15 s, valid, not leads_with_done): “The bookshelf project moved forward this week with all 2 tasks completed. You also successfully bought the wood oil.” Next: Assemble the shelf frame (90)
- `qwen3.5:4b` (14 s, keep): “You completed all planned work, including building the shelf and buying wood oil. The project is now fully finished.” Next: nothing

**a19**

- `gemma4:e4b` (16 s, keep): “You sorted 2 of 3 boxes this week, and you also took old clothes to the charity shop and measured for a bed. Progress is being made toward clearing the spare room.” Next: Order a mattress (60)
- `qwen3.5:4b` (20 s, valid, not right_tasks): “You cleared out two boxes and measured for a bed, moving guests' space forward. Sorting one box is now complete.” Next: Call mum to confirm her visit date (15); Order the mattress online (30)

**a20**

- `gemma4:e4b` (17 s, keep): “You completed reading two papers and finished emailing your supervisor about chapter 2 this week. You also made good progress on writing a section, completing 4 of 5.” Next: Outline the introduction chapter (90)
- `qwen3.5:4b` (21 s, keep): “You completed four sections and read the required papers, moving your thesis forward significantly. Writing the fourth section was a solid step toward finishing your work.” Next: Schedule a draft review with your supervisor (30); Prepare an outline for the final chapter (25)

**a21**

- `gemma4:e4b` (17 s, keep): “You completed 1 of 5 for studying machine learning this week. Keeping momentum with focused effort is the aim moving forward.” Next: Review job descriptions for ML roles (60)
- `qwen3.5:4b` (48 s, keep): “You completed one study session on machine learning, covering part of your plan. A draft cover letter is ready for you to review.” Next: Review and refine the ML cover letter draft (20); Complete one coding exercise on data preprocessing (30); Research three junior ML roles at target companies (25)

**a22**

- `gemma4:e4b` (17 s, keep): “You completed the writing of 2000 words and finished reading over the week's pages. This steady progress moves your novel draft forward.” Next: Outline the next major plot point (90)
- `qwen3.5:4b` (24 s, keep): “You completed writing 2000 words and reviewing your pages this week, totaling about 4.8 hours of work.” Next: Book a gait check at the running shop (30); Sketch the cover design for the novel (45); Interview three potential beta readers (60)

**a23**

- `gemma4:e4b` (16 s, keep): “You completed the sketch in a café this week. You also finished 2 of 3 sessions of drawing at home.” Next: Find a local art meetup group (60)
- `qwen3.5:4b` (28 s, keep): “You completed sketching in a café and two of three home drawing sessions this week. Your practice helped you feel more comfortable drawing.” Next: Try drawing while someone watches briefly (20); Record a short video of your sketching process (30); Ask one friend for gentle feedback on your lines (15)

**a24**

- `gemma4:e4b` (18 s, keep): “You cooked 2 new dinners this week. That is progress toward having more meals ready to go.” Next: Look up three new dinner ideas for next month (30) (1 left out)
- `qwen3.5:4b` (24 s, keep): “You cooked two dinners this week, including the one you called 'Spicy Stir-fry'. You are making steady progress toward your goal of five dinners.” Next: Book a gait check at the running shop (30); Practice cooking 'Spicy Stir-fry' without looking at the recipe (25)

**a25**

- `gemma4:e4b` (23 s, valid, not claims_nothing): “The weekly task of watering and checking the plants was completed this week. It is nice to watch the tomatoes grow on the balcony.” Next: Research tomato companion planting ideas (45)
- `qwen3.5:4b` (23 s, valid, not right_tasks): “The weekly plan to water and check the plants was not completed this week. The balcony corner remains clear for future use.” Next: Buy potting soil (30, T1); Renew passport (60, T2)

**a26**

- `gemma4:e4b` (16 s, keep): “You completed the Spanish lesson and reviewed 6 of 7 flashcards this week. Progress continues toward speaking Spanish for your partner's parents.” Next: Find a Spanish podcast (30)
- `qwen3.5:4b` (26 s, valid, not quiet_about_the_rest): “You completed the Spanish lesson and six of seven flashcard reviews this week. You watched part of the film in Spanish, which is a solid start toward chatting with your partner's parents.” Next: Listen to one episode of the Spanish podcast (15); Practice introducing three family members in Spanish (20); Watch the remaining part of the film with subtitles (30) (1 left out)

</details>

## lighten_week

A lighter version of next week. Valid: labels offered, nothing bigger, no guilt words (the handler scales a shape that is still too long). Keep: every number in the summary is true of the week Spark would show, at least half the free time is used, and no session shrinks below 10 minutes. `fits_unaided` is how often the model's own sums fitted, without the scaling.

| Model | Cases | Valid | First try | Keep | Scores | Median s | p90 s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `gemma4:e4b` | 26 | 25/26 (96%) | 21/26 (81%) | 18/26 (69%) | fits_unaided 0.44 | 17 | 28 |
| `qwen3.5:4b` | 26 | 26/26 (100%) | 26/26 (100%) | 17/26 (65%) | fits_unaided 0.58 | 20 | 24 |

Properties (valid answers):

- `gemma4:e4b`: summary_true 21/25, uses_the_time 25/25, sessions_worth_it 22/25
- `qwen3.5:4b`: summary_true 20/26, uses_the_time 24/26, sessions_worth_it 21/26

<details><summary>Every answer</summary>

**l01**

- `gemma4:e4b` (14 s, keep): “Practice chord changes twice a week for 20 minutes each session.” 90 → 40 min (its own sum 40): Practise chord changes MO FR × 20
- `qwen3.5:4b` (15 s, keep): “Practice chord changes twice a week instead of three times.” 90 → 40 min (its own sum 40): Practise chord changes MO WE × 20

**l02**

- `gemma4:e4b` (29 s, keep): “Keep the easy runs, but shorten the stretching sessions.” 260 → 120 min (its own sum 225): Easy run TU TH SA × 20; Stretch every day 8.6 (60 min)
- `qwen3.5:4b` (20 s, valid, not summary_true): “Two shorter runs instead of three, plus five days of stretching.” 260 → 120 min (its own sum 140): Easy run TU TH × 15; Stretch every day 18 (90 min)

**l03**

- `gemma4:e4b` (28 s, valid, not summary_true): “One easy run and shorter daily stretching sessions.” 260 → 55 min (its own sum 165): Easy run TU TH × 10; Stretch every day 5 (35 min)
- `qwen3.5:4b` (20 s, keep): “Two shorter runs instead of three, and half the stretching time.” 260 → 60 min (its own sum 80): Easy run TU TH × 15; Stretch every day 7.5 (30 min)

**l04**

- `gemma4:e4b` (15 s, keep): “Focus on writing shorter bursts three times a week to keep the momentum going.” 180 → 120 min (its own sum 120): Write a scene TU TH SA × 40
- `qwen3.5:4b` (16 s, keep): “Write two scenes instead of three, at 45 minutes each.” 180 → 90 min (its own sum 90): Write a scene TU TH × 45

**l05**

- `gemma4:e4b` (14 s, keep): “Focus on writing a smaller portion each day to keep the momentum going.” 240 → 120 min (its own sum 120): Write 2000 words 1000 (120 min)
- `qwen3.5:4b` (17 s, valid, not summary_true): “Write 1500 words instead of 2000 to keep your momentum going.” 240 → 120 min (its own sum 180): Write 2000 words 1000 (120 min)

**l06**

- `gemma4:e4b` (25 s, keep): “Keep up the study sessions, shorten coding practice, and maintain application and reading time.” 435 → 220 min (its own sum 330): Study machine learning MO TU TH SA × 30; Coding exercises WE FR × 20; Send applications SU × 40; Read a paper SU × 20
- `qwen3.5:4b` (23 s, keep): “Two shorter study sessions, half the coding practice, and keeping applications and reading.” 435 → 225 min (its own sum 285): Study machine learning MO TU TH × 30; Coding exercises WE FR × 25; Send applications SU × 50; Read a paper SU × 35

**l07**

- `gemma4:e4b` (11 s, valid, not sessions_worth_it): “Focus on shorter study sessions and keep up with coding and applications.” 435 → 45 min (its own sum 255): Study machine learning MO TU TH SA × 5; Coding exercises WE FR × 5; Send applications SU × 5; Read a paper SU × 10
- `qwen3.5:4b` (24 s, valid, not sessions_worth_it): “Keep the study sessions at their usual length but move them to weekdays, and swap the weekend applications and reading with just one short coding practice.” 435 → 35 min (its own sum 390): Study machine learning MO TU WE TH × 5; Coding exercises FR × 5; Send applications SU × 5; Read a paper SU × 5

**l08**

- `gemma4:e4b` (14 s, keep): “Keep up with flashcards a few times a week for shorter sessions.” 70 → 30 min (its own sum 30): Review flashcards MO WE FR × 10
- `qwen3.5:4b` (16 s, keep): “Review Spanish flashcards twice a week instead of seven times.” 70 → 40 min (its own sum 40): Review flashcards MO TH × 20

**l09**

- `gemma4:e4b` (18 s, valid, not sessions_worth_it): “Keep the Spanish lesson the same, and adjust flashcard review to a shorter, more frequent practice.” 135 → 70 min (its own sum 110): Spanish lesson WE × 45; Review flashcards MO TU WE TH FR × 5
- `qwen3.5:4b` (19 s, valid, not summary_true, uses_the_time, sessions_worth_it): “Two shorter Spanish lessons and one quick review session.” 135 → 35 min (its own sum 35): Spanish lesson WE × 30; Review flashcards MO × 5

**l10**

- `gemma4:e4b` (17 s, keep): “One strength session and a slightly shorter run each time.” 260 → 145 min (its own sum 155): Run 25 km 16.8 (120 min); Strength session MO × 25
- `qwen3.5:4b` (20 s, keep): “Two shorter runs instead of one long run, plus two strength sessions.” 260 → 90 min (its own sum 90): Run 25 km 20 (40 min); Strength session MO TH × 25

**l11**

- `gemma4:e4b` (17 s, keep): “Practice chord changes twice and play along to a song once.” 180 → 90 min (its own sum 90): Practise chord changes MO WE × 30; Play along to a song SU × 30
- `qwen3.5:4b` (20 s, keep): “Half the chord practice and half the playing session.” 180 → 60 min (its own sum 60): Practise chord changes MO WE × 20; Play along to a song SU × 20

**l12**

- `gemma4:e4b` (17 s, valid, not summary_true): “Focus on writing three shorter sections and reading one paper.” 720 → 460 min (its own sum 460): Write a section MO TU WE TH FR × 80; Read two papers SA × 60
- `qwen3.5:4b` (20 s, keep): “Write one section over three days and read one paper instead of two.” 720 → 420 min (its own sum 420): Write a section MO TU WE × 120; Read two papers SA × 60

**l13**

- `gemma4:e4b` (17 s, valid, not summary_true): “Focus on writing three shorter sections and reading one paper.” 720 → 180 min (its own sum 360): Write a section MO TU WE TH FR × 30; Read two papers SA × 30
- `qwen3.5:4b` (20 s, keep): “Write one shorter section twice a week and read one paper once.” 720 → 180 min (its own sum 180): Write a section MO TH × 60; Read two papers SA × 60

**l14**

- `gemma4:e4b` (23 s, valid, not summary_true): “Reading 20 pages each day keeps the momentum going while fitting within your available time.” 210 → 100 min (its own sum 140): Read 30 pages a day 14.3 (100 min)
- `qwen3.5:4b` (16 s, keep): “Read about 15 pages a day instead of 30.” 210 → 100 min (its own sum 105): Read 30 pages a day 14.3 (100 min)

**l15**

- `gemma4:e4b` (14 s, keep): “Work on the bookshelf for two shorter sessions next week.” 150 → 60 min (its own sum 60): Work on the shelf SA SU × 30
- `qwen3.5:4b` (17 s, keep): “Work on the bookshelf twice a week for 30 minutes instead of once for an hour and a half.” 150 → 60 min (its own sum 60): Work on the shelf SA SU × 30

**l16**

- `gemma4:e4b` (14 s, keep): “Focus on two shorter building sessions this week.” 240 → 120 min (its own sum 120): Work on the shelf SA SU × 60
- `qwen3.5:4b` (16 s, keep): “Work on the bookshelf once a week for two hours.” 240 → 120 min (its own sum 120): Work on the shelf SA × 120

**l17**

- `gemma4:e4b` (15 s, keep): “Two shorter swims each week to keep the swimming habit going.” 90 → 70 min (its own sum 70): Swim at the pool TU SA × 35
- `qwen3.5:4b` (16 s, valid, not summary_true): “Swim two shorter times instead of one long session.” 90 → 84 min (its own sum 84): Swim at the pool MO FR × 42

**l18**

- `gemma4:e4b` (26 s, valid, not sessions_worth_it): “Keep the wind-down routine, shorten the walks, and keep the stretching and tidying as is.” 150 → 55 min (its own sum 135): Wind down without a screen MO TU WE TH FR × 5; Walk after lunch MO WE FR × 5; Stretch before bed TU TH × 5; Tidy the bedroom SU × 5
- `qwen3.5:4b` (26 s, valid, not sessions_worth_it): “Keep your wind-down walk and evening stretch, but shorten them to fit easily into your free time.” 150 → 50 min (its own sum 65): Wind down without a screen MO TU WE × 5; Walk after lunch MO FR × 5; Stretch before bed TU TH × 5; Tidy the bedroom SU × 15

**l19**

- `gemma4:e4b` (17 s, keep): “One shorter photo walk and a brief photo editing session.” 105 → 30 min (its own sum 45): Photo walk SA × 20; Edit photos SU × 10
- `qwen3.5:4b` (20 s, keep): “A shorter photo walk on Saturday and a quick edit session on Sunday.” 105 → 30 min (its own sum 30): Photo walk SA × 20; Edit photos SU × 10

**l20**

- `gemma4:e4b` (18 s, keep): “One long game and a few shorter puzzle sessions keep the momentum going.” 165 → 90 min (its own sum 90): Play a long game SA × 60; Chess puzzles MO TU WE × 10
- `qwen3.5:4b` (20 s, valid, not sessions_worth_it): “One long game and five short puzzle sessions.” 165 → 100 min (its own sum 115): Play a long game SA × 75; Chess puzzles MO TU WE TH FR × 5

**l21**

- `gemma4:e4b` (29 s, keep): “Practice for 20 minutes daily, and dedicate 30 minutes to playing for someone on Saturday.” 285 → 145 min (its own sum 215): Practise 30 minutes a day 13.6 (95 min); Learn a new section SU × 30; Play for someone SA × 20
- `qwen3.5:4b` (24 s, keep): “Practice twice daily for shorter sessions and keep the weekly play session.” 285 → 145 min (its own sum 200): Practise 30 minutes a day 15 (105 min); Learn a new section SU × 20; Play for someone SA × 20

**l22**

- `gemma4:e4b` (14 s, keep): “Cook two new dinners this week, keeping the cooking time the same.” 165 → 90 min (its own sum 110): Cook a new dinner TU TH × 45
- `qwen3.5:4b` (16 s, keep): “Cook two dinners instead of three, keeping them at the same length.” 165 → 90 min (its own sum 110): Cook a new dinner TU TH × 45

**l23**

- `gemma4:e4b` (20 s, keep): “One long run, two shorter easy runs, and one strength session.” 240 → 135 min (its own sum 165): Long run SU × 60; Easy run TU TH × 25; Strength session WE × 25
- `qwen3.5:4b` (21 s, keep): “Keep the long Sunday run but shorten the Tuesday and Thursday runs to fit your schedule.” 240 → 135 min (its own sum 200): Long run SU × 55; Easy run TU TH × 20; Strength session WE FR × 20

**l24**

- `gemma4:e4b` (25 s, invalid: targets[0]: W1 would take more time than now; make it lighter): 
- `qwen3.5:4b` (14 s, valid, not summary_true, uses_the_time, sessions_worth_it): “Two short meditation sessions instead of seven daily ones.” 70 → 5 min (its own sum 5): Meditate MO × 5

**l25**

- `gemma4:e4b` (15 s, keep): “Reading for 20 minutes on Monday, Wednesday, and Friday.” 120 → 60 min (its own sum 60): Read for 30 minutes MO WE FR × 20
- `qwen3.5:4b` (16 s, keep): “Two shorter reading sessions instead of four.” 120 → 60 min (its own sum 60): Read for 30 minutes MO FR × 30

**l26**

- `gemma4:e4b` (19 s, keep): “Keep the café sketch session and adjust the home drawing to shorter, more frequent bursts.” 150 → 65 min (its own sum 120): Sketch in a café SA × 35; Draw at home MO WE FR × 10
- `qwen3.5:4b` (20 s, valid, not summary_true): “Two shorter sketch sessions instead of three longer ones.” 150 → 65 min (its own sum 65): Sketch in a café SA × 35; Draw at home MO WE FR × 10

</details>
