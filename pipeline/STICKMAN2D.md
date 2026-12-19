# Cinematic 2D stickman format

Original PIL renderer (`pipeline/stickman2d.py`): Hindi story, layered
parallax gradient sets (street/square/class/bed/tower/forest/rooftop/
beach), practical-light glow + vignette, camera pan/push-in, stickman
cast with poses/expressions/mouth-flap, word-highlight Devanagari
captions, edge-tts Hindi narration (Madhur/Swara, word timings),
synth music bed ducked under voice + synth SFX, 720x1280@24fps,
loudnorm -14 LUFS. TTS failure degrades to silent beats, never fails.

## Run
```bash
pip install pillow numpy soundfile edge-tts   # + ffmpeg, Noto Devanagari
python3 pipeline/stickman2d.py --out out-stickman2d.mp4            # daily built-in story
python3 pipeline/stickman2d.py --topic lantern --out out.mp4      # lantern|umbrella|bus
python3 pipeline/stickman2d.py --script script.json --out out.mp4 # write_story.py output
python3 pipeline/telegram_send.py out-stickman2d.mp4 --script used-script.json --style stickman2d
```
Telegram send is size-safe (<45MB step-down) and caption ends with
`Repo: bhajhonny/Autosport-s-`.

## Hindi-only gate
The story must be Devanagari Hindi (`pipeline/hindi_guard.py`):
fresh-story prompts carry a repeated Hindi-only instruction
(`write_story.py` honours the workflow's `DEFAULT_LANGUAGE=hi` and
forces Hindi for the stickman style), every act and the final script
are validated, and an English/non-Devanagari script is rejected --
`stickman2d.py` renders a built-in Hindi story instead, `write_story.py`
falls back to the Hindi pool when every model fails, and
`telegram_send.py` refuses a stickman2d send whose script is not Hindi.
An English video never reaches Telegram.

## GitHub Actions
`.github/workflows/stickman2d.yml` (prepared; upload via web UI):
workflow_dispatch (topic + optional fresh LLM story) + daily 12:00 IST
cron. Needs existing secrets `TG_TOKEN`/`TG_CHAT_ID` (Telegram) and,
only for fresh stories, the LLM keys already used by write_story.py.
