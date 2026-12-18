# Parallel pipeline: write once, render all styles at once

## Before

One matrix job per style (`roblox`, `cartoon`, `stickman`) with
`max-parallel: 1`. Every job ran the *whole* pipeline end to end — install
ffmpeg/Python/Node/Playwright, call the LLM to write its own story
(plan + 3 acts), TTS, render, compress, send to Telegram — and the three
jobs ran strictly one after another. Sequential styles were deliberate:
three simultaneous story-writing jobs would triple the burst against the
free LLM quota (Groq 429 / TPM limits, Gemini 503/429).

Wall time ≈ 3 × (setup + story + render + Telegram), and 3× the LLM calls
(12 successful calls instead of 4) for three different stories.

## After

```
write-story (1 job, the only LLM caller)
    │  script.json artifact + history artifact
    ├── render roblox    ┐
    ├── render cartoon   ├─ matrix, max-parallel: 3, fail-fast: false
    └── render stickman  ┘  (no LLM calls, no state writes)
    │
save-history (1 job, the only state writer)
```

- **write-story** installs nothing (story writing is stdlib-only), writes
  the story once, fans the title/concept out into every selected style's
  history files (`pipeline/story_handoff.py fanout-history`), and uploads
  `script.json` + the history files as artifacts.
- **render matrix** downloads the shared script, stamps it with its style
  (`story_handoff.py prepare`), then renders/compresses/sends to Telegram
  exactly as before. The engine already chose the visual style from the
  `VIDEO_STYLE` env var, so one script renders correctly in all styles.
  pip/npm/Playwright/Kokoro-model downloads are cached between runs.
- **save-history** is unchanged in spirit: a single job commits the history
  artifact with a rebase-and-retry push. Render jobs never write state, so
  parallel renders cannot race on history files.

Wall time ≈ story once + the slowest single render + history save — roughly
a third of the sequential total when the three renders take similar time —
and LLM usage drops to one story's worth of calls, which is also the quota
fix: the burst that forced `max-parallel: 1` no longer exists.

## Trade-off to know about

All three styles now render **the same story** (same title/audio, different
visuals) instead of three different stories. That is the design that makes
parallel rendering quota-safe. A single-style manual dispatch is unaffected:
the story is written with that style's prompt guide and only that style
renders. If three *different* stories are ever wanted again, keep this
layout but write the three stories sequentially inside the write-story job
and upload one script artifact per style — renders stay parallel, quota
stays sequential, at the cost of 3× story time/quota in the first job.

## Failure behaviour

- `fail-fast: false`: one style failing does not cancel the others.
- History is saved whenever the story was written, even if a render fails,
  so tomorrow's story does not repeat today's premise.
- If write-story fails, no renders start and no history is committed.
