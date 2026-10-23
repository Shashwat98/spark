# Prompts

Versioned LLM prompts, one folder per task, loaded by `backend/app/llm/prompts.py` (ARCHITECTURE §7, D-070).

```
prompts/
  released.json        # hash of every released prompt file
  llm_check/v1.md
  link_judge/v1.md     # (later tickets)
  ...
```

Each file is YAML front matter, then a `## system` and a `## user` section:

```markdown
---
task: link_judge          # must match the folder
version: 1                # must match the file name
output: LinkJudgement     # the Pydantic model the answer is validated against (for reading; the code names it)
temperature: 0.2          # optional, default 0
max_tokens: 200           # optional
notes: First version. Judges idea↔source pairs; one-line reason.
---
## system
You are helping connect a person's own ideas to research…

## user
Idea: $idea
Candidates:
$candidates
```

- Variables are `$name` (Python's `string.Template`), so JSON braces in a prompt need no escaping. Use `$$` for a literal dollar sign.
- When a job is retried because its answer didn't validate, a note with the error is appended to the user message (`RETRY_NOTE` in `prompts.py`).

Rules:
- **Never edit a released version.** Copy to `v<N+1>.md` and change that. `released.json` holds each released file's SHA-256 and a test fails if one changes. Add a new file to it with `uv run python scripts/release_prompts.py` (from `backend/`); it never rewrites an existing entry.
- Every job records `prompt_name`, `prompt_version` and `model`, so keep/dismiss rates can be compared across versions.
- Prompts that touch conversation (journal chat, companion) include the confirmed companion facts block and the companion tone rules from `docs/PRODUCT.md`.
