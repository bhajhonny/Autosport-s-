# Blue-cat Hindi dialogue format (~50s)

Slapstick dialogue comedy with an original cast: one blue cat
(नीलू) and three mischievous beetles (green/orange/purple), drawn
from scratch with PIL in `pipeline/cat_dialogue.py`. No third-party
character, name, artwork, music or audio is used. There is **no
narrator**: every line is Hindi dialogue spoken by a character --
cat = hi-IN-MadhurNeural, beetles = hi-IN-SwaraNeural -- alternating
line by line, with mouth-flap on the speaker and reaction poses on
the listener.

Rendering reuses `pipeline/stickman2d.py` unchanged: parallax sets,
word-highlight Devanagari captions, edge-tts voice timeline, synth
music/SFX, 720x1280@24fps, Hindi-only gate. `cat_dialogue.py` only
wraps stickman2d's draw hooks: character `hair="cat"` draws the blue
cat, `hair="bugs"` draws the three beetles, and props
`fish`/`cheese`/`milk` are added; everything else is the original
stickman renderer.

Built-in scripts (daily rotation, each estimated 49-54s at
0.42s/word + pads; `--check` enforces 45-55s, alternating speakers,
Devanagari-only dialogue, 10-16 lines):

- `machhli` -- the missing fish and the cap
- `doodh` -- a leaf boat in the milk bowl
- `ghanti` -- the hidden alarm clock on a Sunday
- `patang` -- a kite stuck in a tree

## Run

```bash
pip install pillow numpy soundfile edge-tts   # + ffmpeg, Noto Devanagari
python3 pipeline/cat_dialogue.py --check                 # validate scripts
python3 pipeline/cat_dialogue.py --out out-cat.mp4       # daily rotation
python3 pipeline/cat_dialogue.py --topic machhli --out out.mp4 \
    --dump-script used-script.json
python3 pipeline/telegram_send.py out-cat.mp4 \
    --script used-script.json --style cat_dialogue
```

Telegram send is size-safe, Hindi-gated for this style (an English
or missing script is refused), and the caption ends with
`Repo: bhajhonny/Autosport-s-`. Draft only -- nothing publishes.

## GitHub Actions

`.github/workflows/cat-dialogue.yml` is prepared at
`docs/workflows/cat-dialogue.yml` (the GitHub App cannot write
workflow files; install via web UI). Schedule: 20:00 IST daily, as
the fifth slot of `docs/five-styles-schedule.md`. Needs only the
existing `TG_TOKEN`/`TG_CHAT_ID` secrets; no LLM keys.
