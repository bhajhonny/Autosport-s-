#!/usr/bin/env python3
"""Blue-cat Hindi dialogue format (~50s), original art and lines.

A slapstick cat-and-bugs cartoon in the broad dialogue-comedy format:
one original blue cat (``नीलू``) trades Hindi lines with three original
mischievous beetles.  No narrator -- every beat is spoken by a character
(cat = hi-IN-MadhurNeural via voice ``n``, beetles = hi-IN-SwaraNeural
via voice ``m`` in stickman2d's voice map).  No third-party character,
name, drawing, music or audio is used; the cat/beetle art below is drawn
from scratch with PIL.

Rendering reuses ``pipeline/stickman2d.py`` unchanged (parallax sets,
word-highlight Devanagari captions, edge-tts timeline, synth music/SFX,
720x1280@24fps, Hindi-only gate).  The only hook is the character
``hair`` field, which stickman2d passes through to ``draw_character``:
``hair="cat"`` draws the blue cat, ``hair="bugs"`` draws the three
beetles, anything else falls through to the original stickman.  Props
``fish``/``cheese``/``milk`` are added the same way via ``draw_prop``.

Usage:
  python3 pipeline/cat_dialogue.py --check            # validate scripts
  python3 pipeline/cat_dialogue.py --out out-cat.mp4  # daily rotation
  python3 pipeline/cat_dialogue.py --topic machhli --out out.mp4 \
      --dump-script used-script.json
Telegram delivery is pipeline/telegram_send.py --style cat_dialogue
(Hindi-gated there too, caption ends with the Repo: line).  Draft only:
nothing here publishes anywhere.
"""
import argparse
import json
import math
import os
import re
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# stickman2d's silent-beat estimate is 0.42s/word; edge-tts Hindi at
# +8% lands close to that, so scripts are sized with the same ruler.
WORD_SECONDS = 0.42
TARGET_MIN, TARGET_MAX = 45.0, 55.0
CAT_BLUE = (58, 123, 213)
BUG_COLOURS = ((88, 178, 92), (240, 150, 60), (150, 110, 210))

_SETS = {"square", "class", "bed", "street", "tower", "forest",
         "rooftop", "beach"}
_MOODS = {"day", "dusk", "night", "rainnight", "storm"}
_POSES = {"idle", "talk", "walk", "sit", "shrug", "point", "up", "cover",
          "cross", "wipe", "wave", "hold", "palm", "think", "run"}
_EXPRS = {"neutral", "smile", "sad", "worry", "nervous", "shock",
          "angry", "determined", "smug", "deadpan", "soft", "grin"}
_DEVANAGARI = re.compile(r"[\u0900-\u097f]")
_LATIN = re.compile(r"[A-Za-z]")


def _line(speaker, text, set="square", mood="day", pose="talk",
          expr="neutral", other_pose="idle", other_expr="neutral",
          prop="none", sfx=None, music="quirky", tell=None,
          ambient=None, cam="medA", pad=0.15):
    """One spoken line.  Both characters are always on screen; the
    non-speaker reacts (pose/expr) while the speaker's mouth flaps."""
    a = {"pose": pose if speaker == "A" else other_pose,
         "e": expr if speaker == "A" else other_expr}
    b = {"pose": pose if speaker == "B" else other_pose,
         "e": expr if speaker == "B" else other_expr}
    beat = {"text": text, "voice": "n" if speaker == "A" else "m",
            "set": set, "mood": mood, "cam": cam, "A": a, "B": b,
            "speak": speaker, "music": music, "pad": pad, "prop": prop}
    if tell:
        beat["tell"] = {"who": speaker, "kind": tell, "at": 0.4}
    if ambient:
        beat["ambient"] = ambient
    if sfx:
        beat["sfx"] = [[0.3, sfx]]
    return beat


_CHARACTERS = {
    "A": {"torso": "#3a7bd5", "hair": "cat", "hc": "#2b5ea8"},
    "B": {"torso": "#58b25c", "hair": "bugs", "hc": "#2e6b34"},
}

SCRIPTS = [
    {"topic": "machhli", "lang": "hi",
     "title": "नीलू की मछली कहाँ गई 🐟",
     "description": "नीली बिल्ली नीलू और तीन शरारती कीड़े, मछली की "
                    "खोज में हँसी का तूफ़ान।\n"
                    "#hindi #cartoon #cat #comedy #animation",
     "characters": _CHARACTERS,
     "beats": [
        _line("A", "मेरी मछली कहाँ गई, फ्रिज खाली है!",
              mood="day", pose="cover", expr="shock",
              other_pose="shrug", other_expr="smug", prop="fish",
              sfx="cloudpop", music="tense"),
        _line("B", "हमने नहीं ली, बस खुशबू सूँघ रहे थे!",
              pose="palm", expr="nervous", other_pose="cross",
              other_expr="angry"),
        _line("A", "तुम्हारे सींगों पर मछली की खुशबू है!",
              pose="point", expr="angry", other_pose="cover",
              other_expr="shock", sfx="scratch"),
        _line("B", "खुशबू हवा से आई होगी, हम बिल्कुल निर्दोष हैं!",
              pose="shrug", expr="smug", other_pose="think",
              other_expr="deadpan"),
        _line("A", "फ्रिज के पास ये छोटे निशान किसके हैं?",
              pose="point", expr="determined", other_pose="wipe",
              other_expr="nervous", cam="cuA"),
        _line("B", "वो चींटियों की बारात थी, ढोल बज रहा था!",
              pose="wave", expr="grin", other_pose="idle",
              other_expr="shock", sfx="chime", music="sunny"),
        _line("A", "बारात में मेरी मछली भी नाच रही थी क्या?",
              pose="shrug", expr="deadpan", other_pose="idle",
              other_expr="nervous"),
        _line("B", "ठीक है, आधी मछली हमने खाई, आधी अभी बची है!",
              pose="talk", expr="sad", other_pose="up",
              other_expr="shock", sfx="boom"),
        _line("A", "बची हुई मछली कहाँ छिपाई है, जल्दी बताओ मुझे!",
              pose="run", expr="angry", other_pose="cover",
              other_expr="shock", music="tense"),
        _line("B", "तुम्हारी टोपी के नीचे, तुम गहरी नींद में थे!",
              pose="point", expr="grin", other_pose="cover",
              other_expr="shock", tell="sparkles"),
        _line("A", "अरे वाह, मछली तो सच में मेरी टोपी में है!",
              pose="up", expr="grin", other_pose="wave",
              other_expr="grin", prop="fish", sfx="chime",
              music="sunny"),
        _line("B", "अब हमें भी एक छोटा-सा टुकड़ा मिलेगा क्या?",
              pose="hold", expr="soft", other_pose="talk",
              other_expr="smile"),
        _line("A", "मिलेगा, क्योंकि सच बोलने वालों को हिस्सा मिलता है!",
              pose="talk", expr="smile", other_pose="up",
              other_expr="grin", tell="hearts", music="warm"),
        _line("B", "जय हो नीलू, कल फिर ताज़ी मछली लाना!",
              pose="wave", expr="grin", other_pose="wave",
              other_expr="grin", sfx="chime", pad=0.6),
     ]},
    {"topic": "doodh", "lang": "hi",
     "title": "दूध की नाव और तीन कीड़े 🥛",
     "description": "दूध के कटोरे में नाव चलाने निकले तीन कीड़े, "
                    "और नीलू की नींद उड़ गई।\n"
                    "#hindi #cartoon #cat #comedy #animation",
     "characters": _CHARACTERS,
     "beats": [
        _line("A", "मेरा दूध का कटोरा हिल क्यों रहा है?",
              set="bed", mood="night", pose="think", expr="worry",
              other_pose="idle", other_expr="smug", prop="milk",
              music="lull"),
        _line("B", "हम दूध में नाव चला रहे हैं, मज़ा आ रहा है!",
              set="bed", mood="night", pose="wave", expr="grin",
              other_pose="cover", other_expr="shock", sfx="drop"),
        _line("A", "नाव चलानी है तो तालाब जाओ, कटोरा छोड़ो!",
              set="bed", mood="night", pose="point", expr="angry",
              other_pose="shrug", other_expr="smug"),
        _line("B", "तालाब दूर है, तुम्हारा कटोरा पास है!",
              pose="shrug", expr="grin", other_pose="cross",
              other_expr="angry", music="quirky"),
        _line("A", "अभी मैं कटोरा उठा लूँगा, फिर गिरोगे तुम!",
              pose="hold", expr="determined", other_pose="cover",
              other_expr="shock", prop="milk", sfx="whoosh"),
        _line("B", "रुको रुको, हमारी नाव पत्ते की है, डूब जाएगी!",
              pose="palm", expr="shock", other_pose="idle",
              other_expr="deadpan"),
        _line("A", "पहले बताओ, मलाई कौन खा गया चुपके से?",
              pose="point", expr="angry", other_pose="wipe",
              other_expr="nervous", cam="cuA"),
        _line("B", "मलाई तो लहरों में घुल गई, हमने नहीं खाई!",
              pose="talk", expr="nervous", other_pose="think",
              other_expr="deadpan", ambient="bubbles"),
        _line("A", "तुम्हारे मुँह पर सफ़ेद मूँछें किसकी हैं फिर?",
              pose="shrug", expr="smug", other_pose="cover",
              other_expr="shock", sfx="scratch"),
        _line("B", "पकड़े गए! मलाई बहुत मीठी थी, रहा नहीं गया!",
              pose="cover", expr="sad", other_pose="talk",
              other_expr="smile"),
        _line("A", "ठीक है, आज से दूध हम सब बाँटकर पिएँगे!",
              pose="talk", expr="smile", other_pose="up",
              other_expr="grin", tell="hearts", music="warm"),
        _line("B", "सच में? तो कल नाव के लिए बड़ा कटोरा लाना!",
              pose="up", expr="grin", other_pose="wave",
              other_expr="grin", sfx="chime", music="sunny"),
        _line("A", "बड़ा कटोरा मिलेगा, पर नाव सिर्फ़ पानी में चलेगी!",
              pose="point", expr="grin", other_pose="wave",
              other_expr="grin", pad=0.6),
     ]},
    {"topic": "ghanti", "lang": "hi",
     "title": "घड़ी की घंटी किसने छिपाई ⏰",
     "description": "सुबह की घंटी गायब, नीलू परेशान, और कीड़ों की "
                    "नई शरारत सामने आई।\n"
                    "#hindi #cartoon #cat #comedy #animation",
     "characters": _CHARACTERS,
     "beats": [
        _line("A", "आज घंटी क्यों नहीं बजी, मैं देर से उठा!",
              set="bed", mood="dusk", pose="cover", expr="shock",
              other_pose="idle", other_expr="smug", sfx="cloudpop",
              music="tense"),
        _line("B", "घंटी तो हमने छिपा दी, तुम बहुत सोते हो!",
              set="bed", mood="dusk", pose="shrug", expr="grin",
              other_pose="cross", other_expr="angry"),
        _line("A", "मुझे स्कूल जाना था, तुमने ये क्या किया?",
              pose="point", expr="angry", other_pose="cover",
              other_expr="nervous"),
        _line("B", "स्कूल में आज छुट्टी है, पहले कैलेंडर तो देखो!",
              pose="point", expr="smug", other_pose="think",
              other_expr="shock", tell="sparkles", music="quirky"),
        _line("A", "अरे हाँ, आज तो रविवार है, मैं भूल गया!",
              pose="cover", expr="grin", other_pose="wave",
              other_expr="grin", sfx="chime", music="sunny"),
        _line("B", "हमने सोचा, आज तुम्हें आराम से सोने देते हैं!",
              pose="talk", expr="soft", other_pose="sit",
              other_expr="soft"),
        _line("A", "पर घंटी छिपाई कहाँ है, वो तो बताओ!",
              pose="think", expr="worry", other_pose="idle",
              other_expr="smug", cam="cuA"),
        _line("B", "घंटी तुम्हारे तकिए के नीचे है, दबाकर देखो!",
              pose="point", expr="grin", other_pose="hold",
              other_expr="shock"),
        _line("A", "वाह, घंटी मिल गई, पर ये बज क्यों रही है?",
              pose="hold", expr="shock", other_pose="cover",
              other_expr="grin", sfx="heartbeat", music="tense"),
        _line("B", "हमने उसका समय अभी का कर दिया था!",
              pose="wave", expr="grin", other_pose="cover",
              other_expr="shock"),
        _line("A", "तुम तीनों कभी नहीं सुधरोगे, ये पक्का है!",
              pose="shrug", expr="deadpan", other_pose="shrug",
              other_expr="grin"),
        _line("B", "सुधर गए तो तुम्हारी सुबह बोरिंग हो जाएगी!",
              pose="talk", expr="grin", other_pose="talk",
              other_expr="smile", tell="hearts", music="warm"),
        _line("A", "सच कहा, चलो अब सब मिलकर नाश्ता करते हैं!",
              pose="wave", expr="grin", other_pose="up",
              other_expr="grin", sfx="chime", pad=0.6),
     ]},
    {"topic": "patang", "lang": "hi",
     "title": "पतंग, पेड़ और तीन दोस्त 🪁",
     "description": "पेड़ पर अटकी पतंग, नीलू की कोशिश और कीड़ों "
                    "की छोटी-सी मदद।\n"
                    "#hindi #cartoon #cat #comedy #animation",
     "characters": _CHARACTERS,
     "beats": [
        _line("A", "मेरी पतंग पेड़ पर अटक गई, अब क्या करूँ?",
              set="forest", mood="day", pose="cover", expr="sad",
              other_pose="idle", other_expr="neutral",
              ambient="leaves", music="lull"),
        _line("B", "हम पेड़ पर चढ़कर पतंग उतार देते हैं!",
              set="forest", mood="day", pose="up", expr="grin",
              other_pose="idle", other_expr="shock"),
        _line("A", "तुम इतने छोटे हो, डोर कैसे खींचोगे?",
              set="forest", mood="day", pose="shrug", expr="worry",
              other_pose="cross", other_expr="smug"),
        _line("B", "छोटे हैं तो क्या, हम तीन हैं, ताक़त तीन गुनी!",
              pose="talk", expr="determined", other_pose="think",
              other_expr="smile", music="quirky"),
        _line("A", "ठीक है, पर संभलकर चढ़ना, गिर मत जाना!",
              set="forest", pose="palm", expr="worry",
              other_pose="run", other_expr="grin", sfx="whoosh"),
        _line("B", "हम पहुँच गए, पतंग की डोर मिल गई है!",
              set="forest", pose="wave", expr="grin",
              other_pose="up", other_expr="grin", tell="sparkles"),
        _line("A", "डोर धीरे से छोड़ो, पतंग फटनी नहीं चाहिए!",
              set="forest", pose="hold", expr="nervous",
              other_pose="hold", other_expr="determined",
              cam="cuA"),
        _line("B", "डोर छोड़ दी, पतंग नीचे आ रही है!",
              pose="point", expr="grin", other_pose="run",
              other_expr="shock", sfx="riser", music="sunny"),
        _line("A", "पकड़ ली! मेरी पतंग बिल्कुल सही सलामत है!",
              pose="up", expr="grin", other_pose="wave",
              other_expr="grin", sfx="chime", tell="stars"),
        _line("B", "अब हमें भी पतंग उड़ाना सिखाओगे क्या?",
              pose="hold", expr="soft", other_pose="talk",
              other_expr="smile"),
        _line("A", "ज़रूर, तुम डोर पकड़ो, मैं पतंग उड़ाता हूँ!",
              set="rooftop", mood="dusk", pose="talk", expr="grin",
              other_pose="hold", other_expr="grin", music="warm"),
        _line("B", "वाह, पतंग आसमान में कितनी ऊँची उड़ रही है!",
              set="rooftop", mood="dusk", pose="up", expr="grin",
              other_pose="wave", other_expr="grin",
              ambient="sparkles"),
        _line("A", "दोस्त छोटे हों या बड़े, मदद हमेशा बड़ी होती है!",
              set="rooftop", mood="dusk", pose="wave", expr="smile",
              other_pose="wave", other_expr="grin", tell="hearts",
              pad=0.6),
     ]},
]


def estimate_duration(script):
    """Estimated seconds: speech at WORD_SECONDS/word + pads + the
    renderer's 0.35s head and 0.7s tail (stickman2d.build_audio)."""
    words = sum(len(b["text"].split()) for b in script["beats"])
    pads = sum(float(b.get("pad") or 0) for b in script["beats"])
    return words * WORD_SECONDS + pads + 1.05


def validate_script(script):
    """Return a list of errors (empty = renderable dialogue script)."""
    errors = []
    if script.get("lang") != "hi":
        errors.append("lang must be 'hi'")
    for label in ("title", "description"):
        text = str(script.get(label) or "")
        body = re.sub(r"#[0-9A-Za-z_]+", "", text)
        if not _DEVANAGARI.search(body):
            errors.append(f"{label}: no Devanagari Hindi")
        if _LATIN.search(body):
            errors.append(f"{label}: Latin letters outside hashtags")
    beats = script.get("beats") or []
    if not 10 <= len(beats) <= 16:
        errors.append(f"beats: {len(beats)} not in 10..16")
    speakers = []
    for i, b in enumerate(beats):
        text = str(b.get("text") or "")
        if not _DEVANAGARI.search(text) or _LATIN.search(text):
            errors.append(f"beat {i}: not Devanagari Hindi dialogue")
        if b.get("speak") not in ("A", "B"):
            errors.append(f"beat {i}: speak must be A or B (no narrator)")
        else:
            speakers.append(b["speak"])
            want_voice = "n" if b["speak"] == "A" else "m"
            if b.get("voice") != want_voice:
                errors.append(f"beat {i}: voice/speaker mismatch")
        if b.get("set") not in _SETS or b.get("mood") not in _MOODS:
            errors.append(f"beat {i}: unknown set/mood")
        for who in ("A", "B"):
            cast = b.get(who) or {}
            if cast.get("pose") not in _POSES or \
                    cast.get("e") not in _EXPRS:
                errors.append(f"beat {i}: unknown {who} pose/expr")
    for who in ("A", "B"):
        if speakers.count(who) < 5:
            errors.append(f"speaker {who}: only "
                          f"{speakers.count(who)} lines")
    if any(x == y for x, y in zip(speakers, speakers[1:])):
        errors.append("dialogue must alternate cat/beetles each line")
    chars = script.get("characters") or {}
    if (chars.get("A") or {}).get("hair") != "cat":
        errors.append("character A must be the blue cat (hair='cat')")
    if (chars.get("B") or {}).get("hair") != "bugs":
        errors.append("character B must be the beetles (hair='bugs')")
    dur = estimate_duration(script) if beats else 0
    if not TARGET_MIN <= dur <= TARGET_MAX:
        errors.append(f"estimated duration {dur:.1f}s not in "
                      f"{TARGET_MIN:.0f}..{TARGET_MAX:.0f}s")
    return errors


def pick_script(topic="", today=None):
    """Built-in script by topic, else daily rotation."""
    if topic:
        for script in SCRIPTS:
            if topic.strip().lower() == script["topic"]:
                return script
        raise ValueError(f"unknown topic {topic!r}; choices: "
                         + ", ".join(s["topic"] for s in SCRIPTS))
    idx = (today or date.today()).toordinal() % len(SCRIPTS)
    return SCRIPTS[idx]


# ---------------- original PIL art: blue cat + three beetles --------
def _arm(d, shoulder, elbow, hand, colour, lw, paw=(255, 255, 255)):
    d.line([shoulder, elbow, hand], fill=colour, width=lw, joint="curve")
    d.ellipse([hand[0] - lw * .75, hand[1] - lw * .75,
               hand[0] + lw * .75, hand[1] + lw * .75], fill=paw)


def draw_blue_cat(d, x, ground_y, scale, pose, expr, t, speaking,
                  flip=False):
    """Original blue cat: round head, triangle ears, cream muzzle and
    belly, striped tail, white paws.  Returns the head centre."""
    sgn = -1 if flip else 1
    bounce = abs(math.sin(t * (9 if pose == "run" else 6))) * 14 * scale \
        if pose in ("walk", "run") else math.sin(t * 2.4) * 3 * scale
    hip_y = ground_y - (92 if pose == "sit" else 132) * scale - bounce
    sh_y = hip_y - 104 * scale
    head_r = 52 * scale
    head = (x, sh_y - head_r - 6 * scale)
    ink = (22, 30, 52)
    lw = max(8, int(15 * scale))
    # striped tail, curling up behind the body
    sway = math.sin(t * 3.2) * 10 * scale
    p0 = (x - 36 * scale * sgn, hip_y + 22 * scale)
    p1 = (x - 118 * scale * sgn, hip_y + 40 * scale)
    p2 = (x - 122 * scale * sgn, hip_y - 62 * scale + sway)
    tail = [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0]
             + u ** 2 * p2[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1]
             + u ** 2 * p2[1]) for u in
            (i / 14 for i in range(15))]
    d.line(tail, fill=CAT_BLUE, width=int(16 * scale), joint="curve")
    for fx, fy in (tail[7], tail[-1]):
        d.ellipse([fx - 9 * scale, fy - 9 * scale, fx + 9 * scale,
                   fy + 9 * scale], fill=(43, 94, 168))
    # legs + white feet
    swing = math.sin(t * 8) * 30 * scale if pose in ("walk", "run") else 0
    feet = [(x - 34 * scale + swing, ground_y),
            (x + 34 * scale - swing, ground_y - abs(swing) * .3)]
    if pose == "sit":
        feet = [(x - 52 * scale, ground_y), (x + 52 * scale, ground_y)]
    for foot in feet:
        d.line([(x, hip_y), ((x + foot[0]) / 2, (hip_y + ground_y) / 2),
                foot], fill=CAT_BLUE, width=lw, joint="curve")
        d.ellipse([foot[0] - 20 * scale, foot[1] - 11 * scale,
                   foot[0] + 22 * scale, foot[1] + 3],
                  fill=(255, 255, 255), outline=ink, width=3)
    # body + cream belly
    d.ellipse([x - 52 * scale, sh_y - 16 * scale, x + 52 * scale,
               hip_y + 34 * scale], fill=CAT_BLUE, outline=ink, width=4)
    d.ellipse([x - 30 * scale, sh_y + 22 * scale, x + 30 * scale,
               hip_y + 26 * scale], fill=(250, 240, 220))
    # arms by pose: (elbow, hand) offsets from the shoulder
    wave = math.sin(t * 9) * 15 * scale
    poses = {
        "idle": [(-62, 58, -72, 118), (62, 58, 72, 118)],
        "talk": [(-62, 54, -84, 96), (62, 50, 92, 74 + wave * .3)],
        "walk": [(-60, 56, -76 - swing * .6, 112),
                 (60, 56, 76 + swing * .6, 112)],
        "run": [(-62, 44, -98, 76), (62, 44, 98, 76)],
        "sit": [(-60, 54, -78, 104), (60, 54, 78, 104)],
        "shrug": [(-70, 34, -102, 0), (70, 34, 102, 0)],
        "point": [(-62, 58, -72, 118), (74, 24, 140 * sgn, 6)],
        "up": [(-68, -38, -98, -112), (68, -38, 98, -112)],
        "cover": [(-42, -56, -22, -104), (42, -56, 22, -104)],
        "cross": [(-56, 40, 48, 72), (56, 40, -48, 72)],
        "wipe": [(-62, 58, -72, 118), (48, -48, 28, -100)],
        "wave": [(-62, 58, -72, 118), (70, -44, 102, -120 + wave)],
        "hold": [(-56, 52, -32, 98), (56, 52, 36, 98)],
        "palm": [(-62, 58, -72, 118), (72, 28, 110 * sgn, 24)],
        "think": [(-62, 58, -72, 118), (50, -34, 32, -92)],
    }
    for ex, ey, hx, hy in poses.get(pose, poses["idle"]):
        _arm(d, (x, sh_y + 6 * scale),
             (x + ex * scale, sh_y + ey * scale),
             (x + hx * scale, sh_y + hy * scale), CAT_BLUE, lw)
    # ears (triangle, pink inner)
    for side in (-1, 1):
        ex = head[0] + side * 34 * scale
        d.polygon([(ex - 24 * scale, head[1] - 30 * scale),
                   (ex + side * 6 * scale, head[1] - 86 * scale),
                   (ex + 26 * scale, head[1] - 26 * scale)],
                  fill=CAT_BLUE, outline=ink)
        d.polygon([(ex - 12 * scale, head[1] - 34 * scale),
                   (ex + side * 4 * scale, head[1] - 68 * scale),
                   (ex + 14 * scale, head[1] - 32 * scale)],
                  fill=(244, 160, 180))
    # head, muzzle, nose, whiskers
    d.ellipse([head[0] - head_r, head[1] - head_r, head[0] + head_r,
               head[1] + head_r], fill=CAT_BLUE, outline=ink,
              width=max(4, int(6 * scale)))
    d.ellipse([head[0] - 34 * scale, head[1] + 8 * scale,
               head[0] + 34 * scale, head[1] + 46 * scale],
              fill=(250, 240, 220))
    d.polygon([(head[0] - 9 * scale, head[1] + 12 * scale),
               (head[0] + 9 * scale, head[1] + 12 * scale),
               (head[0], head[1] + 22 * scale)], fill=(232, 110, 140))
    for side in (-1, 1):
        for dy in (14, 24, 34):
            d.line([head[0] + side * 26 * scale, head[1] + dy * scale,
                    head[0] + side * 72 * scale,
                    head[1] + (dy - 6) * scale],
                   fill=(240, 245, 255), width=3)
    # eyes / brows / mouth (flaps while speaking)
    blink = (t % 3.6) > 3.46
    for ex in (-19, 19):
        exx, eyy = head[0] + ex * scale, head[1] - 10 * scale
        if blink or expr == "soft":
            d.line([exx - 9 * scale, eyy, exx + 9 * scale, eyy],
                   fill=ink, width=4)
        elif expr == "shock":
            d.ellipse([exx - 10 * scale, eyy - 13 * scale,
                       exx + 10 * scale, eyy + 13 * scale],
                      fill=(255, 255, 255), outline=ink, width=3)
            d.ellipse([exx - 3, eyy - 3, exx + 3, eyy + 3], fill=ink)
        else:
            d.ellipse([exx - 7 * scale, eyy - 11 * scale,
                       exx + 7 * scale, eyy + 11 * scale],
                      fill=(255, 255, 255), outline=ink, width=2)
            d.ellipse([exx - 3.5 * scale, eyy - 7 * scale,
                       exx + 3.5 * scale, eyy + 7 * scale], fill=ink)
        brow = {"angry": 9, "worry": -8, "sad": -6,
                "shock": -12}.get(expr, -2)
        d.line([exx - 11 * scale,
                eyy - 24 * scale + (brow if ex < 0 else 0) * scale * .4,
                exx + 11 * scale,
                eyy - 24 * scale + (0 if ex < 0 else brow) * scale * .4],
               fill=ink, width=4)
    my = head[1] + 34 * scale
    if speaking:
        open_h = (4 + abs(math.sin(t * 13)) * 11) * scale
        d.ellipse([head[0] - 12 * scale, my - open_h,
                   head[0] + 12 * scale, my + open_h],
                  fill=(120, 44, 44))
    elif expr in ("smile", "grin", "soft", "smug"):
        d.arc([head[0] - 17 * scale, my - 15 * scale,
               head[0] + 17 * scale, my + 13 * scale], 15, 165,
              fill=ink, width=5)
    elif expr in ("sad", "worry", "nervous"):
        d.arc([head[0] - 15 * scale, my + 2 * scale,
               head[0] + 15 * scale, my + 28 * scale], 195, 345,
              fill=ink, width=5)
    elif expr == "shock":
        d.ellipse([head[0] - 9 * scale, my - 8 * scale,
                   head[0] + 9 * scale, my + 13 * scale],
                  fill=(120, 44, 44))
    else:
        d.line([head[0] - 12 * scale, my, head[0] + 12 * scale, my],
               fill=ink, width=5)
    return head


def draw_bugs(d, x, ground_y, scale, pose, expr, t, speaking,
              flip=False):
    """Three original beetles (green/orange/purple), big eyes, wiggly
    antennae and legs.  The middle one is the speaker.  Returns its
    head centre."""
    ink = (26, 24, 34)
    hop = abs(math.sin(t * 7)) * 16 * scale \
        if pose in ("up", "wave", "run") else math.sin(t * 3) * 3 * scale
    heads = []
    for i, colour in enumerate(BUG_COLOURS):
        bx = x + (i - 1) * 92 * scale
        by = ground_y - 74 * scale - hop * (1 if i == 1 else .55) \
            - (10 * scale if i != 1 else 0)
        r = (46 if i == 1 else 38) * scale
        # legs
        for leg in (-1, 0, 1):
            wig = math.sin(t * 11 + i + leg) * 8 * scale
            d.line([(bx + leg * 22 * scale, by + r * .7),
                    (bx + leg * 34 * scale + wig, ground_y)],
                   fill=ink, width=max(4, int(7 * scale)))
        # antennae with bobble tips
        for side in (-1, 1):
            tip = (bx + side * 30 * scale,
                   by - r - 34 * scale + math.sin(t * 5 + i) * 5 * scale)
            d.line([(bx + side * 12 * scale, by - r * .85), tip],
                   fill=ink, width=max(3, int(5 * scale)))
            d.ellipse([tip[0] - 8 * scale, tip[1] - 8 * scale,
                       tip[0] + 8 * scale, tip[1] + 8 * scale],
                      fill=(255, 214, 90), outline=ink, width=2)
        # body + belly + wing split
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=colour,
                  outline=ink, width=4)
        d.ellipse([bx - r * .55, by + r * .15, bx + r * .55,
                   by + r * .92], fill=(250, 242, 220))
        d.line([(bx, by - r), (bx, by + r * .2)], fill=ink, width=3)
        # arms: up/wave/point raise them, others rest
        raise_y = -r * 1.15 if pose in ("up", "wave") else r * .45
        for side in (-1, 1):
            hand = (bx + side * r * 1.35,
                    by + (raise_y if side > 0 or pose == "up"
                          else r * .45))
            d.line([(bx + side * r * .8, by), hand], fill=ink,
                   width=max(4, int(7 * scale)))
            d.ellipse([hand[0] - 8 * scale, hand[1] - 8 * scale,
                       hand[0] + 8 * scale, hand[1] + 8 * scale],
                      fill=colour, outline=ink, width=2)
        # big eyes
        for ex in (-15, 15):
            exx = bx + ex * scale * (r / (46 * scale))
            eyy = by - 14 * scale
            if expr == "shock":
                d.ellipse([exx - 11 * scale, eyy - 14 * scale,
                           exx + 11 * scale, eyy + 14 * scale],
                          fill=(255, 255, 255), outline=ink, width=3)
                d.ellipse([exx - 3, eyy - 3, exx + 3, eyy + 3],
                          fill=ink)
            elif expr == "soft" or (t % 3.2) > 3.08:
                d.line([exx - 9 * scale, eyy, exx + 9 * scale, eyy],
                       fill=ink, width=4)
            else:
                d.ellipse([exx - 10 * scale, eyy - 13 * scale,
                           exx + 10 * scale, eyy + 13 * scale],
                          fill=(255, 255, 255), outline=ink, width=2)
                look = -3 * scale if flip else 3 * scale
                d.ellipse([exx + look - 4 * scale, eyy - 5 * scale,
                           exx + look + 4 * scale, eyy + 5 * scale],
                          fill=ink)
        # mouth: middle beetle flaps while the trio speaks
        my = by + 20 * scale
        if speaking and i == 1:
            open_h = (3 + abs(math.sin(t * 14)) * 9) * scale
            d.ellipse([bx - 10 * scale, my - open_h, bx + 10 * scale,
                       my + open_h], fill=(120, 44, 44))
        elif expr in ("smile", "grin", "soft", "smug"):
            d.arc([bx - 14 * scale, my - 12 * scale, bx + 14 * scale,
                   my + 11 * scale], 15, 165, fill=ink, width=4)
        elif expr in ("sad", "worry", "nervous"):
            d.arc([bx - 12 * scale, my + 2 * scale, bx + 12 * scale,
                   my + 22 * scale], 195, 345, fill=ink, width=4)
        elif expr == "shock":
            d.ellipse([bx - 8 * scale, my - 7 * scale, bx + 8 * scale,
                       my + 11 * scale], fill=(120, 44, 44))
        else:
            d.line([bx - 10 * scale, my, bx + 10 * scale, my],
                   fill=ink, width=4)
        heads.append((bx, by - r))
    return heads[1]


def draw_cat_prop(d, prop, x, y, t):
    """Extra props for this format; returns True when handled."""
    ink = (40, 36, 30)
    if prop == "fish":
        wig = math.sin(t * 6) * 6
        d.ellipse([x - 44, y - 20 + wig, x + 34, y + 20 + wig],
                  fill=(120, 190, 230), outline=ink, width=3)
        d.polygon([(x + 30, y + wig), (x + 62, y - 24 + wig),
                   (x + 62, y + 24 + wig)], fill=(80, 150, 200),
                  outline=ink)
        d.ellipse([x - 32, y - 8 + wig, x - 20, y + 4 + wig], fill=ink)
        d.arc([x - 18, y - 16 + wig, x + 8, y + 16 + wig], 300, 60,
              fill=ink, width=3)
        return True
    if prop == "cheese":
        d.polygon([(x - 46, y + 24), (x + 46, y + 24), (x + 46, y - 30)],
                  fill=(250, 205, 80), outline=ink)
        for hx, hy, r in ((-18, 8, 9), (16, 2, 7), (30, -14, 5)):
            d.ellipse([x + hx - r, y + hy - r, x + hx + r, y + hy + r],
                      fill=(225, 170, 50))
        return True
    if prop == "milk":
        d.ellipse([x - 52, y - 16, x + 52, y + 16],
                  fill=(245, 248, 252), outline=ink, width=3)
        d.pieslice([x - 52, y - 30, x + 52, y + 42], 0, 180,
                   fill=(210, 225, 240), outline=ink)
        d.ellipse([x - 40, y - 14, x + 40, y + 8],
                  fill=(255, 255, 255))
        return True
    return False


def install_renderer(stickman):
    """Wrap stickman2d's draw hooks so hair='cat'/'bugs' draw this
    format's cast; every other character/prop is untouched."""
    if getattr(stickman, "_cat_dialogue_installed", False):
        return stickman
    orig_character = stickman.draw_character
    orig_prop = stickman.draw_prop

    def draw_character(d, x, ground_y, scale, pose, expr, torso, hair,
                       hc, t, speaking, flip=False):
        if hair == "cat":
            return draw_blue_cat(d, x, ground_y, scale, pose, expr, t,
                                 speaking, flip)
        if hair == "bugs":
            return draw_bugs(d, x, ground_y, scale, pose, expr, t,
                             speaking, flip)
        return orig_character(d, x, ground_y, scale, pose, expr, torso,
                              hair, hc, t, speaking, flip)

    def draw_prop(d, prop, x, y, t):
        if not draw_cat_prop(d, prop, x, y, t):
            orig_prop(d, prop, x, y, t)

    stickman.draw_character = draw_character
    stickman.draw_prop = draw_prop
    stickman._cat_dialogue_installed = True
    return stickman


def render_script(script, out, use_tts=True, fps=24):
    errors = validate_script(script)
    if errors:
        raise ValueError("cat dialogue script invalid: "
                         + "; ".join(errors))
    import stickman2d
    install_renderer(stickman2d)
    return stickman2d.render(script, out, use_tts=use_tts, fps=fps)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--topic", default="",
                   help="built-in topic: " + "|".join(
                       s["topic"] for s in SCRIPTS))
    p.add_argument("--out", default="out-cat-dialogue.mp4")
    p.add_argument("--no-tts", action="store_true",
                   help="silent dialogue (tests)")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--dump-script",
                   help="also write the used script JSON here")
    p.add_argument("--check", action="store_true",
                   help="validate all built-in scripts and exit")
    p.add_argument("--list", action="store_true",
                   help="list topics with estimated durations")
    args = p.parse_args(argv)
    if args.check or args.list:
        ok = True
        for script in SCRIPTS:
            errors = validate_script(script)
            ok = ok and not errors
            print(f"{script['topic']}: {len(script['beats'])} lines, "
                  f"~{estimate_duration(script):.1f}s"
                  + ("" if not errors else " ERRORS: " + "; ".join(errors)))
        return 0 if ok else 1
    script = pick_script(args.topic)
    if args.dump_script:
        with open(args.dump_script, "w", encoding="utf-8") as f:
            json.dump(script, f, ensure_ascii=False, indent=1)
    result = render_script(script, args.out,
                           use_tts=not args.no_tts, fps=args.fps)
    print(f"[cat_dialogue] {script['topic']}: {result['duration']:.1f}s "
          f"-> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
