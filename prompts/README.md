# Prompts

Versioned LLM prompts, one folder per task. Loaded by `backend/app/llm/prompts.py`.

```
prompts/
  research_form/v1.md
  link_judge/v1.md
  map_quick_log/v1.md
  ...
```

Each file has YAML front matter followed by the prompt template:

```markdown
---
task: link_judge
version: 1
schema: LinkJudgement          # Pydantic model name in backend/app/llm/schemas.py
temperature: 0.2
notes: First version. Judges idea↔source pairs; one-line reason.
---
You are helping connect a person's own ideas to research...
{{ candidates }}
```

Rules:
- Never edit a released version. Copy to `v<N+1>.md` and change that.
- Every job records `prompt_name`, `prompt_version` and `model`, so keep/dismiss rates can be compared across versions.
- Prompts that touch conversation (journal chat, companion) include the confirmed companion facts block and the companion tone rules from `docs/PRODUCT.md`.

No prompts exist yet; they arrive in Phase 2.
