# AutoShorts V2 implementation notes

## What changed

- Added three render styles selected through `VIDEO_STYLE`: `roblox`, `cartoon`, and `stickman`.
- Added a dedicated articulated stickman rig while keeping the existing avatar animation interface (poses, expressions, mouth movement, umbrella controls).
- Added cartoon character proportions (larger head/eyes) and a brighter visual grade.
- Made background crowd characters and the town statue use the selected style too.
- Added reusable story-prop models: phone, book, teddy, bag, flower, gift, balloon, umbrella and coin.
- Added camera directions: orbit, dutch, over-the-shoulder A/B, and tracking A/B.
- Added per-style title history and premise/world-rule/twist history to reduce repetition across daily runs.
- Added per-style visual prompts to story generation.
- Added a three-style GitHub Actions matrix: one job per style, parallel rendering, unique artifacts and Telegram delivery.
- Added a Windows batch orchestrator that renders the three styles sequentially with two workers by default to reduce memory pressure.
- Added `setup_windows.bat` for installing the project's local Python, Node and Playwright dependencies.

## Files changed

- `.github/workflows/generate.yml`
- `README.md`
- `make_video.bat`
- `setup_windows.bat` (new)
- `pipeline/write_story.py`
- `pipeline/script_format.md`
- `pipeline/make_local.py`
- `pipeline/make_batch.py` (new)
- `engine/avatar.js`
- `engine/sets.js`
- `engine/gen.js`
- `engine/main.js`
- `engine/index.html`
- `engine/render.js`

## Operating model

- A scheduled GitHub Actions run creates three separate videos in the selected default language. Set the repository variable `DEFAULT_LANGUAGE` to `en` or `hi`; if unset, English is used.
- Manual Actions runs can select `en` or `hi`, and either all three styles or one style.
- Windows local generation uses `LANGUAGE=en` or `LANGUAGE=hi` in `make_video.bat`. `VIDEO_STYLE=all` creates three videos; set it to one style for a single render.
- Publishing remains manual. Videos are delivered to Telegram and retained as GitHub artifacts for three days.

## Verification performed

- Python syntax compilation for the modified Python scripts.
- Node.js syntax checks for modified JavaScript modules.
- YAML parse check for the GitHub Actions workflow.

## Not yet runtime-verified

The full 2-minute rendering pipeline was not executed in this environment because it requires the model downloads, API credentials, FFmpeg/Playwright runtime and a full render cycle. The first run should be a one-style manual Actions test before enabling the daily schedule.
