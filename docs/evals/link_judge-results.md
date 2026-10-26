# Suggested links eval (P2-11)

Run 2026-10-26 13:55 UTC with `qwen3.5:4b` on a throwaway database, by `backend/scripts/link_eval.py` over `docs/evals/link_judge.json` (the chat-with-notes corpus plus six made-up ideas and notes). Thresholds as built: similarity ≥ 0.55, score ≥ 0.5, at most 3 suggestions per node, idea↔source ×1.25.

## Summary

- **Suggestions:** 17, of which **17 right** by topic group (100%).
- **Expected pairs suggested:** 9 of 9.
- **Judge agrees with the groups** on 41 of 47 judged pairs.
- **Time per judged node:** median 54 s, max 118 s (12 nodes with candidates).

## Other thresholds (from the same verdicts)

| Min score | Suggested | Right | Expected found |
| --- | --- | --- | --- |
| 0.3 | 19 | 19 | 9 of 9 |
| 0.4 | 19 | 19 | 9 of 9 |
| 0.5 | 17 | 17 | 9 of 9 |
| 0.6 | 15 | 15 | 9 of 9 |

## Every judged pair

Group: ✓ the same (or a neighbouring) topic group, ✗ different groups. **Bold** = suggested with the thresholds as built; for `extends`, the second builds on the first.

| Group | Pair | Sim. | Judge | Score | Reason |
| --- | --- | --- | --- | --- | --- |
| ✓ | **Hall-effect thruster - Wikipedia → Hall thruster cubesat** (extends) | 0.83 | related, strong | 1.04 | Applies the specific propulsion technology to a small satellite platform. |
| ✓ | **Solar sail - Wikipedia → Sail plus ion drive** (extends) | 0.81 | related, strong | 1.01 | This item combines solar sails with ion thrusters for station-keeping near the Sun. |
| ✓ | **Sourdough - Wikipedia → Starter as a microbe garden** (extends) | 0.80 | related, strong | 1.00 | This item describes the sourdough starter as a microbe ecosystem, directly expanding on the Wikipedia definition. |
| ✓ | **Ion thruster - Wikipedia → Hall-effect thruster - Wikipedia** (relates_to) | 0.89 | related, strong | 0.89 | This item describes a specific type of ion thruster that uses magnetic fields. |
| ✓ | **Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks → Search my own notes** (extends) | 0.70 | related, strong | 0.87 | This idea proposes using retrieval from personal notes to augment models, matching the source's RAG approach. |
| ✓ | **Ion thruster - Wikipedia → Solar sail - Wikipedia** (relates_to) | 0.79 | related, strong | 0.79 | This mission concept specifically uses a solar sail to power an ion engine. |
| ✓ | **Sourdough - Wikipedia → Weekend bread plan** (relates_to) | 0.77 | related, strong | 0.77 | This note details the practical steps of baking sourdough bread using the starter described in the source. |
| ✓ | **Mycorrhiza - Wikipedia → Fungi under the forest** (relates_to) | 0.77 | related, strong | 0.77 | Describes the symbiotic relationship between fungi and plant roots. |
| ✓ | **Ion thruster - Wikipedia → Sail plus ion drive** (relates_to) | 0.81 | related, some | 0.76 | This idea proposes combining solar sails with ion drives for spacecraft propulsion. |
| ✓ | **Attention Is All You Need → Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks** (relates_to) | 0.76 | related, strong | 0.76 | Both discuss using retrieval mechanisms to improve language model performance on knowledge tasks. |
| ✓ | **Spaced repetition - Wikipedia → Flashcards before bed** (extends) | 0.75 | related, strong | 0.75 | It suggests reviewing flashcards before bed to leverage sleep for memory consolidation. |
| ✓ | **Spaced repetition - Wikipedia → Circadian rhythm - Wikipedia** (extends) | 0.73 | related, strong | 0.73 | It explains how circadian rhythms and sleep affect memory consolidation. |
| ✓ | Ion thruster - Wikipedia → Hall thruster cubesat | 0.74 | related, some | 0.70 | This idea discusses scaling down Hall-effect thrusters for small satellites. |
| ✓ | **Circadian rhythm - Wikipedia → Flashcards before bed** (extends) | 0.66 | related, strong | 0.66 | Sleep consolidation directly supports circadian rhythms by regulating memory timing within the body. |
| ✓ | **Weekend bread plan → Starter as a microbe garden** (relates_to) | 0.65 | related, strong | 0.65 | This idea explains the biological mechanism behind the starter used in the bread plan. |
| ✓ | **Attention Is All You Need → Search my own notes** (extends) | 0.69 | related, some | 0.64 | This idea applies the attention mechanism concept from the source to personal note retrieval. |
| ✓ | **Solar sail - Wikipedia → Hall-effect thruster - Wikipedia** (relates_to) | 0.76 | related, some | 0.57 | This item discusses electric propulsion systems like Hall-effect thrusters used in spaceflight. |
| ✓ | **Sourdough - Wikipedia → Mycorrhiza - Wikipedia** (relates_to) | 0.70 | related, some | 0.52 | Both items discuss symbiotic relationships between microorganisms and plants, though one is yeast/bacteria and the other fungi. |
| ✓ | Spaced repetition - Wikipedia → Guitar practice | 0.66 | related, some | 0.49 | It suggests short daily practice sessions rather than cramming or long intervals. |
| ✓ | Sourdough - Wikipedia → Fungi under the forest | 0.62 | related, some | 0.46 | This note describes fungal symbiosis with trees, similar to the microbial symbiosis in sourdough starters. |
| ✓ | Attention Is All You Need → Flashcards before bed | 0.60 | related, some | 0.45 | This note discusses memory consolidation which relates to how models store knowledge. |
| ✓ | Starter as a microbe garden → Fungi under the forest | 0.66 | related, weak | 0.26 | Both describe symbiotic relationships between microorganisms and their hosts. |
| ✗ | Sourdough - Wikipedia → Circadian rhythm - Wikipedia | 0.65 | related, weak | 0.26 | Both items mention cyanobacteria as an example of organisms with independent time-keeping mechanisms. |
| ✗ | Weekend bread plan → Spaced repetition - Wikipedia | 0.62 | no, weak |  | These topics share no specific connection beyond general learning or baking. |
| ✗ | Weekend bread plan → Flashcards before bed | 0.62 | no, weak |  | This note discusses memory retention techniques unrelated to bread fermentation timing. |
| ✗ | Solar sail - Wikipedia → Circadian rhythm - Wikipedia | 0.71 | no, weak |  | This item is about biological rhythms and has no connection to spacecraft propulsion. |
| ✗ | Sourdough - Wikipedia → Spaced repetition - Wikipedia | 0.64 | no, weak |  | These items share no specific subject matter; one is about bread fermentation and the other about memory algorithms. |
| ✗ | Sourdough - Wikipedia → Flashcards before bed | 0.60 | no, weak |  | These items share no specific subject matter; one is about bread and the other about memory retention. |
| ✗ | Sourdough - Wikipedia → Attention Is All You Need | 0.59 | no, weak |  | These items share no specific subject matter; one is about baking and the other about deep learning models. |
| ✓ | Spaced repetition - Wikipedia → Attention Is All You Need | 0.75 | no, weak |  | This paper discusses neural networks for machine translation, not spaced repetition. |
| ✓ | Spaced repetition - Wikipedia → Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks | 0.74 | no, weak |  | This paper discusses retrieval-augmented generation in NLP, not spaced repetition. |
| ✓ | Spaced repetition - Wikipedia → Search my own notes | 0.69 | no, weak |  | This idea proposes retrieving notes for AI answers, not spaced repetition. |
| ✗ | Spaced repetition - Wikipedia → Solar sail - Wikipedia | 0.66 | no, weak |  | This paper describes solar sails for spacecraft trajectory, unrelated to learning. |
| ✗ | Circadian rhythm - Wikipedia → Mycorrhiza - Wikipedia | 0.75 | no, weak |  | Both involve biological organisms but cover unrelated topics like symbiosis versus internal clocks. |
| ✗ | Circadian rhythm - Wikipedia → Guitar practice | 0.69 | no, weak |  | Guitar practice uses tempo but does not address biological circadian timing mechanisms. |
| ✗ | Circadian rhythm - Wikipedia → Attention Is All You Need | 0.67 | no, weak |  | Attention mechanisms in AI are metaphorically similar to biological clocks but functionally distinct. |
| ✓ | Mycorrhiza - Wikipedia → Starter as a microbe garden | 0.68 | no, weak |  | Discusses microbial ecosystems but focuses on yeast and bacteria in bread. |
| ✗ | Mycorrhiza - Wikipedia → Attention Is All You Need | 0.64 | no, weak |  | Presents a paper about neural networks unrelated to biological symbiosis. |
| ✗ | Mycorrhiza - Wikipedia → Hall-effect thruster - Wikipedia | 0.64 | no, weak |  | Describes spacecraft propulsion using electric fields and magnetic fields. |
| ✗ | Mycorrhiza - Wikipedia → Search my own notes | 0.63 | no, weak |  | Proposes a method for retrieving information from personal notes. |
| ✗ | Mycorrhiza - Wikipedia → Solar sail - Wikipedia | 0.63 | no, weak |  | Describes spacecraft propulsion using radiation pressure and light. |
| ✗ | Attention Is All You Need → Hall-effect thruster - Wikipedia | 0.66 | no, weak |  | These items discuss completely different fields of physics and engineering. |
| ✗ | Attention Is All You Need → Guitar practice | 0.64 | no, weak |  | This note is about music practice and has no connection to neural networks. |
| ✗ | Attention Is All You Need → Ion thruster - Wikipedia | 0.64 | no, weak |  | These items discuss completely different fields of physics and engineering. |
| ✗ | Attention Is All You Need → Solar sail - Wikipedia | 0.61 | no, weak |  | These items discuss completely different fields of physics and engineering. |
| ✗ | Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks → Circadian rhythm - Wikipedia | 0.59 | no, weak |  | These items discuss completely different subjects: NLP architecture and human sleep biology. |
| ✓ | Search my own notes → Flashcards before bed | 0.65 | no, weak |  | Flashcards rely on memory consolidation while the first item relies on retrieval from personal notes. |
