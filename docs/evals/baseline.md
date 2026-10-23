# Model baseline (P2-01)

Measured 2026-10-23 on the laptop that runs Spark, to choose the embedding model (it fixes `EMBED_DIM`) and a default instruction model. The per-task choice comes later from the evals (P2-24, ARCHITECTURE §7).

- **Machine:** Intel Core i5-1340P (12 cores, 16 threads), 16 GB RAM, Intel Iris Xe. Ollama runs on the CPU; there's no NVIDIA GPU.
- **Ollama:** 0.40.8, upgraded from 0.20.5 for the newer models (D-061). Its CLI prints `CHECK failed: mlx_compile_cache_new_` on every command; MLX is Apple's backend and nothing is affected.
- **Conditions:** nothing else heavy running; 5.8 GB of RAM free at the start; one model loaded at a time, unloaded afterwards.
- **Script:** `backend/scripts/llm_bench.py` (standard library only). Raw results go to `artifacts/bench/` (not committed). Rerun:

  ```
  cd backend
  uv run python scripts/llm_bench.py --embed nomic-embed-text qwen3-embedding:0.6b \
      --llm qwen3.5:4b gemma4:e4b llama3.1:8b --out ../artifacts/bench/bench.json
  ```

- **Settings:** temperature 0, `num_ctx` 4096, at most 160 generated tokens, thinking off (`think: false`) for models that support it. Medians of 3 runs. Each run's prompt starts differently, so Ollama's prompt cache can't skip work.

## Instruction models

| Model | Size on disk | RAM while loaded (resident / committed) | Cold load | Prompt processing | Generation (short / long prompt) | First token, 1,350-token prompt | Judge sniff test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `qwen3.5:4b` (4.2B, Q4_K_M) | 3.3 GB | 3.4 / 4.3 GB | 11 s | ~40 tok/s | 8.7 / 7.6 tok/s | 34 s | 8/8 valid, 8/8 agree, 8.7 s each |
| `gemma4:e4b` (4.5B effective, 7.5B total, Q4_K_M) | 6.6 GB | 4.1 / 7.7 GB | 24 s | ~38 tok/s | 7.7 / 7.5 tok/s | 34 s | 8/8 valid, 8/8 agree, 7.1 s each |
| `llama3.1:8b` (8B, Q4_K_M) | 4.9 GB | 5.2 / 5.3 GB | 15 s | ~24 tok/s | 6.1 / 5.0 tok/s | 57 s | 8/8 valid, 8/8 agree, 10.5 s each |

- **RAM** is the model runner's (`llama-server`) memory, measured separately with the model loaded. Committed memory is what Windows has to back. With `gemma4:e4b` loaded, Windows started compressing memory.
- **Judge sniff test:** eight idea/abstract pairs (four related, four not), answered as JSON constrained by a schema (Ollama `format`). It checks that structured output works; it's too easy to tell the models apart. That's P2-24's job.

## Embedding models

| Model | Dimensions | Size on disk | Throughput (~500-token chunks, batches of 16) | Idea → abstract sniff test |
| --- | --- | --- | --- | --- |
| `nomic-embed-text` | 768 | 274 MB | **1.19 chunks/s** (~600 tok/s) | top-1 8/8, MRR 1.00 |
| `qwen3-embedding:0.6b` | 1024 | 639 MB | 0.31 chunks/s (~150 tok/s) | top-1 7/8, MRR 0.94 |

- **Sniff test:** eight casual ideas ("what if a spaceship used a big mirror and the sun to push it") against eight paper-style abstracts, with each model's recommended prefixes (`search_query:` / `search_document:` for nomic, an instruction line for qwen3-embedding). Eight pairs is small, but it's the case Spark exists for (D-008).

## What this means for Phase 2

- **Prompt processing is the bottleneck, not generation.** At ~40 tokens a second, every 1,000 tokens of prompt costs about 25 s before the first word. So prompts stay short (ARCHITECTURE §7, "context discipline").
  - **Chat with my notes (P2-10):** retrieving ~1,500 tokens of chunks means ~40 s of reading, then ~20 s for a 150-token answer.
  - **Think with me (P2-19):** an entry plus instructions of ~800 tokens means ~25 s per question.
  
  Both stream, say they're thinking and never block (D-002).
- **Background work is slow but fine:**
  - **Summaries:** one ~550-token chunk is about 23 s (14 s reading, 9 s writing), so a long article of 10 chunks takes about 4 min. A 400-page PDF of ~400 chunks takes about 2½ h at the lowest priority, which matches DESIGN_REVIEW's warning (D-066).
  - **Embeddings:** at 1.2 chunks a second, the same PDF embeds in about 6 min.
- **RAM:** with 16 GB and Postgres, the API, the worker and a browser running, a 3–4 GB model leaves comfortable headroom; an 8 GB-committed one doesn't.
- **Possible speed-up later:** Ollama can use Intel integrated graphics through Vulkan, which may help prompt processing. It's an experiment for later, not part of P2-01.

## Choice

**Agreed with the owner (D-067):**

- **Embedding: `nomic-embed-text`, so `EMBED_DIM=768`.** It's about four times faster, it had the best retrieval sniff score, and it's the smallest. Its 2,048-token context covers the chunker's 800-token maximum. Changing it later means re-embedding everything (DATA_MODEL).
- **Default instruction model: `qwen3.5:4b`.**
  - It's the fastest at generating, with the fastest load and the smallest memory.
  - It's level with `gemma4:e4b` on the sniff test.
  - `gemma4:e4b` commits nearly twice the memory for no measured gain.
  - `llama3.1:8b` is the slowest everywhere.
- **Kept for the evals (P2-24):** `gemma4:e4b` and `llama3.1:8b`. One may become a specific task's route if its keep-rate is clearly better.

```
LLM_MODEL=qwen3.5:4b
EMBED_MODEL=nomic-embed-text
EMBED_DIM=768
```
