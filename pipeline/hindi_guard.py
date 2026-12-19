#!/usr/bin/env python3
"""Hindi-only guard for stickman2d / fresh-story scripts (pure stdlib).

Bharat's rule: the stickman story is Hindi only. An English (or
Roman/Hinglish) fresh LLM story must never be rendered or sent to
Telegram. This module is the single validator used at every gate:

* ``write_story.py`` -- prompt enforcement + per-act/final validation,
  with a built-in Hindi fallback pool when every model fails the check;
* ``stickman2d.py`` -- an English ``--script`` is replaced by a built-in
  Hindi story before rendering;
* ``telegram_send.py`` -- last line of defence: a stickman2d send whose
  script is not Hindi is refused before anything reaches Telegram.

What counts as Hindi here: the title, the description (hashtags aside)
and *every* beat ``text`` must contain Devanagari and must contain no
Latin letters at all. Digits, punctuation and emoji are fine. JSON keys
and enum values stay English -- they are never checked. A ``lang`` field,
when present, must be ``hi``.
"""
import re
from datetime import date

# Strong, repeated instruction for fresh-story prompts. Kept here so
# write_story.py can attach it to the plan prompt AND every act prompt,
# not just once at the end of a long English spec (which is how an
# English story slipped through: the spec's own examples are English).
HINDI_ONLY_PROMPT = """
LANGUAGE -- HINDI ONLY, NON-NEGOTIABLE (this overrides every English
example above, including the "In this world" title example):
Write the title, the description and EVERY beat "text" in natural,
simple, everyday HINDI in Devanagari script only -- like a lively
storyteller talking to friends. Short punchy lines (5-10 words).
Use Hindi names in Devanagari (आरव, मीरा, कबीर, सिया).
The cold open / title hook should be like "इस दुनिया में, ..." in
Devanagari, never "In this world".
FORBIDDEN in title/description/beat text: English words, Roman-script
Hindi / Hinglish transliteration (e.g. "mera naam"), and Latin letters
of any kind. The ONLY Latin allowed anywhere is: JSON keys, enum values
(set, cam, mood, kind, voice, music, pose, e, speak, prop... exactly as
specified) and hashtags in the description (#shorts #hindistory).
Before answering, re-read every title/description/beat text: if any of
them contains a Latin letter or is not Devanagari Hindi, rewrite it in
Devanagari Hindi first. A script that is not Devanagari Hindi is
rejected automatically and thrown away.
"""

_LATIN = re.compile(r"[A-Za-z]")
_HASHTAG = re.compile(r"#[0-9A-Za-z_]+")
_URL = re.compile(r"https?://\S+")


def _devanagari_count(text):
    return sum(1 for c in text if "\u0900" <= c <= "\u097f")


def hindi_text_errors(label, text, required=True):
    """Errors for one user-visible string ([] means Hindi/Devanagari)."""
    text = "" if text is None else str(text)
    if not text.strip():
        return [f"{label}: empty"] if required else []
    # Hashtags/URLs may stay Latin; everything else may not.
    body = _URL.sub(" ", _HASHTAG.sub(" ", text))
    errors = []
    latin = _LATIN.findall(body)
    if latin:
        errors.append(
            f"{label}: Latin/English letters {''.join(latin[:12])!r} "
            f"in {text.strip()[:60]!r}")
    if _devanagari_count(body) < 2:
        errors.append(f"{label}: not Devanagari Hindi: {text.strip()[:60]!r}")
    return errors


def script_hindi_errors(script):
    """All Hindi-only violations in a story dict ([] means it may ship)."""
    if not isinstance(script, dict):
        return ["script: not a JSON object"]
    errors = []
    lang = script.get("lang")
    if lang is not None and str(lang).lower() not in ("hi", "hindi", "hin"):
        errors.append(f"lang: {lang!r} is not 'hi'")
    errors += hindi_text_errors("title", script.get("title"))
    errors += hindi_text_errors(
        "description", script.get("description"), required=False)
    beats = script.get("beats")
    if not isinstance(beats, list) or not beats:
        errors.append("beats: missing or empty")
        return errors
    for i, beat in enumerate(beats):
        text = beat.get("text") if isinstance(beat, dict) else None
        errors += hindi_text_errors(f"beat {i + 1} text", text)
    return errors


def is_hindi_script(script):
    return not script_hindi_errors(script)


def assert_hindi_script(script):
    """Raise ValueError (with every violation) unless Hindi-only."""
    errors = script_hindi_errors(script)
    if errors:
        raise ValueError(
            "Hindi-only check failed (English/non-Devanagari story "
            "rejected): " + "; ".join(errors[:8]))
    return script


# --- Built-in Hindi fallback pool -------------------------------------
# Used when a fresh story cannot be produced in Hindi (every model
# English/quota-failed). Original lines, 30 beats so write_story's
# 28-90 beat validation passes too; enums rotate through values every
# renderer in this repo accepts. stickman2d additionally has its own
# BUILTIN pool (lantern/umbrella/bus) for the render-side fallback.
_FALLBACK_LINES = [
    "इस दुनिया में, हर झूठ पर सिर के ऊपर बादल बन जाता था।",
    "आरव को झूठ बोलने की बुरी आदत थी।",
    "एक सुबह बादल ने उसकी किताब भिगो दी।",
    "मीरा हँसी, अब सच बोलकर दिखाओ!",
    "आरव ने कहा, मैं बिल्कुल नहीं डरता।",
    "तुरंत एक और बादल गरज उठा।",
    "स्कूल में सब उसके बादल देखने लगे।",
    "टीचर ने पूछा, गृहकार्य कहाँ है?",
    "आरव चुप रहा, झूठ नहीं बोला।",
    "बादल थोड़ा छोटा हो गया।",
    "मीरा बोली, देखा, सच काम करता है!",
    "फिर आरव ने दोस्त से माफ़ी माँगी।",
    "उसने टूटी हुई पतंग की बात बताई।",
    "दोस्त मुस्कुराया, कोई बात नहीं भाई।",
    "बादल से हलकी धूप झाँकने लगी।",
    "लेकिन सबसे बड़ा झूठ बाकी था।",
    "आरव ने बहन की गुल्लक तोड़ी थी।",
    "वह बात वह महीनों छिपा रहा था।",
    "रात को बादल फिर बड़ा हो गया।",
    "बारिश ने उसकी खिड़की खटखटाई।",
    "आरव उठा और बहन के पास गया।",
    "उसने सारी बात सच-सच बता दी।",
    "बहन पहले चुप रही, फिर मुस्कुराई।",
    "उसने कहा, सच बताया, यही बड़ी बात है।",
    "बादल फटकर इंद्रधनुष बन गया।",
    "पूरे मोहल्ले ने वह रंग देखा।",
    "मीरा बोली, अब बादल कहाँ गया?",
    "आरव हँसा, सच के सामने टिक नहीं पाया।",
    "उस दिन से झूठ उसके पास नहीं आया।",
    "कभी-कभी सच ही सबसे बड़ी धूप होता है।",
]
_SETS = ["street", "class", "square", "rooftop", "bed"]
_MOODS = ["day", "dusk", "rainnight", "night", "storm"]
_CAMS = ["wide", "medA", "cuA", "pushA", "lowA", "side", "cuB", "medB", "high"]
_POSES = ["talk", "walk", "point", "shrug", "up", "hold", "wave", "think"]
_EXPRS = ["neutral", "worry", "shock", "smile", "sad", "grin", "soft", "determined"]
_MUSIC = ["warm", "quirky", "rainy", "lull", "sunny", "epic"]


def fallback_hindi_script():
    """One complete Hindi story from the pool (rotates nothing: the pool
    is a safety net, freshness comes from the LLM path)."""
    beats = []
    for i, text in enumerate(_FALLBACK_LINES):
        speak_b = i % 5 == 3
        beats.append({
            "text": text,
            "voice": "m" if speak_b else "n",
            "set": _SETS[i % len(_SETS)],
            "mood": _MOODS[i % len(_MOODS)],
            "cam": _CAMS[i % len(_CAMS)],
            "A": {"pose": _POSES[i % len(_POSES)],
                  "e": _EXPRS[i % len(_EXPRS)]},
            "B": {"pose": _POSES[(i + 3) % len(_POSES)],
                  "e": _EXPRS[(i + 2) % len(_EXPRS)]},
            "speak": "B" if speak_b else "A",
            "tell": {"who": "A", "kind": "rain", "at": 0.4},
            "ambient": "sparkles" if i % 4 == 0 else None,
            "prop": "book" if i == 2 else "none",
            "sfx": [[0.3, "chime"]] if i % 6 == 5 else [],
            "music": _MUSIC[i % len(_MUSIC)],
            "pad": 0.3,
        })
    return {
        "title": "इस दुनिया में झूठ वाला बादल ☁️",
        "description": "हर झूठ पर बादल बनता था, फिर आरव ने सच बोलना "
                       "सीखा।\n#hindi #story #stickman #animation",
        "tags": ["hindi story", "stickman"],
        "lang": "hi",
        "characters": {
            "A": {"torso": "#e8a33d", "hair": "cap", "hc": "#26324a"},
            "B": {"torso": "#4d7ea8", "hair": "bun", "hc": "#1c1c22"},
        },
        "beats": beats,
        # Provenance only (never rendered/spoken): lets logs and the
        # used-script artifact show the fallback pool was used.
        "_fallback": f"hindi-pool {date.today().isoformat()}",
    }
