"""Writes a story script with quota-resilient provider rotation.

Order: Gemini (lite first) -> Groq (smaller models first) -> xAI, rotating
through *_2/*_3 fallback keys when present. Transient 429/5xx responses are
retried with exponential backoff + jitter, respecting Retry-After.
"""
import json, os, re, sys, time, urllib.request, urllib.error, random
sys.path.insert(0, os.path.dirname(__file__))
from trends import ideas
from enums import norm_lang, norm_style, sanitize_script
from hindi_guard import (HINDI_ONLY_PROMPT, assert_hindi_script,
                         fallback_hindi_script, hindi_text_errors)

SPEC = open(os.path.join(os.path.dirname(__file__), "script_format.md"), encoding="utf-8").read()
def _keys(name):
    return [v for v in (os.environ.get(name, "").strip(),
                        os.environ.get(name + "_2", "").strip(),
                        os.environ.get(name + "_3", "").strip()) if v]

GROQ_KEYS, GEM_KEYS, XAI_KEYS = _keys("GROQ_API_KEY"), _keys("GEMINI_API_KEY"), _keys("XAI_API_KEY")
GROQ = GROQ_KEYS[0] if GROQ_KEYS else ""
GEM = GEM_KEYS[0] if GEM_KEYS else ""
UA = {"User-Agent": "Mozilla/5.0 autoshorts"}
TRANSIENT_CODES = {408, 429, 500, 502, 503, 504}
MAX_ATTEMPTS = max(1, min(8, int(os.environ.get("LLM_MAX_ATTEMPTS", "4"))))
RETRY_BUDGET = float(os.environ.get("LLM_RETRY_BUDGET_SECONDS", "240"))
PLAN_MAX_TOKENS = int(os.environ.get("PLAN_MAX_TOKENS", "900"))
ACT_MAX_TOKENS = int(os.environ.get("ACT_MAX_TOKENS", "2600"))

class Quota(Exception):
    def __init__(self, msg="", status=None, retry_after=None):
        super().__init__(msg); self.status = status; self.retry_after = retry_after

def _retry_after(headers, txt):
    try:
        v = headers.get("Retry-After") if headers else None
        if v: return float(v)
    except Exception: pass
    m = re.search(r"try again in ([0-9.]+)\s*(ms|s|m)", txt or "", re.I)
    if m:
        n = float(m.group(1)); unit = m.group(2).lower()
        return n / 1000 if unit == "ms" else n * 60 if unit == "m" else n
    m = re.search(r'"retryDelay"\s*:\s*"([0-9.]+)s"', txt or "")
    return float(m.group(1)) if m else None

def http(url, body=None, headers=None):
    h = dict(UA); h.update(headers or {})
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None, h)
    try:
        return json.loads(urllib.request.urlopen(req, timeout=240).read())
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors="replace")[:500]
        # Never log the request URL: Gemini keys travel in the query string.
        print("HTTP", e.code, txt[:300])
        if e.code in TRANSIENT_CODES or e.code in (402, 413) or "quota" in txt.lower() or "rate limit" in txt.lower():
            raise Quota(txt, status=e.code, retry_after=_retry_after(e.headers, txt))
        raise
    except (urllib.error.URLError, TimeoutError) as e:
        raise Quota(str(e), status=None)

def call_with_retry(label, fn, sleep=time.sleep, rand=random.random):
    """Retry transient Quota errors with backoff+jitter within a time budget."""
    started = time.monotonic(); delay = 10.0
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return fn()
        except Quota as e:
            if attempt >= MAX_ATTEMPTS:
                print(f"[llm] {label} attempt {attempt}/{MAX_ATTEMPTS} failed (status={e.status}); giving up on this candidate")
                raise
            wait = e.retry_after if e.retry_after else delay
            wait = min(max(wait, 2.0), 90.0) + rand() * 3.0
            if time.monotonic() - started + wait > RETRY_BUDGET:
                print(f"[llm] {label} retry budget ({RETRY_BUDGET:.0f}s) would be exceeded; next candidate")
                raise
            print(f"[llm] {label} attempt {attempt}/{MAX_ATTEMPTS} failed (status={e.status}); retrying in {wait:.0f}s")
            sleep(wait); delay = min(delay * 2, 80.0)

def groq_models():
    # Smaller/cheaper models first: gpt-oss-120b burns the 8k TPM free limit.
    return [("groq", m, k) for k in GROQ_KEYS
            for m in ("openai/gpt-oss-20b", "llama-3.3-70b-versatile", "openai/gpt-oss-120b")]

def groq_call(model, prompt, key=None, max_tokens=None):
    body = {"model": model, "temperature": 1.0, "max_tokens": max_tokens or ACT_MAX_TOKENS,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": "You output only valid JSON."}, {"role": "user", "content": prompt}]}
    if "gpt-oss" in model: body["reasoning_effort"] = "low"
    d = call_with_retry(f"groq/{model}", lambda: http(
        "https://api.groq.com/openai/v1/chat/completions", body,
        {"Authorization": "Bearer " + (key or GROQ), "Content-Type": "application/json"}))
    return json.loads(d["choices"][0]["message"]["content"])

def gem_models():
    return [("gemini", m, k) for k in GEM_KEYS
            for m in ("gemini-3.5-flash-lite", "gemini-flash-latest")]

def gem_call(model, prompt, key=None, max_tokens=None):
    d = call_with_retry(f"gemini/{model}", lambda: http(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key or GEM}",
        {"contents": [{"parts": [{"text": prompt}]}],
         "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0,
                              "maxOutputTokens": max_tokens or ACT_MAX_TOKENS}},
        {"Content-Type": "application/json"}))
    return json.loads(d["candidates"][0]["content"]["parts"][0]["text"])

def xai_models():
    model = os.environ.get("XAI_MODEL", "grok-4-fast-non-reasoning").strip()
    return [("xai", model, k) for k in XAI_KEYS] if model else []

def xai_call(model, prompt, key=None, max_tokens=None):
    body = {"model": model, "temperature": 1.0, "max_tokens": max_tokens or ACT_MAX_TOKENS,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": "You output only valid JSON."}, {"role": "user", "content": prompt}]}
    d = call_with_retry(f"xai/{model}", lambda: http(
        "https://api.x.ai/v1/chat/completions", body,
        {"Authorization": "Bearer " + (key or ""), "Content-Type": "application/json"}))
    return json.loads(d["choices"][0]["message"]["content"])

CALLS = {"groq": groq_call, "gemini": gem_call, "xai": xai_call}

def candidates():
    return gem_models() + groq_models() + xai_models()

SETS = ["square", "class", "bed", "street", "tower", "forest", "rooftop", "beach"]
CAMS = {"wide", "high", "side", "cuA", "cuB", "pushA", "pushB", "medA", "medB", "lowA", "lowB", "sideA", "sideB", "up", "orbit", "dutch", "overA", "overB", "trackA", "trackB"}
KINDS = {"rain", "rainbow", "hearts", "stars", "notes", "bubbles", "coins", "marbles", "sparkles", "leaves", "snow"}
MOODS = {"day", "dusk", "night", "rainnight", "storm", "stormdusk", "class"}

GENRES = ["warm friendship comedy", "school drama with a big twist", "mystery with a funny reveal", "bittersweet family story",
          "underdog contest story", "light spooky adventure (kid-safe)", "first-crush story", "lost-and-found adventure",
          "prank gone wrong", "kindness-pays-off story", "rivalry that turns into friendship", "keeping-a-secret story"]
RULES = [("every lie makes a rain cloud appear over your head", "rain"), ("every kind act makes a rainbow appear above you", "rainbow"),
         ("hearts float up whenever you like someone", "hearts"), ("stars sparkle around you when you tell the truth", "stars"),
         ("when you sing, music notes drift out and show how you feel", "notes"), ("bubbles float up when you are nervous", "bubbles"),
         ("coins shower down when you keep a promise", "coins"), ("your tears turn into bouncing marbles", "marbles"),
         ("sparkles surround anyone who is hiding something", "sparkles"), ("pink petals fall when you are embarrassed", "leaves"),
         ("snow falls over anyone who feels lonely", "snow"), ("a rainbow shows when you are brave", "rainbow"),
         ("music notes float out when you tell a joke that is not funny", "notes"), ("hearts pop out when you say sorry and mean it", "hearts"),
         ("stars appear when you help a stranger", "stars"), ("coins rain down when you share your lunch", "coins")]
TWISTS = ["the 'villain' was secretly helping all along", "the narrator caused the whole problem", "the rule exposes the narrator's biggest secret",
          "one tiny act of kindness fixes everything", "the rival needs the exact same help", "the rule was a gift, not a curse",
          "the 'monster' is just lonely", "the narrator must break the rule to do the right thing", "everyone had the same secret"]
TONES = ["funny and fast", "heartwarming", "tense, then a huge relief", "bittersweet, ending hopeful", "wholesome chaos"]
NAMES_A = ["Leo", "Maya", "Ravi", "Finn", "Aiko", "Omar", "Ivy", "Sam", "Nia", "Kai"]
NAMES_HI_A = ["आरव", "रोहन", "कबीर", "अर्जुन", "विहान", "ईशान", "नील", "अयान"]
NAMES_HI_B = ["मीरा", "सिया", "आन्या", "तारा", "रिया", "जिया", "नैना", "कियारा"]
VIDEO_STYLE = norm_style(os.environ.get("VIDEO_STYLE", "roblox"))
# stickman2d.yml sets DEFAULT_LANGUAGE=hi; honour it (reading only
# LANGUAGE, default "en", is how an English story slipped through).
LANGUAGE = norm_lang(os.environ.get("LANGUAGE")
                     or os.environ.get("DEFAULT_LANGUAGE") or "en")
if VIDEO_STYLE == "stickman":
    LANGUAGE = "hi"  # stickman format is Hindi-only, env cannot override
STYLE_GUIDES = {
 "roblox": "VISUAL STYLE: Roblox cinematic. Use blocky toy-like humanoid proportions, bold readable silhouettes, detailed voxel-like props, cinematic realistic lighting and camera language.",
 "cartoon": "VISUAL STYLE: expressive 3D cartoon. Design characters with larger heads, rounded silhouettes, readable facial emotions, playful color palettes, soft cinematic lighting and squashy expressive posing. Keep all scenes and character designs consistent with a polished family animation.",
 "stickman": "VISUAL STYLE: 3D stickman animation. Characters are expressive stick figures with clear round heads, thin articulated limbs and simple colored torso accents. Emphasize readable full-body acting, silhouettes, physical comedy and dynamic staging. Props must be scaled for stick figures.",
}
# Single source of truth in hindi_guard.py; attached to the base prompt
# AND repeated on the plan/every act prompt (see below), because one
# mention after a long English spec was not enough.
HINDI_RULES = HINDI_ONLY_PROMPT
NAMES_B = ["Mira", "Theo", "Zoe", "Kofi", "Luna", "Arjun", "Pip", "Nora", "Diego", "Sana"]

def cards(used):
    r = random.Random(); rule, kind = r.choice(RULES)
    sets = r.sample(SETS, 5)
    c = {"genre": r.choice(GENRES), "world_rule": rule, "suggested_effect_kind": kind, "locations_to_use": sets, "visual_style": VIDEO_STYLE,
         "twist": r.choice(TWISTS), "tone": r.choice(TONES), "narrator_name": r.choice(NAMES_HI_A if LANGUAGE == "hi" else NAMES_A), "second_character_name": r.choice(NAMES_HI_B if LANGUAGE == "hi" else NAMES_B)}
    return c

def validate(s):
    bs = s["beats"]
    assert 28 <= len(bs) <= 90, "need 28-90 beats, got %d" % len(bs)
    for b in bs:
        assert isinstance(b, dict) and isinstance(b.get("text"), str) \
            and b["text"].strip() and len(b["text"]) < 150
    # Every LLM enum (voice/set/cam/mood/pose/expression/speak/tell/ambient/
    # prop/fx/flash/sfx/music/amb/hair/style/lang) is normalised with
    # aliases + safe defaults; invented values never reach the engine.
    if LANGUAGE == "hi":
        # Reject English / Roman-Hinglish / non-Devanagari outright;
        # the caller retries another model, then the Hindi pool.
        assert_hindi_script(s)
    sanitize_script(s)
    # auto-repair: at least 3 locations, no camera used 3 beats in a row
    if len({b["set"] for b in bs}) < 3:
        pool = [x for x in SETS if x != bs[0]["set"]][:2]; n = len(bs)
        for i, b in enumerate(bs):
            if i > n // 3: b["set"] = pool[0] if i < 2 * n // 3 else pool[1]
    order = ["wide", "medA", "cuA", "pushA", "lowA", "side", "cuB", "medB", "high"]
    for i in range(2, len(bs)):
        if bs[i]["cam"] == bs[i - 1]["cam"] == bs[i - 2]["cam"]:
            bs[i]["cam"] = order[i % len(order)]
    return s

ACTS = [
    "ACT 1 OF 3. Output the FULL JSON object (title, description, tags, characters, beats) but with ONLY the first 16-22 beats: cold-open hook, the world rule shown visually, the narrator's want and fear, the first complication. Do NOT end the story.",
    "ACT 2 OF 3. Output JSON {\"beats\":[...]} with 16-22 NEW beats: escalation, rising stakes, a reversal, the TWIST, and the darkest moment. Continue seamlessly. Do NOT end the story. Use the same beat fields and keep varying set, mood, cam and tell.",
    "ACT 3 OF 3. Output JSON {\"beats\":[...]} with 16-22 NEW beats: the climax, the payoff that re-frames the opening rule, and a final hook line. END the story. Use the same beat fields.",
]

def write_acts(call, model, base, plan, key=None):
    story = None
    for i, act in enumerate(ACTS):
        err = None
        for attempt in range(3):
            try:
                ctx = "\n\nSTORY PLAN (follow it): " + json.dumps(plan)
                if story:
                    ctx += "\n\nSTORY SO FAR\nTitle: " + story["title"] + "\nCharacters: " + json.dumps(story["characters"]) + "\nRecent beats (text only): " + json.dumps([b["text"] for b in story["beats"][-22:]], ensure_ascii=False)
                hindi = ("\n" + HINDI_RULES) if LANGUAGE == "hi" else ""
                out = call(model, base + ctx + hindi + "\n\nNOW WRITE " + act + hindi + (f"\nFix this problem from your last attempt: {err}" if err else ""), key=key, max_tokens=ACT_MAX_TOKENS)
                new = out["beats"]
                assert len(new) >= 10, "act %d had only %d beats, need 16-22" % (i + 1, len(new))
                assert all(isinstance(b, dict) and b.get("text") for b in new), "bad beat"
                if LANGUAGE == "hi":
                    errs = []
                    if story is None:
                        errs += hindi_text_errors("title", out.get("title"))
                        errs += hindi_text_errors(
                            "description", out.get("description"),
                            required=False)
                    for j, b in enumerate(new):
                        errs += hindi_text_errors(
                            f"act {i + 1} beat {j + 1} text", b.get("text"))
                    assert not errs, ("Hindi-only check failed, rewrite in "
                                      "Devanagari Hindi: " + "; ".join(errs[:5]))
                if story is None:
                    assert out.get("title") and out.get("characters"), "act 1 needs title and characters"
                    story = out
                else:
                    story["beats"] = story["beats"] + new
                print("  act", i + 1, "ok, beats so far:", len(story["beats"]))
                break
            except Quota: raise
            except Exception as e:
                err = repr(e)[:250]; print("  retry:", err)
        else:
            raise RuntimeError("act %d failed" % (i + 1))
    return story

def make_plan(call, model, base, c, key=None):
    p = base + "\n\nCREATIVE CARDS FOR THIS STORY (you must use them):\n" + json.dumps(c) + \
        ("\n" + HINDI_RULES if LANGUAGE == "hi" else "") + "\n\nFirst write a tight STORY PLAN as JSON: {\"premise\":\"one sentence\",\"world_rule\":\"...\",\"narrator\":{\"name\":\"\",\"want\":\"\",\"fear\":\"\"},\"second_character\":{\"name\":\"\",\"role\":\"\"},\"effect_kind\":\"" + c["suggested_effect_kind"] + "\",\"act1\":\"...\",\"act2_twist\":\"...\",\"act3_payoff\":\"...\",\"final_hook_line\":\"...\"}. Make it surprising and emotional. Output only JSON."
    for _ in range(2):
        try:
            d = call(model, p, key=key, max_tokens=PLAN_MAX_TOKENS)
            if isinstance(d, dict) and d.get("premise"): d["cards"] = c; return d
        except Quota: raise
        except Exception as e: print("  plan retry:", repr(e)[:150])
    return {"cards": c}

def _write_hindi_fallback(out, reason):
    """Write a built-in Hindi-pool story; never an English script."""
    s = validate(fallback_hindi_script())
    s["lang"] = "hi"; s["visual_style"] = VIDEO_STYLE
    with open(out, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    print(f"[llm] {reason}; using built-in Hindi fallback pool: "
          f"{s['title']} ({len(s['beats'])} beats)")
    return s

def main(out="script.json", past=None):
    if past is None: past = "state/past_titles_" + (VIDEO_STYLE if VIDEO_STYLE in STYLE_GUIDES else "roblox") + ".json"
    used = json.load(open(past, encoding="utf-8")) if os.path.exists(past) else []
    concept_path = "state/past_concepts_" + (VIDEO_STYLE if VIDEO_STYLE in STYLE_GUIDES else "roblox") + ".json"
    old_concepts = json.load(open(concept_path, encoding="utf-8")) if os.path.exists(concept_path) else []
    idea = ideas(); random.shuffle(idea["yt"]); random.shuffle(idea["trends"])
    base = SPEC + "\n\n" + STYLE_GUIDES.get(VIDEO_STYLE, STYLE_GUIDES["roblox"]) + "\n\nEvery 3-5 beats introduce a concrete prop when useful (phone, school bag, book, flower, gift, balloon, toy, bicycle, umbrella, etc.). Set beat field prop to one of: phone|teddy|book|bag|flower|gift|balloon|umbrella|coin|none. Use props as story objects, not decoration.\n\nTRENDING IDEAS (loose inspiration only, never copy names or news):\n" + json.dumps({k: v[:4] for k, v in idea.items()}) + \
        "\n\nDO NOT repeat these earlier titles:\n" + json.dumps(used[-20:], ensure_ascii=False) + "\n\nDO NOT repeat these earlier premises/world rules/twists:\n" + json.dumps(old_concepts[-15:], ensure_ascii=False) + "\n\nThe story is written in a plan plus 3 acts, one request each. Output only JSON." + (HINDI_RULES if LANGUAGE == "hi" else "")
    stagger = {"roblox": 0, "cartoon": 20, "stickman": 40}.get(VIDEO_STYLE, 0)
    stagger = int(os.environ.get("STORY_STAGGER_SECONDS", stagger))
    if stagger > 0:
        print(f"[llm] staggering {stagger}s for style {VIDEO_STYLE} to spread quota use"); time.sleep(stagger)
    cands = candidates()
    print("candidates:", [(p, m) for p, m, _ in cands])
    if not cands:
        if LANGUAGE == "hi":
            _write_hindi_fallback(out, "no LLM API key found"); return
        raise SystemExit("No API key found. Set GEMINI_API_KEY, GROQ_API_KEY or XAI_API_KEY.")
    c = cards(used); print("cards:", c)
    for prov, model, key in cands:
        try:
            print("trying", prov, model)
            call = CALLS[prov]
            plan = make_plan(call, model, base, c, key=key)
            s = validate(write_acts(call, model, base, plan, key=key))
            s["lang"] = "hi" if LANGUAGE == "hi" else "en"; s["visual_style"] = VIDEO_STYLE
            json.dump(s, open(out, "w", encoding="utf-8"), indent=1); used.append(s["title"]); os.makedirs(os.path.dirname(past) or ".", exist_ok=True); json.dump(used, open(past, "w", encoding="utf-8"), ensure_ascii=False)
            old_concepts.append({"title": s["title"], "premise": plan.get("premise", ""), "world_rule": plan.get("world_rule", ""), "twist": plan.get("act2_twist", ""), "style": VIDEO_STYLE})
            json.dump(old_concepts[-100:], open(concept_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("OK", prov, model, s["title"], len(s["beats"])); return
        except Quota as e:
            print(f"out of quota / transient failure on {prov}/{model} (status={e.status}), next candidate")
        except Exception as e:
            print("model failed:", repr(e)[:200])
    if LANGUAGE == "hi":
        # Every model failed or returned English/non-Devanagari: ship
        # the Hindi pool, never the rejected English story.
        _write_hindi_fallback(
            out, "story generation failed / non-Hindi on every free model")
        return
    raise SystemExit("story generation failed on every free model")

if __name__ == "__main__":
    main(*sys.argv[1:])
