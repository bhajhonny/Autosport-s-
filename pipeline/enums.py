"""Canonical LLM-script enums: normalisation, aliases and safe fallbacks.

LLM-written script JSON regularly invents enum values ("happy", "classroom",
"close-up of A", "rainy", "M", ...).  Every lookup keyed by such a value must
resolve to a known value instead of crashing (KeyError / undefined) or
silently dropping the intent.  This module is the single Python-side source
of truth; ``engine/enums.js`` mirrors it for the renderer, and both are
applied defensively at consumption time as well as here at write time, so a
hand-edited or stale script.json can never crash a render.

Rules for every enum: strip, lower-case, fold spaces/hyphens to "_", map
obvious aliases, otherwise fall back to a sensible default (or drop the
optional field where the engine has a better contextual default, e.g. mood).
Stdlib only.
"""
import re

def _key(value):
    """Fold a raw LLM value to a lookup key ('' for non-strings/empties)."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"[\s\-]+", "_", value.strip().lower()).strip("_")

def _norm(value, allowed, aliases, default):
    k = _key(value)
    if k in allowed:
        return allowed[k] if isinstance(allowed, dict) else k
    if k in aliases:
        return aliases[k]
    return default

# --- language / visual style (env or script fields) -------------------------
LANGS = {"en", "hi"}
LANG_ALIASES = {"english": "en", "eng": "en", "hindi": "hi", "hin": "hi",
                "devanagari": "hi"}
def norm_lang(value, default="en"):
    return _norm(value, LANGS, LANG_ALIASES, default)

STYLES = {"roblox", "cartoon", "stickman"}
STYLE_ALIASES = {"blocky": "roblox", "voxel": "roblox", "anime": "cartoon",
                 "animated": "cartoon", "animation": "cartoon", "2d": "cartoon",
                 "stick": "stickman", "stick_man": "stickman",
                 "stick_figure": "stickman",
                 "stickfigures": "stickman"}
def norm_style(value, default="roblox"):
    return _norm(value, STYLES, STYLE_ALIASES, default)

# --- voice (engine/story.py VOICES keys) ------------------------------------
VOICES = {"n", "m", "t"}
VOICE_ALIASES = {"narrator": "n", "narration": "n", "hero": "n", "a": "n",
                 "male": "n", "man": "n", "boy": "n",
                 "woman": "m", "female": "m", "mom": "m", "mother": "m",
                 "b": "m", "girl": "t", "teacher": "t", "second_woman": "t",
                 "woman2": "t", "female2": "t", "other": "t"}
def norm_voice(value, default="n"):
    return _norm(value, VOICES, VOICE_ALIASES, default)

# --- set / location (engine/gen.js SLOT, engine/sets*.js) -------------------
SETS = {"square", "class", "bed", "street", "tower", "forest", "rooftop",
        "beach"}
SET_ALIASES = {"plaza": "square", "town": "square", "town_square": "square",
               "village": "square", "market": "square", "park": "forest",
               "classroom": "class", "school": "class", "lecture": "class",
               "bedroom": "bed", "room": "bed", "home": "bed",
               "house": "bed", "living_room": "bed", "kitchen": "bed",
               "road": "street", "rainy_street": "street", "alley": "street",
               "city": "street", "clock_tower": "tower", "castle": "tower",
               "woods": "forest", "garden": "forest", "jungle": "forest",
               "roof": "rooftop", "terrace": "rooftop", "balcony": "rooftop",
               "sea": "beach", "ocean": "beach", "shore": "beach",
               "coast": "beach", "lake": "beach", "pond": "forest"}
def norm_set(value, default="square"):
    return _norm(value, SETS, SET_ALIASES, default)

# --- mood (engine/main.js MOOD); unknown -> None so SETMOOD default wins ----
MOODS = {"day", "dusk", "night", "rainnight", "storm", "stormdusk", "class"}
MOOD_ALIASES = {"morning": "day", "afternoon": "day", "sunny": "day",
                "daytime": "day", "evening": "dusk", "sunset": "dusk",
                "golden_hour": "dusk", "midnight": "night",
                "nighttime": "night", "dark": "night",
                "rain": "rainnight", "rainy": "rainnight",
                "rainy_night": "rainnight", "wet": "rainnight",
                "stormy": "storm", "thunderstorm": "storm",
                "storm_dusk": "stormdusk", "classroom": "class",
                "indoor": "class", "indoors": "class"}
def norm_mood(value, default=None):
    return _norm(value, MOODS, MOOD_ALIASES, default)

# --- camera (engine/gen.js cam()); canonical names are camelCase ------------
CAMS = {c.lower(): c for c in (
    "wide", "high", "side", "cuA", "cuB", "pushA", "pushB", "medA", "medB",
    "lowA", "lowB", "sideA", "sideB", "up", "orbit", "dutch", "overA",
    "overB", "trackA", "trackB")}
CAM_ALIASES = {"wide_shot": "wide", "establishing": "wide", "long": "wide",
               "overhead": "high", "top": "high", "aerial": "high",
               "birds_eye": "high", "profile": "side",
               "closeup_a": "cuA", "close_up_a": "cuA", "cu_a": "cuA",
               "closeup_b": "cuB", "close_up_b": "cuB", "cu_b": "cuB",
               "closeup": "cuA", "close_up": "cuA",
               "push_in_a": "pushA", "push_a": "pushA",
               "push_in_b": "pushB", "push_b": "pushB", "push_in": "pushA",
               "medium_a": "medA", "med_a": "medA", "medium_b": "medB",
               "med_b": "medB", "medium": "medA",
               "low_angle_a": "lowA", "low_a": "lowA",
               "low_angle_b": "lowB", "low_b": "lowB", "low_angle": "lowA",
               "side_a": "sideA", "side_b": "sideB",
               "looking_up": "up", "low": "up",
               "orbiting": "orbit", "rotate": "orbit", "circle": "orbit",
               "dutch_angle": "dutch", "tilted": "dutch",
               "over_shoulder_a": "overA", "over_a": "overA", "ots_a": "overA",
               "over_shoulder_b": "overB", "over_b": "overB", "ots_b": "overB",
               "tracking_a": "trackA", "track_a": "trackA",
               "tracking_b": "trackB", "track_b": "trackB",
               "tracking": "trackA", "follow_a": "trackA",
               "follow_b": "trackB", "follow": "trackA"}
def norm_cam(value, default="wide"):
    return _norm(value, CAMS, CAM_ALIASES, default)

# --- pose / expression (engine/avatar.js) ------------------------------------
POSES = {"idle", "talk", "walk", "sit", "sit_talk", "shrug", "point", "up",
         "arms_out", "cover", "cross", "wipe", "wave", "hold", "palm",
         "think", "lie", "bedsit", "run"}
POSE_ALIASES = {"standing": "idle", "stand": "idle", "neutral": "idle",
                "talking": "talk", "speaking": "talk", "speak": "talk",
                "walking": "walk", "stroll": "walk",
                "sitting": "sit", "seated": "sit", "sit_down": "sit",
                "sitting_talk": "sit_talk", "sit_talking": "sit_talk",
                "shrugging": "shrug", "pointing": "point",
                "arms_up": "up", "hands_up": "up", "celebrate": "up",
                "celebrating": "up", "cheer": "up", "jump": "up",
                "jumping": "up", "dance": "up", "dancing": "up",
                "arms_outstretched": "arms_out", "spread_arms": "arms_out",
                "t_pose": "arms_out", "covering_face": "cover",
                "hide": "cover", "hiding": "cover", "facepalm": "cover",
                "arms_crossed": "cross", "crossed_arms": "cross",
                "crossed": "cross", "wiping_tears": "wipe", "cry": "wipe",
                "crying": "wipe", "waving": "wave", "hello": "wave",
                "holding": "hold", "carry": "hold", "carrying": "hold",
                "palm_up": "palm", "stop": "palm", "halt": "palm",
                "thinking": "think", "ponder": "think",
                "lying": "lie", "lying_down": "lie", "sleep": "lie",
                "sleeping": "lie", "asleep": "lie", "bed": "lie",
                "bed_sit": "bedsit", "sitting_in_bed": "bedsit",
                "running": "run", "jog": "run", "jogging": "run",
                "sprint": "run", "chase": "run"}
def norm_pose(value, default="idle"):
    return _norm(value, POSES, POSE_ALIASES, default)

EXPRESSIONS = {"neutral", "smile", "grin", "nervous", "worry", "sad",
               "shock", "smug", "angry", "determined", "stiff", "deadpan",
               "soft", "stare"}
EXPR_ALIASES = {"happy": "grin", "joy": "grin", "joyful": "grin",
                "excited": "grin", "laughing": "grin", "laugh": "grin",
                "cheerful": "smile", "pleased": "smile", "content": "smile",
                "glad": "smile", "proud": "smug", "confident": "smug",
                "scared": "shock", "afraid": "nervous", "fear": "nervous",
                "fearful": "nervous", "surprised": "shock",
                "surprise": "shock", "amazed": "shock",
                "astonished": "shock", "confused": "worry",
                "anxious": "nervous", "stressed": "worry",
                "furious": "angry", "mad": "angry", "annoyed": "angry",
                "crying": "sad", "cry": "sad", "upset": "sad",
                "depressed": "sad", "tired": "deadpan", "bored": "deadpan",
                "serious": "determined", "focused": "determined",
                "calm": "soft", "blank": "neutral", "normal": "neutral",
                "default": "neutral", "thinking": "stare",
                "curious": "stare", "in_love": "soft", "love": "soft",
                "embarrassed": "nervous", "shy": "nervous",
                "sleepy": "deadpan", "sick": "sad"}
def norm_expr(value, default="neutral"):
    return _norm(value, EXPRESSIONS, EXPR_ALIASES, default)

# --- character reference (speak / tell.who / prop.who) -----------------------
CHARACTERS = {"a": "A", "b": "B", "extras": "extras", "all": "extras",
              "crowd": "extras", "students": "students"}
CHARACTER_ALIASES = {"narrator": "A", "hero": "A", "kai": "A", "me": "A",
                     "protagonist": "A", "mom": "B", "mother": "B",
                     "friend": "B", "partner": "B", "second": "B",
                     "everyone": "extras", "classmates": "students"}
def norm_character(value, default=None):
    return _norm(value, CHARACTERS, CHARACTER_ALIASES, default)

# --- tell / ambient effect kind (engine/fx.js KINDS + rainbow + rain) -------
TELL_KINDS = {"rain", "rainbow", "hearts", "stars", "notes", "bubbles",
              "coins", "marbles", "sparkles", "leaves", "snow"}
TELL_ALIASES = {"rain_cloud": "rain", "cloud": "rain", "drizzle": "rain",
                "heart": "hearts", "love": "hearts", "star": "stars",
                "note": "notes", "music_notes": "notes", "music": "notes",
                "bubble": "bubbles", "coin": "coins", "money": "coins",
                "marble": "marbles", "sparkle": "sparkles",
                "glitter": "sparkles", "confetti": "sparkles",
                "fireflies": "sparkles", "magic": "sparkles",
                "petal": "leaves", "petals": "leaves",
                "flower_petals": "leaves", "leaf": "leaves",
                "snowflake": "snow", "snowflakes": "snow"}
def norm_tell_kind(value, default="sparkles"):
    return _norm(value, TELL_KINDS, TELL_ALIASES, default)

AMBIENT_KINDS = {"snow", "leaves", "sparkles", "bubbles"}
def norm_ambient(value, default=None):
    # Same aliases as tell, but only kinds fx.js can fill a scene with;
    # e.g. ambient "rain"/"hearts" has no pool -> drop the field.
    kind = norm_tell_kind(value, default=None)
    return kind if kind in AMBIENT_KINDS else default

# --- prop (engine/main.js PROP_KINDS); unknown/none -> None (no prop) -------
PROPS = {"phone", "teddy", "book", "bag", "flower", "gift", "balloon",
         "umbrella", "coin"}
PROP_ALIASES = {"mobile": "phone", "smartphone": "phone", "cellphone": "phone",
                "teddy_bear": "teddy", "toy": "teddy", "doll": "teddy",
                "books": "book", "notebook": "book", "school_bag": "bag",
                "backpack": "bag", "handbag": "bag", "flowers": "flower",
                "rose": "flower", "present": "gift", "gift_box": "gift",
                "balloons": "balloon", "coins": "coin", "money": "coin"}
def norm_prop(value, default=None):
    return _norm(value, PROPS, PROP_ALIASES, default)

# --- hair (engine/avatar.js) -------------------------------------------------
HAIR = {"spiky", "cap", "ponytail", "long", "bun", "tuft"}
HAIR_ALIASES = {"spiky_hair": "spiky", "hat": "cap", "pony_tail": "ponytail",
                "pigtails": "ponytail", "pigtail": "ponytail",
                "long_hair": "long", "straight": "long", "wavy": "long",
                "curly": "tuft", "short": "tuft", "bald": "tuft",
                "none": "tuft", "mohawk": "spiky", "bob": "tuft"}
def norm_hair(value, default="cap"):
    return _norm(value, HAIR, HAIR_ALIASES, default)

# --- music mood (engine/story.py render()); "none" = silence ----------------
MUSIC = {"sunny", "quirky", "lull", "tense", "rainy", "warm", "epic", "hold",
         "none"}
MUSIC_ALIASES = {"happy": "sunny", "cheerful": "sunny", "upbeat": "sunny",
                 "bright": "sunny", "funny": "quirky", "playful": "quirky",
                 "silly": "quirky", "lullaby": "lull", "sleepy": "lull",
                 "calm": "lull", "soft": "lull", "gentle": "lull",
                 "scary": "tense", "suspense": "tense", "dark": "tense",
                 "sad": "rainy", "rain": "rainy", "melancholy": "rainy",
                 "romantic": "warm", "love": "warm",
                 "heartwarming": "warm", "dramatic": "epic",
                 "heroic": "epic", "grand": "epic", "silence": "hold",
                 "quiet": "hold", "pause": "hold", "off": "none",
                 "no_music": "none"}
def norm_music(value, default="sunny"):
    return _norm(value, MUSIC, MUSIC_ALIASES, default)

# --- ambience bed (engine/story.py amb_level) --------------------------------
AMBIENCE = {"none", "rain_l", "rain_h", "storm"}
AMBIENCE_ALIASES = {"silence": "none", "quiet": "none", "off": "none",
                    "rain": "rain_l", "light_rain": "rain_l",
                    "rain_light": "rain_l", "drizzle": "rain_l",
                    "heavy_rain": "rain_h", "rain_heavy": "rain_h",
                    "downpour": "rain_h", "thunderstorm": "storm",
                    "stormy": "storm"}
def norm_ambience(value, default="none"):
    return _norm(value, AMBIENCE, AMBIENCE_ALIASES, default)

# --- sfx (engine/story.py sfx()); unknown -> None (drop the cue) ------------
SFX = {"drop", "cloudpop", "umb_open", "umb_close", "chime", "whoosh",
       "scratch", "heartbeat", "thunder", "boom", "riser"}
SFX_ALIASES = {"raindrop": "drop", "drip": "drop", "splash": "drop",
               "cloud_pop": "cloudpop", "pop": "cloudpop",
               "umbrella_open": "umb_open", "open_umbrella": "umb_open",
               "umbrella_close": "umb_close", "close_umbrella": "umb_close",
               "bell": "chime", "magic": "chime", "sparkle": "chime",
               "swoosh": "whoosh", "swish": "whoosh",
               "record_scratch": "scratch", "heart_beat": "heartbeat",
               "pulse": "heartbeat", "lightning": "thunder",
               "explosion": "boom", "bang": "boom", "crash": "boom",
               "rise": "riser", "build": "riser", "buildup": "riser"}
def norm_sfx(value, default=None):
    return _norm(value, SFX, SFX_ALIASES, default)

# --- fx beat field: only "finale" or a whitelisted override dict ------------
FX_NUMERIC = {"skyc", "rain", "threads", "glow", "shake", "vortex"}
FX_BOOL = {"cdark", "crowd", "turn", "dry", "xlook", "xwalk"}
def norm_fx(value):
    """Return 'finale', a whitelisted override dict, or None.

    A raw LLM dict must never be Object.assign-ed onto the spec unchecked:
    keys like set/act/cams/mood would replace engine structures with
    invented values and crash the renderer.
    """
    if isinstance(value, str):
        return "finale" if _key(value) in ("finale", "final", "climax") else None
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if k in FX_NUMERIC and isinstance(v, (int, float)) \
                    and not isinstance(v, bool):
                out[k] = float(v)
            elif k in FX_BOOL and isinstance(v, bool):
                out[k] = v
        return out or None
    return None

def _num(value, default, lo=None, hi=None):
    try:
        n = float(value)
    except (TypeError, ValueError):
        return default
    if n != n or n in (float("inf"), float("-inf")):
        return default
    if lo is not None:
        n = max(lo, n)
    if hi is not None:
        n = min(hi, n)
    return n

def _bool(value, default=False):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return _key(value) in ("true", "yes", "1")
    return bool(value) if value is not None else default

_HEX = re.compile(r"^#?[0-9a-fA-F]{3}$|^#?[0-9a-fA-F]{6}$")
def _colour(value):
    """Keep a valid hex/int colour, else None (engine default then applies;
    an invalid string would parseInt to NaN in main.js)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if 0 <= value <= 0xFFFFFF else None
    if isinstance(value, str) and _HEX.match(value.strip()):
        return value.strip()
    return None

def sanitize_character(ch):
    if not isinstance(ch, dict):
        return ch
    if "hair" in ch:
        ch["hair"] = norm_hair(ch.get("hair"))
    for field in ("hc", "torso", "tie", "legs", "skin", "trim", "robe",
                  "shoes", "umb"):
        if field in ch and ch[field] is not None:
            colour = _colour(ch[field])
            if colour is None:
                del ch[field]
            else:
                ch[field] = colour
    if "glasses" in ch:
        ch["glasses"] = _bool(ch["glasses"])
    return ch

def _sanitize_actor(actor):
    """A/B beat field: True (present, defaults) or a pose/expression dict."""
    if actor is True:
        return True
    if isinstance(actor, str):  # e.g. "talk" / "happy" shorthand
        return {"pose": norm_pose(actor), "e": norm_expr(actor)}
    if not isinstance(actor, dict):
        return {}
    actor["pose"] = norm_pose(actor.get("pose"))
    expr = actor.get("e", actor.pop("expression", None))
    actor["e"] = norm_expr(expr)
    for field in ("ry", "y", "hx", "hy", "hz", "sc"):
        if field in actor:
            actor[field] = _num(actor[field], 0.0)
    for field in ("p", "to"):
        v = actor.get(field)
        if v is not None and not (isinstance(v, (list, tuple))
                                  and len(v) == 2
                                  and all(isinstance(x, (int, float))
                                          and not isinstance(x, bool)
                                          for x in v)):
            actor.pop(field, None)
    return actor

def _sanitize_tell(tell):
    if isinstance(tell, str):
        tell = {"kind": tell}
    if isinstance(tell, dict):
        tell = [tell]
    if not isinstance(tell, list):
        return None
    out = []
    for t in tell:
        if isinstance(t, str):
            t = {"kind": t}
        if not isinstance(t, dict):
            continue
        t["kind"] = norm_tell_kind(t.get("kind"))
        t["who"] = norm_character(t.get("who"), default="A")
        if t["who"] == "students":
            t["who"] = "extras"
        t["at"] = _num(t.get("at"), 0.6, lo=0.0)
        if "dark" in t:
            t["dark"] = _bool(t["dark"])
        out.append(t)
    return out or None

def _sanitize_sfx(sfx):
    if isinstance(sfx, (str, dict)):
        sfx = [sfx]
    if not isinstance(sfx, list):
        return []
    out = []
    for entry in sfx:
        if isinstance(entry, str):
            offset, kind = 0.0, entry
        elif isinstance(entry, dict):
            offset = entry.get("at", entry.get("offset", 0))
            kind = entry.get("kind", entry.get("sfx"))
        elif isinstance(entry, (list, tuple)) and len(entry) >= 2:
            offset, kind = entry[0], entry[1]
        elif isinstance(entry, (list, tuple)) and len(entry) == 1:
            offset, kind = 0.0, entry[0]
        else:
            continue
        kind = norm_sfx(kind)
        if kind is not None:
            out.append([_num(offset, 0.0, lo=0.0), kind])
    return out

def sanitize_beat(b):
    if not isinstance(b, dict):
        return b
    b["voice"] = norm_voice(b.get("voice"))
    b["set"] = norm_set(b.get("set", b.pop("location", None)))
    b["cam"] = norm_cam(b.get("cam", b.pop("camera", None)))
    mood = norm_mood(b.get("mood"))
    if mood is None:
        b.pop("mood", None)  # engine falls back to the set's default mood
    else:
        b["mood"] = mood
    for who in ("A", "B"):
        if who in b and b[who] is not False and b[who] is not None:
            b[who] = _sanitize_actor(b[who])
    speak = norm_character(b.get("speak"))
    if speak in ("A", "B"):
        b["speak"] = speak
    else:
        b.pop("speak", None)
    tell = _sanitize_tell(b.get("tell")) if "tell" in b else None
    if tell:
        b["tell"] = tell
    else:
        b.pop("tell", None)
    ambient = norm_ambient(b.get("ambient"))
    if ambient:
        b["ambient"] = ambient
    else:
        b.pop("ambient", None)
    prop = b.get("prop")
    if isinstance(prop, dict):
        kind = norm_prop(prop.get("kind"))
        if kind:
            prop["kind"] = kind
            who = norm_character(prop.get("who"), default="A")
            prop["who"] = who if who in ("A", "B") else "A"
            b["prop"] = prop
        else:
            b.pop("prop", None)
    else:
        kind = norm_prop(prop)
        if kind:
            b["prop"] = kind
        else:
            b.pop("prop", None)
    fx = norm_fx(b.get("fx")) if "fx" in b else None
    if fx is None:
        b.pop("fx", None)
    else:
        b["fx"] = fx
    flash = b.get("flash")
    if isinstance(flash, (int, float)) and not isinstance(flash, bool):
        flash = [flash]
    if isinstance(flash, list):
        flash = [_num(f, None) for f in flash]
        flash = [f for f in flash if f is not None and f >= 0]
        if flash:
            b["flash"] = flash
        else:
            b.pop("flash", None)
    else:
        b.pop("flash", None)
    if "sfx" in b:
        b["sfx"] = _sanitize_sfx(b.get("sfx"))
    b["music"] = norm_music(b.get("music"))
    b["amb"] = norm_ambience(b.get("amb", b.pop("ambience", None)))
    if "pad" in b:
        b["pad"] = _num(b.get("pad"), 0.0, lo=0.0, hi=2.0)
    return b

def sanitize_script(script):
    """Normalise every LLM enum in a script dict in place; returns it."""
    if not isinstance(script, dict):
        return script
    if "lang" in script:
        script["lang"] = norm_lang(script.get("lang"))
    if "visual_style" in script:
        script["visual_style"] = norm_style(script.get("visual_style"))
    if "style" in script:
        script["style"] = norm_style(script.get("style"))
    characters = script.get("characters")
    if isinstance(characters, dict):
        for ch in characters.values():
            sanitize_character(ch)
    beats = script.get("beats")
    if isinstance(beats, list):
        for b in beats:
            sanitize_beat(b)
    return script
