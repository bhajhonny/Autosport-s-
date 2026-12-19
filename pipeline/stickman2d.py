#!/usr/bin/env python3
"""Cinematic 2D stickman Hindi story format for Autosport-s- (original code).

Concepts (layered parallax sets, practical-light glow, word-highlight
captions, voice-is-the-timeline) reimplemented from scratch with PIL --
no third-party code/assets. Consumes the same story JSON beats as the
3D pipeline (text/set/mood/cam/A/B pose+expr/tell/ambient/sfx/music),
so write_story.py output works unchanged; without a script it rotates
built-in Hindi stories. edge-tts Hindi narration with word timings,
synth music bed ducked under voice, synth SFX, 720x1280@24fps.
Render is pure PIL + one ffmpeg encode: well under 5 min on CI.

Usage:
  python3 pipeline/stickman2d.py --out out-stickman2d.mp4
  python3 pipeline/stickman2d.py --script script.json --out out.mp4
  python3 pipeline/stickman2d.py --topic lantern --no-tts --out sample.mp4
Telegram delivery is pipeline/telegram_send.py (size-safe, Repo line).

Hindi-only: a --script that is English / non-Devanagari (e.g. a fresh
LLM story that ignored the Hindi prompt) is NEVER rendered -- it is
replaced by a built-in Hindi story (see pipeline/hindi_guard.py), so an
English video cannot reach Telegram from this format.
"""
import argparse, asyncio, hashlib, json, math, os, random, subprocess, sys, tempfile, wave
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hindi_guard import script_hindi_errors  # noqa: E402

W, H, FPS = 720, 1280, 24
SETS = {"square", "class", "bed", "street", "tower", "forest", "rooftop", "beach"}
MOODS = {"day", "dusk", "night", "rainnight", "storm"}
POSES = {"idle", "talk", "walk", "sit", "shrug", "point", "up", "cover",
         "cross", "wipe", "wave", "hold", "palm", "think", "run"}
EXPRS = {"neutral", "smile", "sad", "worry", "nervous", "shock", "angry",
         "determined", "smug", "deadpan", "soft", "grin"}
VOICES = {"n": "hi-IN-MadhurNeural", "m": "hi-IN-SwaraNeural",
          "t": "hi-IN-SwaraNeural"}

# mood -> (sky top, sky bottom, far silhouette, near silhouette, ground, glow)
PALETTES = {
    "day":       ((86, 156, 214), (196, 226, 240), (110, 150, 170), (70, 105, 120), (58, 92, 74), (255, 214, 120)),
    "dusk":      ((52, 48, 96), (232, 130, 84), (74, 58, 96), (44, 38, 66), (34, 32, 48), (255, 176, 96)),
    "night":     ((10, 16, 38), (38, 52, 92), (26, 36, 64), (16, 24, 46), (12, 18, 34), (255, 203, 134)),
    "rainnight": ((14, 24, 44), (52, 74, 104), (34, 50, 76), (22, 36, 58), (16, 28, 44), (255, 203, 134)),
    "storm":     ((24, 30, 52), (84, 96, 128), (46, 56, 84), (30, 40, 64), (22, 30, 48), (200, 220, 255)),
}
MUSIC_CHORDS = {  # synth pad roots (Hz), calm cinematic progression
    "sunny": [261.6, 329.6, 392.0], "quirky": [293.7, 370.0, 440.0],
    "lull": [220.0, 261.6, 329.6], "tense": [196.0, 233.1, 293.7],
    "rainy": [246.9, 293.7, 370.0], "warm": [261.6, 329.6, 440.0],
    "epic": [196.0, 246.9, 293.7], "hold": [220.0, 220.0, 220.0],
}

def _beat(text, set="street", mood="dusk", pose="talk", expr="neutral",
          b=False, bpose="idle", bexpr="neutral", speak="A", tell=None,
          ambient=None, sfx=None, music="warm", pad=0.25, prop="none", cam="medA"):
    d = {"text": text, "voice": "n" if speak == "A" else "m", "set": set,
         "mood": mood, "cam": cam, "A": {"pose": pose, "e": expr},
         "speak": speak, "music": music, "pad": pad, "prop": prop}
    if b:
        d["B"] = {"pose": bpose, "e": bexpr}
    if tell:
        d["tell"] = {"who": speak, "kind": tell, "at": 0.4}
    if ambient:
        d["ambient"] = ambient
    if sfx:
        d["sfx"] = [[0.3, sfx]]
    return d

BUILTIN = [
    {"title": "छोटी लालटेन, बड़ा रास्ता 🏮", "topic": "lantern",
     "description": "एक छोटी-सी लालटेन ने पूरे गाँव का रास्ता रोशन कर दिया।\n#hindi #story #stickman #animation",
     "characters": {"A": {"torso": "#e8a33d", "hair": "cap", "hc": "#26324a"},
                    "B": {"torso": "#4d7ea8", "hair": "bun", "hc": "#1c1c22"}},
     "beats": [
        _beat("इस गाँव में हर रात रास्ता अँधेरे में खो जाता था।", "street", "night", "walk", "worry", ambient="sparkles", music="lull"),
        _beat("आरव के पास सिर्फ़ एक छोटी-सी लालटेन थी।", "street", "night", "hold", "soft", prop="lantern", sfx="chime"),
        _beat("लोग हँसे, इतनी छोटी रोशनी से क्या होगा?", "square", "night", "idle", "sad", b=True, bpose="shrug", bexpr="smug", speak="B", music="quirky"),
        _beat("आरव ने लालटेन सबसे अँधेरे मोड़ पर रख दी।", "street", "rainnight", "point", "determined", ambient="leaves", sfx="whoosh"),
        _beat("फिर एक-एक करके हर घर ने अपनी लालटेन जलाई।", "square", "dusk", "up", "grin", b=True, bpose="up", bexpr="grin", tell="sparkles", sfx="chime", music="warm"),
        _beat("उस रात पूरा गाँव सितारों जैसा चमक उठा।", "rooftop", "night", "wave", "grin", b=True, bpose="wave", bexpr="smile", tell="stars", ambient="sparkles", music="epic", pad=0.6),
        _beat("रोशनी छोटी हो तो क्या, शुरुआत तो होती है।", "rooftop", "dusk", "talk", "soft", music="warm", pad=0.8)]},
    {"title": "बारिश वाली छतरी ☔", "topic": "umbrella",
     "description": "एक छतरी, दो दोस्त और बहुत सारी बारिश।\n#hindi #story #stickman #animation",
     "characters": {"A": {"torso": "#c9553d", "hair": "spiky", "hc": "#14141c"},
                    "B": {"torso": "#3d9970", "hair": "ponytail", "hc": "#2a1a12"}},
     "beats": [
        _beat("उस दिन बारिश ने पूरे स्कूल को भिगो दिया।", "class", "rainnight", "cover", "shock", ambient="bubbles", music="rainy", sfx="cloudpop"),
        _beat("मीरा के पास एक ही छतरी थी, और दोस्त तीन।", "street", "rainnight", "hold", "worry", b=True, bpose="wipe", bexpr="sad", prop="umbrella"),
        _beat("उसने छतरी उलटी करके सबको नीचे बुला लिया।", "street", "storm", "up", "determined", b=True, bpose="run", bexpr="shock", sfx="whoosh", music="tense"),
        _beat("भीगते-भीगते सब हँसने लगे, डर गायब हो गया।", "square", "dusk", "wave", "grin", b=True, bpose="wave", bexpr="grin", tell="hearts", sfx="chime", music="sunny"),
        _beat("कभी-कभी छतरी से बड़ी होती है दोस्ती।", "beach", "dusk", "talk", "soft", b=True, bpose="idle", bexpr="soft", music="warm", pad=0.8)]},
    {"title": "पहाड़ पर आख़िरी बस 🚌", "topic": "bus",
     "description": "आख़िरी बस छूट गई, फिर जो हुआ वो कमाल था।\n#hindi #story #stickman #animation",
     "characters": {"A": {"torso": "#5b6ee1", "hair": "tuft", "hc": "#101018"},
                    "B": {"torso": "#d9a441", "hair": "long", "hc": "#241610"}},
     "beats": [
        _beat("पहाड़ की आख़िरी बस कबीर के सामने से निकल गई।", "street", "dusk", "run", "shock", sfx="whoosh", music="tense"),
        _beat("अब घर तक दस किलोमीटर पैदल था।", "forest", "dusk", "walk", "sad", ambient="leaves", music="lull"),
        _beat("रास्ते में एक बूढ़ी अम्मा ने चाय पिलाई।", "forest", "night", "sit", "soft", b=True, bpose="hold", bexpr="smile", speak="B", sfx="chime"),
        _beat("और बताया, छोटा रास्ता झरने के पीछे है।", "forest", "night", "point", "grin", b=True, bpose="point", bexpr="smile", speak="B", tell="sparkles"),
        _beat("कबीर घर पहुँचा, बस से भी पहले मुस्कुराते हुए।", "square", "dusk", "up", "grin", tell="stars", music="epic", pad=0.8)]},
]

def normalize_script(raw):
    """Validate/coerce a story dict; unknown enums fall back, never raise."""
    beats = []
    for b in (raw or {}).get("beats", []):
        if not isinstance(b, dict) or not str(b.get("text", "")).strip():
            continue
        a = b.get("A") if isinstance(b.get("A"), dict) else {}
        bb = b.get("B") if isinstance(b.get("B"), dict) else None
        beats.append({
            "text": str(b["text"]).strip(),
            "voice": b.get("voice") if b.get("voice") in VOICES else "n",
            "set": b.get("set") if b.get("set") in SETS else "street",
            "mood": b.get("mood") if b.get("mood") in MOODS else "dusk",
            "cam": str(b.get("cam") or "medA"),
            "A": {"pose": a.get("pose") if a.get("pose") in POSES else "talk",
                  "e": a.get("e") if a.get("e") in EXPRS else "neutral"},
            "B": ({"pose": bb.get("pose") if bb.get("pose") in POSES else "idle",
                   "e": bb.get("e") if bb.get("e") in EXPRS else "neutral"}
                  if bb else None),
            "speak": b.get("speak") if b.get("speak") in ("A", "B") else "A",
            "tell": b.get("tell") if isinstance(b.get("tell"), dict) else None,
            "ambient": b.get("ambient") if b.get("ambient") in
                       ("snow", "leaves", "sparkles", "bubbles") else None,
            "sfx": b.get("sfx") if isinstance(b.get("sfx"), list) else [],
            "music": b.get("music") if b.get("music") in MUSIC_CHORDS else "warm",
            "pad": max(0.0, min(1.5, float(b.get("pad") or 0.25))),
            "prop": str(b.get("prop") or "none"),
        })
    if not beats:
        raise ValueError("script has no usable beats")
    chars = (raw or {}).get("characters") or {}
    return {"title": str((raw or {}).get("title") or "हिंदी कहानी"),
            "description": str((raw or {}).get("description") or ""),
            "characters": chars, "beats": beats}

def ensure_hindi_script(raw, topic=""):
    """Normalise a script, enforcing Hindi-only.

    Returns the normalised script when title/description/every beat is
    Devanagari Hindi; otherwise logs why and returns a built-in Hindi
    story from the fallback pool. English is never rendered (and so
    never reaches Telegram) -- the fallback is a Hindi video, not a
    failed run with nothing to review.
    """
    try:
        script = normalize_script(raw)
    except Exception as e:
        print(f"[stickman2d] script unusable ({e}); "
              "using built-in Hindi story")
        return pick_builtin(topic)
    errors = script_hindi_errors(script)
    # normalize_script drops `lang`; check the raw one too, so a script
    # labelled English cannot sneak Hindi-looking beats past the gate.
    if isinstance(raw, dict) and raw.get("lang") is not None \
            and str(raw["lang"]).lower() not in ("hi", "hindi", "hin"):
        errors = [f"lang: {raw['lang']!r} is not 'hi'"] + errors
    if errors:
        print("[stickman2d] REJECTED non-Hindi script: "
              + "; ".join(errors[:5])
              + " -- using built-in Hindi story instead")
        return pick_builtin(topic)
    return script

def pick_builtin(topic=""):
    if topic:
        for s in BUILTIN:
            if topic.lower() in (s["topic"], s["title"].lower()):
                return normalize_script(s)
    idx = date.today().toordinal() % len(BUILTIN)
    return normalize_script(BUILTIN[idx])

def estimate_words(text, start, dur):
    words = text.split()
    if not words:
        return []
    weights = [max(2, len(w)) for w in words]
    total = sum(weights)
    out, t = [], start
    for w, wt in zip(words, weights):
        d = dur * wt / total
        out.append((w, t, t + d))
        t += d
    return out

async def _tts_one(text, voice, path):
    import edge_tts
    words, audio = [], bytearray()
    comm = edge_tts.Communicate(text, voice, rate="+8%")
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            audio += chunk["data"]
        elif chunk["type"] == "WordBoundary":
            words.append((chunk["text"], chunk["offset"] / 1e7,
                          (chunk["offset"] + chunk["duration"]) / 1e7))
    if not audio:
        raise RuntimeError("edge-tts returned no audio")
    with open(path, "wb") as f:
        f.write(audio)
    return words

def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, timeout=60)
    return max(0.1, float(out.stdout.strip() or 0.1))

def synth_sfx(kind, sr=44100):
    import numpy as np
    dur = {"chime": .7, "whoosh": .5, "cloudpop": .35, "boom": .8,
           "heartbeat": .9, "thunder": 1.1, "riser": .8, "scratch": .4,
           "drop": .3, "umb_open": .4, "umb_close": .3}.get(kind, .4)
    t = np.arange(int(sr * dur)) / sr
    rng = np.random.default_rng(abs(hash(kind)) % 9999)
    if kind == "chime":
        y = sum(np.sin(2 * np.pi * f * t) * np.exp(-4 * t)
                for f in (880, 1318, 1760)) / 3
    elif kind in ("whoosh", "scratch", "umb_open", "umb_close"):
        y = np.convolve(rng.standard_normal(len(t)), np.ones(180) / 180,
                        mode="same") * np.sin(np.pi * t / dur) ** 2 * 2.2
    elif kind in ("boom", "thunder", "cloudpop"):
        y = np.sin(2 * np.pi * (70 - 30 * t / dur) * t) * np.exp(-3 * t)
        y += rng.standard_normal(len(t)) * np.exp(-6 * t) * .25
    elif kind == "heartbeat":
        y = sum(np.sin(2 * np.pi * 58 * (t - c)) * np.exp(-22 * np.abs(t - c))
                for c in (.05, .32, .62))
    elif kind == "riser":
        y = np.sin(2 * np.pi * (220 + 660 * t / dur) * t) * (t / dur) * .6
    else:
        y = np.sin(2 * np.pi * (900 - 500 * t / dur) * t) * np.exp(-8 * t)
    return (y * .5).astype("float32")

def build_audio(script, workdir, use_tts=True):
    """Return (wav_path, beats with start/dur/words). Voice is timeline."""
    import numpy as np
    sr = 44100
    segments, cursor = [], 0.35
    for i, beat in enumerate(script["beats"]):
        words, voice_wav = [], None
        if use_tts:
            mp3 = os.path.join(workdir, f"beat{i}.mp3")
            try:
                words = asyncio.run(_tts_one(
                    beat["text"], VOICES[beat["voice"]], mp3))
                voice_wav = os.path.join(workdir, f"beat{i}.wav")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3,
                                "-ar", str(sr), "-ac", "1", voice_wav],
                               check=True, timeout=120)
            except Exception as e:  # TTS must never kill the render
                print(f"[stickman2d] TTS beat {i} failed ({e}); silent beat")
                voice_wav, words = None, []
        if voice_wav:
            dur = probe_duration(voice_wav)
        else:
            dur = max(1.6, len(beat["text"].split()) * 0.42)
        beat["start"], beat["dur"] = cursor, dur
        beat["words"] = ([(w, cursor + s, cursor + e) for w, s, e in words]
                         if words else estimate_words(beat["text"], cursor, dur))
        segments.append((beat, voice_wav))
        cursor += dur + beat["pad"]
    total = cursor + 0.7
    mix = np.zeros(int(total * sr), dtype="float32")
    # music bed: slow chord pads, ducked to ~-18dB under voice spans
    for beat, _ in segments:
        s0 = int(max(0, beat["start"] - .3) * sr)
        s1 = int(min(total, beat["start"] + beat["dur"] + beat["pad"] + .3) * sr)
        t = np.arange(s1 - s0) / sr
        pad = sum(np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2 * t)
                  for f in MUSIC_CHORDS[beat["music"]]) / 4.2
        env = np.minimum(1, np.minimum(t, t[::-1]) / .4 + .05)
        mix[s0:s1] += (pad * env * .055).astype("float32")
    for beat, voice_wav in segments:
        if voice_wav:
            import soundfile as sf
            y, _ = sf.read(voice_wav, dtype="float32")
            if y.ndim > 1:
                y = y.mean(axis=1)
            s0 = int(beat["start"] * sr)
            mix[s0:s0 + len(y)] += y * .92
        for item in beat["sfx"]:
            try:
                off, kind = float(item[0]), str(item[1])
            except Exception:
                continue
            y = synth_sfx(kind, sr)
            s0 = int((beat["start"] + off) * sr)
            end = min(len(mix), s0 + len(y))
            if end > s0:
                mix[s0:end] += y[:end - s0] * .55
    mix = np.clip(mix, -.97, .97)
    wav = os.path.join(workdir, "audio.wav")
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((mix * 32767).astype("<i2").tobytes())
    return wav, total

# ---------------- drawing (original PIL art) ----------------
from PIL import Image, ImageDraw, ImageFilter, ImageFont

_FONTS={}
def _font(size, bold=True):
    if (size,bold) in _FONTS: return _FONTS[(size,bold)]
    f=_load_font(size,bold); _FONTS[(size,bold)]=f; return f
def _load_font(size, bold=True):
    names = (["NotoSansDevanagari-Bold.ttf", "NotoSansDevanagari-Regular.ttf"]
             if bold else ["NotoSansDevanagari-Regular.ttf"])
    roots = ["/usr/share/fonts/truetype/noto/", "/usr/share/fonts/",
             os.path.expanduser("~/.fonts/")]
    for root in roots:
        for n in names:
            p = root + n
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}",
                              "Noto Sans Devanagari:bold" if bold
                              else "Noto Sans Devanagari"],
                             capture_output=True, text=True, timeout=10)
        if out.stdout.strip():
            return ImageFont.truetype(out.stdout.strip(), size)
    except Exception:
        pass
    return ImageFont.load_default()

def _hex(c, fallback):
    try:
        c = str(c).lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return fallback

def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def _gradient(mood):
    top, bot = PALETTES[mood][0], PALETTES[mood][1]
    img = Image.new("RGB", (1, H))
    for y in range(H):
        img.putpixel((0, y), _lerp(top, bot, (y / H) ** 1.25))
    return img.resize((W, H))

def _seeded(*parts):
    return random.Random(hashlib.md5("|".join(map(str, parts)).encode()).hexdigest())

def draw_set(d, beat, t, cam_x, zoom):
    mood, s = beat["mood"], beat["set"]
    _, _, far, near, ground, glow = PALETTES[mood]
    horizon = int(H * .70)
    rng = _seeded(s)
    # stars / sun-moon glow
    if mood in ("night", "rainnight", "storm"):
        for _ in range(70):
            x, y = rng.uniform(0, W), rng.uniform(0, H * .45)
            r = rng.uniform(1, 2.6)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 240, 255))
        d.ellipse([W - 150, 90, W - 70, 170], fill=(238, 240, 225))
        d.ellipse([W - 128, 82, W - 52, 162], fill=PALETTES[mood][0])
    else:
        for r, a in ((120, 40), (84, 70), (52, 255)):
            d.ellipse([W - 190 - r, 150 - r, W - 190 + r, 150 + r],
                      fill=_lerp(PALETTES[mood][0], glow, a / 255))
    # far skyline / hills (parallax 0.3)
    off = -cam_x * .3
    if s in ("forest", "beach"):
        for i in range(6):
            x = off + i * 170 - 60
            d.polygon([(x, horizon), (x + 110, horizon - 190 - (i % 3) * 50),
                       (x + 220, horizon)], fill=far)
    else:
        for i in range(7):
            x = off + i * 135 - 40
            hgt = 170 + ((i * 67) % 190)
            d.rectangle([x, horizon - hgt, x + 105, horizon], fill=far)
            for wy in range(int(horizon - hgt + 24), horizon - 30, 44):
                for wx in range(int(x + 14), int(x + 92), 30):
                    if (wx * 7 + wy * 13) % 5 < 2:
                        d.rectangle([wx, wy, wx + 13, wy + 18],
                                    fill=_lerp(far, glow, .75))
    # set-specific midground (parallax 0.6)
    off = -cam_x * .6
    if s == "tower":
        x = W // 2 + off
        d.rectangle([x - 55, 300, x + 55, horizon], fill=near)
        d.polygon([(x - 80, 300), (x, 190), (x + 80, 300)], fill=near)
        d.ellipse([x - 38, 330, x + 38, 406], outline=glow, width=7)
        ang = -math.pi / 2 + t * .25
        d.line([x, 368, x + 28 * math.cos(ang), 368 + 28 * math.sin(ang)],
               fill=glow, width=6)
    elif s == "forest":
        for i in range(6):
            x = off + 40 + i * 145
            d.rectangle([x - 9, horizon - 210, x + 9, horizon], fill=near)
            for r, dy in ((86, 300), (64, 372), (44, 438)):
                d.polygon([(x - r, horizon - dy + 120), (x, horizon - dy),
                           (x + r, horizon - dy + 120)], fill=near)
    elif s == "beach":
        d.rectangle([0, horizon - 90, W, horizon + 30],
                    fill=_lerp(far, (40, 130, 170), .55))
        for i in range(24):
            x = (i * 97 + t * 26) % (W + 80) - 40
            y = horizon - 70 + (i % 4) * 24
            d.arc([x, y, x + 52, y + 16], 0, 180, fill=(230, 245, 250), width=3)
        x = 110 + off
        d.line([x, horizon + 10, x + 34, horizon - 230], fill=near, width=16)
        for a in range(6):
            ang = math.pi * (0.08 + a * .17)
            d.line([x + 34, horizon - 230,
                    x + 34 + 105 * math.cos(ang),
                    horizon - 230 - 58 * math.sin(ang)], fill=near, width=10)
    elif s == "class":
        d.rectangle([70 + off, 300, W - 70 + off, 640],
                    fill=_lerp(near, (30, 70, 60), .6), outline=glow, width=5)
        for i in range(4):
            y = 370 + i * 62
            d.line([120 + off, y, 120 + off + 260 + (i % 2) * 130, y],
                   fill=(225, 235, 225), width=6)
    elif s == "bed":
        d.rectangle([60 + off, 330, 250 + off, 560], outline=glow, width=6)
        d.ellipse([150 + off, 380, 205 + off, 435], fill=(238, 240, 225))
        d.rectangle([40 + off, horizon - 120, 470 + off, horizon], fill=near)
        d.rectangle([40 + off, horizon - 190, 90 + off, horizon], fill=near)
        d.rounded_rectangle([100 + off, horizon - 150, 250 + off, horizon - 105],
                            18, fill=_lerp(near, (240, 240, 240), .65))
    elif s == "rooftop":
        for i in range(5):
            x = off + i * 180 - 30
            d.rectangle([x, horizon - 60 - (i % 3) * 36, x + 130, horizon],
                        fill=near)
        d.line([0, horizon - 130, W, horizon - 170], fill=near, width=4)
        for i in range(12):  # string lights
            x = i * 64 + 20
            y = horizon - 132 - int(40 * x / W) + int(16 * math.sin(i))
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=glow)
    else:  # street / square: lamp posts with practical glow
        for i in range(3):
            x = off + 110 + i * 260
            d.line([x, horizon, x, horizon - 300], fill=near, width=11)
            d.line([x, horizon - 300, x + 44, horizon - 300], fill=near, width=9)
            for r, a in ((74, 42), (46, 80), (20, 255)):
                d.ellipse([x + 44 - r, horizon - 292 - r, x + 44 + r,
                           horizon - 292 + r], fill=glow + (a,))
    # ground + reflection sheen
    d.rectangle([0, horizon, W, H], fill=ground)
    d.rectangle([0, horizon, W, horizon + 8], fill=_lerp(ground, glow, .45))
    if mood in ("rainnight", "storm"):
        rng = _seeded("rain", int(t * 24))
        for _ in range(90):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            d.line([x, y, x - 7, y + 30], fill=(175, 205, 235), width=2)
    return horizon

def draw_character(d, x, ground_y, scale, pose, expr, torso, hair, hc,
                   t, speaking, flip=False):
    """Original stickman: round head, coloured torso, jointed limbs."""
    bob = math.sin(t * 5.2) * 4 if pose in ("walk", "run") else math.sin(t * 2.1) * 2
    hip_y = ground_y - 150 * scale + bob
    if pose == "sit":
        hip_y = ground_y - 92 * scale
    sh_y = hip_y - 118 * scale
    head_r = 46 * scale
    head_c = (x, sh_y - head_r - 8 * scale)
    ink = (18, 20, 30)
    lw = max(7, int(13 * scale))
    swing = math.sin(t * (9 if pose == "run" else 6.5)) * (34 if pose in ("walk", "run") else 0)
    # legs
    if pose == "sit":
        knees = [(x - 44 * scale, hip_y + 8), (x + 44 * scale, hip_y + 8)]
        feet = [(x - 48 * scale, ground_y), (x + 52 * scale, ground_y)]
    else:
        feet = [(x - 30 * scale + swing, ground_y),
                (x + 30 * scale - swing, ground_y - abs(swing) * .35)]
        knees = [((x + feet[0][0]) / 2 - 8, (hip_y + ground_y) / 2),
                 ((x + feet[1][0]) / 2 + 8, (hip_y + ground_y) / 2)]
    for knee, foot in zip(knees, feet):
        d.line([(x, hip_y), knee, foot], fill=ink, width=lw, joint="curve")
        d.ellipse([foot[0] - 17 * scale, foot[1] - 9 * scale,
                   foot[0] + 20 * scale, foot[1] + 3], fill=ink)
    # torso (coloured coat)
    d.line([(x, sh_y), (x, hip_y)], fill=torso, width=int(34 * scale))
    d.line([(x, sh_y), (x, hip_y)], fill=_lerp(torso, (255, 255, 255), .18),
           width=max(4, int(9 * scale)))
    # arms by pose: (elbow, hand) each side, mirrored by flip
    sgn = -1 if flip else 1
    wave = math.sin(t * 9) * 16 * scale
    poses = {
        "idle": [(-58, 66, -66, 128), (58, 66, 66, 128)],
        "talk": [(-58, 62, -78, 104), (58, 58, 86, 84 + wave * .3)],
        "walk": [(-56, 64, -70 - swing * .7, 122), (56, 64, 70 + swing * .7, 122)],
        "run": [(-58, 52, -92, 84), (58, 52, 92, 84)],
        "sit": [(-56, 62, -72, 112), (56, 62, 72, 112)],
        "shrug": [(-66, 40, -96, 6), (66, 40, 96, 6)],
        "point": [(-58, 66, -66, 126), (70, 30, 132 * sgn, 12)],
        "up": [(-64, -34, -92, -104), (64, -34, 92, -104)],
        "cover": [(-40, -52, -20, -96), (40, -52, 20, -96)],
        "cross": [(-52, 46, 46, 78), (52, 46, -46, 78)],
        "wipe": [(-58, 66, -66, 126), (46, -44, 26, -92)],
        "wave": [(-58, 66, -66, 126), (66, -40, 96, -112 + wave)],
        "hold": [(-52, 58, -30, 104), (52, 58, 34, 104)],
        "palm": [(-58, 66, -66, 126), (68, 34, 104 * sgn, 30)],
        "think": [(-58, 66, -66, 126), (48, -30, 30, -84)],
    }
    for ex, ey, hx, hy in poses.get(pose, poses["idle"]):
        elbow = (x + ex * scale, sh_y + ey * scale)
        hand = (x + hx * scale, sh_y + hy * scale)
        d.line([(x, sh_y + 8 * scale), elbow, hand], fill=ink, width=lw,
               joint="curve")
        d.ellipse([hand[0] - 11 * scale, hand[1] - 11 * scale,
                   hand[0] + 11 * scale, hand[1] + 11 * scale], fill=(246, 205, 168))
    # head
    d.ellipse([head_c[0] - head_r, head_c[1] - head_r,
               head_c[0] + head_r, head_c[1] + head_r],
              fill=(250, 214, 178), outline=ink, width=max(4, int(6 * scale)))
    # hair
    if hair == "cap":
        d.pieslice([head_c[0] - head_r, head_c[1] - head_r - 6,
                    head_c[0] + head_r, head_c[1] + head_r * .55],
                   180, 360, fill=hc)
        d.rectangle([head_c[0], head_c[1] - head_r * .42,
                     head_c[0] + head_r * 1.25 * sgn, head_c[1] - head_r * .28],
                    fill=hc)
    elif hair in ("bun", "ponytail", "long"):
        d.pieslice([head_c[0] - head_r, head_c[1] - head_r - 4,
                    head_c[0] + head_r, head_c[1] + head_r * .7], 180, 360, fill=hc)
        if hair == "bun":
            d.ellipse([head_c[0] - 17 * scale, head_c[1] - head_r - 26 * scale,
                       head_c[0] + 17 * scale, head_c[1] - head_r + 8 * scale], fill=hc)
        else:
            d.line([(head_c[0] - head_r * .8 * sgn, head_c[1] - 8),
                    (head_c[0] - head_r * 1.05 * sgn,
                     head_c[1] + (120 if hair == "long" else 86) * scale)],
                   fill=hc, width=int(20 * scale))
    else:  # spiky / tuft
        for i in range(5):
            hx = head_c[0] + (i - 2) * 17 * scale
            d.polygon([(hx - 11 * scale, head_c[1] - head_r * .72),
                       (hx + 4 * scale, head_c[1] - head_r * 1.32),
                       (hx + 13 * scale, head_c[1] - head_r * .7)], fill=hc)
    # face: eyes, brows, mouth (flaps while speaking)
    blink = (t % 3.4) > 3.28
    for ex in (-17, 17):
        exx = head_c[0] + ex * scale
        eyy = head_c[1] - 4 * scale
        if blink or expr in ("soft",):
            d.line([exx - 8 * scale, eyy, exx + 8 * scale, eyy], fill=ink, width=4)
        elif expr == "shock":
            d.ellipse([exx - 8 * scale, eyy - 10 * scale, exx + 8 * scale,
                       eyy + 10 * scale], fill=(255, 255, 255), outline=ink, width=3)
            d.ellipse([exx - 3, eyy - 3, exx + 3, eyy + 3], fill=ink)
        else:
            d.ellipse([exx - 5.5 * scale, eyy - 8 * scale, exx + 5.5 * scale,
                       eyy + 8 * scale], fill=ink)
        brow_dy = {"angry": 10, "worry": -8, "sad": -6, "shock": -12}.get(expr, -2)
        d.line([exx - 10 * scale, eyy - 20 * scale + (brow_dy if ex < 0 else 0) * scale * .4,
                exx + 10 * scale, eyy - 20 * scale + (0 if ex < 0 else brow_dy) * scale * .4],
               fill=ink, width=4)
    my = head_c[1] + 22 * scale
    if speaking:
        open_h = (5 + abs(math.sin(t * 13)) * 13) * scale
        d.ellipse([head_c[0] - 13 * scale, my - open_h,
                   head_c[0] + 13 * scale, my + open_h], fill=(120, 44, 44))
    elif expr in ("smile", "grin", "soft", "smug"):
        d.arc([head_c[0] - 18 * scale, my - 16 * scale,
               head_c[0] + 18 * scale, my + 14 * scale], 15, 165, fill=ink, width=5)
    elif expr in ("sad", "worry", "nervous"):
        d.arc([head_c[0] - 16 * scale, my + 2 * scale,
               head_c[0] + 16 * scale, my + 30 * scale], 195, 345, fill=ink, width=5)
    elif expr == "shock":
        d.ellipse([head_c[0] - 10 * scale, my - 8 * scale,
                   head_c[0] + 10 * scale, my + 14 * scale], fill=(120, 44, 44))
    else:
        d.line([head_c[0] - 13 * scale, my, head_c[0] + 13 * scale, my],
               fill=ink, width=5)
    for cx in (-30, 30):  # blush
        d.ellipse([head_c[0] + cx * scale - 10, my - 8,
                   head_c[0] + cx * scale + 10, my + 6], fill=(244, 160, 140))
    return head_c

def draw_tell(d, kind, x, y, t):
    rng = _seeded(kind, int(t * 3))
    for i in range(14):
        px = x + rng.uniform(-95, 95)
        py = y - ((t * 46 + i * 23) % 130)
        r = rng.uniform(4, 10)
        if kind == "hearts":
            d.polygon([(px, py + r), (px - r, py - r * .4), (px, py - r * .1),
                       (px + r, py - r * .4)], fill=(244, 114, 140))
        elif kind in ("stars", "sparkles"):
            d.polygon([(px, py - r), (px + r * .3, py - r * .3), (px + r, py),
                       (px + r * .3, py + r * .3), (px, py + r),
                       (px - r * .3, py + r * .3), (px - r, py),
                       (px - r * .3, py - r * .3)], fill=(255, 214, 90))
        elif kind == "rain":
            d.line([px, py, px - 4, py + 18], fill=(150, 195, 240), width=3)
        elif kind == "coins":
            d.ellipse([px - r, py - r, px + r, py + r], fill=(250, 200, 70),
                      outline=(180, 130, 30), width=2)
        else:
            d.ellipse([px - r, py - r, px + r, py + r],
                      outline=(220, 240, 255), width=2)

def draw_ambient(d, kind, t):
    rng = _seeded(kind)
    for i in range(42):
        x = (rng.uniform(0, W) + t * (14 if kind == "leaves" else 5)) % W
        y = (rng.uniform(0, H) + t * (34 if kind in ("snow", "leaves") else -18)) % H
        r = rng.uniform(2.5, 6)
        col = {"snow": (245, 248, 255), "leaves": (216, 150, 80),
               "sparkles": (255, 222, 130), "bubbles": (190, 225, 245)}[kind]
        if kind == "bubbles":
            d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=2)
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=col)

def draw_prop(d, prop, x, y, t):
    if prop == "lantern":
        for r, a in ((86, 46), (54, 86)):
            d.ellipse([x - r, y - r, x + r, y + r],
                      fill=(255, 203, 134, a))
        d.rounded_rectangle([x - 24, y - 38, x + 24, y + 38], 10,
                            fill=(255, 196, 96), outline=(60, 44, 30), width=5)
        d.line([x, y - 38, x, y - 58], fill=(60, 44, 30), width=5)
    elif prop == "umbrella":
        d.pieslice([x - 150, y - 190, x + 150, y + 40], 180, 360, fill=(70, 130, 200))
        d.line([x, y - 190, x, y + 30], fill=(30, 30, 40), width=7)
    elif prop in ("phone", "book", "gift", "balloon", "flower", "teddy", "bag", "coin"):
        cols = {"phone": (40, 44, 60), "book": (180, 70, 60), "gift": (200, 80, 110),
                "balloon": (230, 90, 90), "flower": (240, 150, 180),
                "teddy": (170, 120, 80), "bag": (90, 140, 90), "coin": (250, 200, 70)}
        if prop == "balloon":
            d.ellipse([x - 34, y - 120, x + 34, y - 34], fill=cols[prop])
            d.line([x, y - 34, x + 8 * math.sin(t * 3), y], fill=(240, 240, 240), width=3)
        else:
            d.rounded_rectangle([x - 28, y - 40, x + 28, y + 26], 8, fill=cols[prop])

def wrap_caption(words, font, max_w, d):
    lines, cur = [], []
    for item in words:
        trial = cur + [item]
        width = sum(d.textlength(w + " ", font=font) for w, _, _ in trial)
        if cur and width > max_w:
            lines.append(cur); cur = [item]
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines[-2:]  # keep last two lines on screen

def draw_caption(d, beat, t):
    words = beat.get("words") or estimate_words(beat["text"], beat["start"], beat["dur"])
    font = _font(44)
    lines = wrap_caption(words, font, W - 110, d)
    line_h = 58
    box_h = line_h * len(lines) + 30
    y0 = H - 190 - box_h
    d.rounded_rectangle([34, y0, W - 34, y0 + box_h], 26, fill=(8, 10, 20))
    d.rounded_rectangle([34, y0, W - 34, y0 + box_h], 26,
                        outline=(255, 203, 134), width=3)
    for li, line in enumerate(lines):
        widths = [d.textlength(w, font=font) for w, _, _ in line]
        total = sum(widths) + 14 * (len(line) - 1)
        x = (W - total) / 2
        y = y0 + 14 + li * line_h
        for (word, ws, we), ww in zip(line, widths):
            active = ws <= t < we
            if active:
                d.rounded_rectangle([x - 8, y - 2, x + ww + 8, y + 52], 12,
                                    fill=(255, 196, 64))
            d.text((x, y), word, font=font,
                   fill=(24, 20, 12) if active else (248, 246, 240))
            x += ww + 14

_GRADIENTS, _VIGNETTE, _CAPTION_CACHE = {}, None, {}
def render_frame(script, t, total):
    beat = next((b for b in script["beats"]
                 if b["start"] - .3 <= t < b["start"] + b["dur"] + b["pad"]),
                script["beats"][-1])
    local = t - beat["start"]
    span = max(.1, beat["dur"] + beat["pad"])
    prog = max(0.0, min(1.0, local / span))
    mood = beat["mood"]
    if mood not in _GRADIENTS:
        _GRADIENTS[mood] = _gradient(mood)
    img = _GRADIENTS[mood].copy()
    d = ImageDraw.Draw(img, "RGBA")
    # camera: slow push-in on close cams, gentle pan otherwise
    cam = beat["cam"]
    zoom = 1.0 + (.16 * prog if cam.startswith(("cu", "push")) else .05 * prog)
    cam_x = (prog - .5) * (70 if cam.startswith("side") else 26)
    horizon = draw_set(d, beat, t, cam_x, zoom)
    chars = script["characters"] or {}
    ca, cb = chars.get("A") or {}, chars.get("B") or {}
    ground_y = horizon + 96
    scale = 1.12 * zoom
    speaking_a = beat["speak"] == "A" and 0 <= local < beat["dur"]
    ax = W * (.38 if beat["B"] else .5) - cam_x * .15
    head_a = draw_character(
        d, ax, ground_y, scale, beat["A"]["pose"], beat["A"]["e"],
        _hex(ca.get("torso"), (232, 163, 61)), ca.get("hair", "cap"),
        _hex(ca.get("hc"), (38, 50, 74)), t, speaking_a)
    head_b = None
    if beat["B"]:
        head_b = draw_character(
            d, W * .68 - cam_x * .15, ground_y, scale * .96,
            beat["B"]["pose"], beat["B"]["e"],
            _hex(cb.get("torso"), (77, 126, 168)), cb.get("hair", "bun"),
            _hex(cb.get("hc"), (28, 28, 34)), t + 1.7,
            beat["speak"] == "B" and 0 <= local < beat["dur"], flip=True)
    if beat["prop"] != "none":
        px = ax + (64 if beat["prop"] != "umbrella" else 0) * scale
        draw_prop(d, beat["prop"], px, ground_y - 168 * scale, t)
    if beat["ambient"]:
        draw_ambient(d, beat["ambient"], t)
    if beat["tell"] and local >= float(beat["tell"].get("at", .4)):
        head = head_b if beat["tell"].get("who") == "B" and head_b else head_a
        draw_tell(d, str(beat["tell"].get("kind", "sparkles")),
                  head[0], head[1] - 90 * scale, t)
    # cinematic finish: soft glow + vignette + letterbox-safe title
    glow = img.resize((W//6,H//6), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4)).resize((W,H), Image.BILINEAR)
    img = Image.blend(img, glow, .18)
    global _VIGNETTE
    if _VIGNETTE is None:
        v = Image.new("L", (W // 4, H // 4), 0)
        vd = ImageDraw.Draw(v)
        vd.ellipse([-W // 8, -H // 10, W // 4 + W // 8, H // 4 + H // 10], fill=255)
        _VIGNETTE = v.filter(ImageFilter.GaussianBlur(38)).resize((W, H))
    import numpy as _np
    global _VFACTOR
    try:
        factor = _VFACTOR
    except NameError:
        factor = _VFACTOR = (_np.asarray(_VIGNETTE, dtype=_np.float32) / 255.0)[..., None]
    arr = _np.asarray(img, dtype=_np.float32) * factor + _np.array([4,5,12], dtype=_np.float32) * (1-factor)
    img = Image.fromarray(arr.astype('uint8'))
    d = ImageDraw.Draw(img, "RGBA")
    if t < 2.4:  # title card
        font = _font(46)
        title = script["title"]
        tw = d.textlength(title, font=font)
        while tw > W - 90 and font.size > 26:
            font = _font(font.size - 4)
            tw = d.textlength(title, font=font)
        d.rounded_rectangle([(W - tw) / 2 - 26, 84, (W + tw) / 2 + 26, 168],
                            24, fill=(8, 10, 20, 205))
        d.text(((W - tw) / 2, 100), title, font=font, fill=(255, 222, 150))
    active = next((i for i,(_,ws,we) in enumerate(beat.get('words') or []) if ws <= t < we), -1)
    key = (id(beat), active)
    if key not in _CAPTION_CACHE:
        layer = Image.new('RGBA', (W,H), (0,0,0,0))
        draw_caption(ImageDraw.Draw(layer,'RGBA'), beat, t)
        if len(_CAPTION_CACHE) > 300: _CAPTION_CACHE.clear()
        _CAPTION_CACHE[key] = layer
    img.paste(_CAPTION_CACHE[key], (0,0), _CAPTION_CACHE[key])
    return img

_WORKER = {}
def _init_worker(script, fps, total):
    _WORKER.update(script=script, fps=fps, total=total)
def _frame_bytes(f):
    return render_frame(_WORKER["script"], f / _WORKER["fps"],
                        _WORKER["total"]).tobytes()

def render(script, out, use_tts=True, fps=FPS):
    # Last gate before pixels/TTS: even a direct render() caller cannot
    # produce an English stickman2d video.
    script = ensure_hindi_script(script)
    with tempfile.TemporaryDirectory(prefix="stickman2d-") as td:
        wav, total = build_audio(script, td, use_tts=use_tts)
        frames = int(total * fps)
        cmd = ["ffmpeg", "-v", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
               "-r", str(fps), "-i", "-", "-i", wav,
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
               "-af", "loudnorm=I=-14:TP=-1:LRA=11",
               "-shortest", "-movflags", "+faststart", out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        workers = max(1, min(4, int(os.environ.get("STICKMAN_WORKERS", os.cpu_count() or 1))))
        try:
            if workers > 1 and frames > fps * 4:
                from multiprocessing import Pool
                chunk = fps * 2
                with Pool(workers, initializer=_init_worker,
                          initargs=(script, fps, total)) as pool:
                    for start in range(0, frames, chunk * workers):
                        batch = list(range(start, min(frames, start + chunk * workers)))
                        for raw in pool.imap(_frame_bytes, batch):
                            proc.stdin.write(raw)
            else:
                for f in range(frames):
                    proc.stdin.write(render_frame(script, f / fps, total).tobytes())
        finally:
            proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg encode failed")
    size = os.path.getsize(out)
    print(f"[stickman2d] {out}: {total:.1f}s, {size / 1e6:.1f} MB, "
          f"{frames} frames")
    return {"out": out, "duration": total, "bytes": size, "frames": frames}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--script", help="story JSON (write_story.py output)")
    p.add_argument("--topic", default="", help="built-in topic: lantern|umbrella|bus")
    p.add_argument("--out", default="out-stickman2d.mp4")
    p.add_argument("--no-tts", action="store_true", help="silent narration (tests)")
    p.add_argument("--fps", type=int, default=FPS)
    p.add_argument("--dump-script", help="also write the used script JSON here")
    args = p.parse_args(argv)
    if args.script:
        with open(args.script, encoding="utf-8") as f:
            script = ensure_hindi_script(json.load(f), topic=args.topic)
    else:
        script = pick_builtin(args.topic)
    if args.dump_script:
        with open(args.dump_script, "w", encoding="utf-8") as f:
            json.dump(script, f, ensure_ascii=False, indent=1)
    render(script, args.out, use_tts=not args.no_tts, fps=args.fps)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
