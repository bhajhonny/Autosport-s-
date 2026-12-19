# Five styles, five times a day (IST)

All five Hindi formats of this repo, one Telegram draft each per day.
Nothing publishes automatically: every run ends at a Telegram draft
for Bharat's approval, exactly like today.

| Time (IST) | Cron (UTC) | Style | Workflow |
|---|---|---|---|
| 08:00 | `30 2 * * *` | roblox (Hindi story) | `generate.yml` |
| 11:00 | `30 5 * * *` | cartoon (Hindi story) | `generate.yml` |
| 14:00 | `30 8 * * *` | stickman (Hindi story) | `generate.yml` |
| 17:00 | `30 11 * * *` | cinematic 2D stickman | `stickman2d.yml` |
| 20:00 | `30 14 * * *` | blue-cat Hindi dialogue ~50s | `cat-dialogue.yml` (new) |

## Why the YAML lives in docs/

The Muse GitHub App has no Workflows permission, so it cannot write
`.github/workflows/*` (403). The ready-to-paste files are in
`docs/workflows/`; install them through the GitHub web UI signed in
as the repo owner:

1. `docs/workflows/cat-dialogue.yml`
   → create `.github/workflows/cat-dialogue.yml` with this content.
2. `docs/workflows/generate-5-styles.yml`
   → replace `.github/workflows/generate.yml` with this content.
   Changes vs today: three schedule crons (08:00/11:00/14:00 IST)
   instead of one 09:30 IST all-styles run, and the
   `VIDEO_STYLE`/`STYLES` expressions now pick the style from
   `github.event.schedule`. Manual dispatch is unchanged
   (`style=all` still renders all three in one run).
3. `docs/workflows/stickman2d-5-styles.yml`
   → replace `.github/workflows/stickman2d.yml` (only the cron moves
   12:00 → 17:00 IST).

Then run each workflow once manually (Actions → workflow → Run
workflow) and check the Telegram draft before trusting the crons.
GitHub cron is UTC and can start a few minutes late; IST has no DST,
so the table above stays correct all year.

## Notes / trade-offs

- Secrets: no new secrets. The cat-dialogue workflow reuses the
  existing `TG_TOKEN` / `TG_CHAT_ID` names; it needs no LLM keys
  (built-in Hindi dialogue scripts, daily rotation).
- `generate.yml` now writes a fresh story three times a day (once per
  slot) instead of once shared by three styles. That is three LLM
  story calls a day instead of one; the existing quota fallbacks in
  `write_story.py` still apply. In return each slot gets its own
  story instead of the same story in three skins.
- Renders are spread 3 hours apart, so the existing concurrency
  groups never queue behind each other in normal operation.
- Every caption still ends with `Repo: bhajhonny/Autosport-s-`, and
  the stickman2d + cat-dialogue sends are Hindi-gated in
  `telegram_send.py` (an English script is refused, never sent).
