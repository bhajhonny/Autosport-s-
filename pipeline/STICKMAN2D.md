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

## GitHub Actions
`.github/workflows/stickman2d.yml` (prepared; upload via web UI):
workflow_dispatch (topic + optional fresh LLM story) + daily 12:00 IST
cron. Needs existing secrets `TG_TOKEN`/`TG_CHAT_ID` (Telegram) and,
only for fresh stories, the LLM keys already used by write_story.py.
