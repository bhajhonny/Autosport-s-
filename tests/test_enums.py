"""Invented LLM enum values must fall back, never crash (all enums).

Covers pipeline/enums.py directly, write_story.validate and
story_handoff.prepare end to end, and the JS mirror (engine/enums.js +
engine/gen.js buildSpec) via node when available.  Static checks pin the
consumption-side guards in files that need a browser/kokoro to import
(engine/main.js, engine/avatar.js, engine/fx.js, engine/story.py).
Run: python -m pytest tests/test_enums.py  (or plain python).
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import enums  # noqa: E402

# (function, [(invented/alias/case-variant input, expected), ...])
CASES = {
    "norm_lang": [("Hindi", "hi"), (" HI ", "hi"), ("english", "en"),
                  ("klingon", "en"), (None, "en"), (7, "en")],
    "norm_style": [("Stick-Man", "stickman"), ("ANIME", "cartoon"),
                   ("blocky", "roblox"), ("watercolour", "roblox"),
                   (None, "roblox")],
    "norm_voice": [("N", "n"), (" narrator ", "n"), ("M", "m"),
                   ("mother", "m"), ("teacher", "t"), ("robot", "n"),
                   (None, "n")],
    "norm_set": [("Classroom", "class"), (" bedroom ", "bed"),
                 ("town plaza", "square"), ("woods", "forest"),
                 ("roof", "rooftop"), ("ocean", "beach"),
                 ("spaceship", "square"), (None, "square"), (["bed"], "square")],
    "norm_mood": [("Sunset", "dusk"), ("rainy", "rainnight"),
                  ("thunderstorm", "storm"), ("morning", "day"),
                  ("spooky", None), (None, None)],
    "norm_cam": [("CUA", "cuA"), (" cu-b ", "cuB"), ("close-up A", "cuA"),
                 ("medium_b", "medB"), ("tracking", "trackA"),
                 ("overhead", "high"), ("drone_spin", "wide"),
                 (None, "wide")],
    "norm_pose": [("Talk", "talk"), ("standing", "idle"),
                  ("arms crossed", "cross"), ("sitting-in-bed", "bedsit"),
                  ("backflip", "idle"), (None, "idle")],
    "norm_expr": [("Happy", "grin"), (" scared ", "shock"),
                  ("in love", "soft"), ("meh", "neutral"), (None, "neutral")],
    "norm_character": [("a", "A"), ("Narrator", "A"), ("mom", "B"),
                       ("crowd", "extras"), ("villain", None), (None, None)],
    "norm_tell_kind": [("Heart", "hearts"), ("rain cloud", "rain"),
                       ("petals", "leaves"), ("confetti", "sparkles"),
                       ("fireworks", "sparkles"), (None, "sparkles")],
    "norm_ambient": [("Petals", "leaves"), ("glitter", "sparkles"),
                     ("rain", None), ("hearts", None), ("fog", None)],
    "norm_prop": [("Mobile", "phone"), ("teddy bear", "teddy"),
                  ("backpack", "bag"), ("bicycle", None), ("none", None),
                  (None, None)],
    "norm_hair": [("Pony-Tail", "ponytail"), ("hat", "cap"),
                  ("curly", "tuft"), ("rainbow mohawk", "cap"),
                  (None, "cap")],
    "norm_music": [("Happy", "sunny"), ("lullaby", "lull"),
                   ("suspense", "tense"), ("romantic", "warm"),
                   ("silence", "hold"), ("dubstep", "sunny"), (None, "sunny")],
    "norm_ambience": [("heavy rain", "rain_h"), ("Drizzle", "rain_l"),
                      ("thunderstorm", "storm"), ("birds", "none"),
                      (None, "none")],
    "norm_sfx": [("Lightning", "thunder"), ("umbrella-open", "umb_open"),
                 ("record scratch", "scratch"), ("explosion", "boom"),
                 ("airhorn", None), (None, None)],
}


class NormTests(unittest.TestCase):
    def test_every_enum_alias_case_and_invented(self):
        for name, cases in CASES.items():
            fn = getattr(enums, name)
            for raw, expected in cases:
                with self.subTest(fn=name, raw=raw):
                    self.assertEqual(fn(raw), expected)

    def test_fx_whitelist(self):
        self.assertEqual(enums.norm_fx("Climax"), "finale")
        self.assertIsNone(enums.norm_fx("explosion_everywhere"))
        # A dict must not be able to overwrite engine structures.
        self.assertEqual(
            enums.norm_fx({"set": "moon", "act": {}, "cams": "x",
                           "mood": "spooky", "rain": 0.5, "crowd": True}),
            {"rain": 0.5, "crowd": True})
        self.assertIsNone(enums.norm_fx({"set": "moon"}))
        self.assertIsNone(enums.norm_fx(42))


INVENTED_BEAT = {
    "text": "In this world, feelings float.",
    "voice": "MOTHER", "set": "Classroom", "cam": "close-up B",
    "mood": "sunset", "speak": "mom",
    "A": {"pose": "arms crossed", "e": "Happy"},
    "B": {"pose": "backflip", "expression": "scared"},
    "tell": [{"kind": "petals", "who": "narrator", "at": "soon",
              "dark": "yes"}, "confetti", 42],
    "ambient": "glitter", "prop": {"kind": "backpack", "who": "friend"},
    "fx": {"set": "moon", "rain": 0.4}, "flash": [0.2, "later", -1],
    "sfx": [[0.1, "Lightning"], "airhorn", {"at": 0.5, "kind": "pop"},
            [0.3], "nonsense-entry", 9],
    "music": "romantic", "ambience": "heavy rain", "pad": "a lot",
}


class SanitizeScriptTests(unittest.TestCase):
    def test_invented_beat_sanitised(self):
        script = {"title": "t", "lang": "Hindi", "visual_style": "anime",
                  "characters": {"A": {"hair": "pony-tail", "hc": "banana",
                                       "torso": "#12ab34", "glasses": "yes"},
                                 "B": {"hair": "rainbow", "tie": None}},
                  "beats": [copy.deepcopy(INVENTED_BEAT),
                            {"text": "x", "voice": "robot", "set": "moon",
                             "cam": "drone", "mood": "spooky",
                             "ambient": "rain", "prop": "bicycle",
                             "fx": "big_bang", "music": "dubstep",
                             "amb": "birds", "speak": "villain",
                             "tell": "hearts"}]}
        enums.sanitize_script(script)
        self.assertEqual(script["lang"], "hi")
        self.assertEqual(script["visual_style"], "cartoon")
        a, b = script["characters"]["A"], script["characters"]["B"]
        self.assertEqual(a["hair"], "ponytail")
        self.assertNotIn("hc", a)          # invalid colour dropped
        self.assertEqual(a["torso"], "#12ab34")
        self.assertIs(a["glasses"], True)
        self.assertEqual(b["hair"], "cap")
        beat = script["beats"][0]
        self.assertEqual(
            {k: beat[k] for k in ("voice", "set", "cam", "mood", "speak",
                                  "ambient", "music", "amb", "pad")},
            {"voice": "m", "set": "class", "cam": "cuB", "mood": "dusk",
             "speak": "B", "ambient": "sparkles", "music": "warm",
             "amb": "rain_h", "pad": 0.0})
        self.assertEqual(beat["A"], {"pose": "cross", "e": "grin"})
        self.assertEqual(beat["B"], {"pose": "idle", "e": "shock"})
        self.assertEqual(beat["tell"][0]["kind"], "leaves")
        self.assertEqual(beat["tell"][0]["who"], "A")
        self.assertEqual(beat["tell"][1]["kind"], "sparkles")
        self.assertEqual(beat["prop"], {"kind": "bag", "who": "B"})
        self.assertEqual(beat["fx"], {"rain": 0.4})
        self.assertEqual(beat["flash"], [0.2])
        self.assertEqual(beat["sfx"],
                         [[0.1, "thunder"], [0.5, "cloudpop"]])
        beat2 = script["beats"][1]
        self.assertEqual(
            {k: beat2[k] for k in ("voice", "set", "cam", "music", "amb")},
            {"voice": "n", "set": "square", "cam": "wide",
             "music": "sunny", "amb": "none"})
        for dropped in ("mood", "ambient", "prop", "fx", "speak"):
            self.assertNotIn(dropped, beat2)
        self.assertEqual(beat2["tell"][0]["kind"], "hearts")

    def test_write_story_validate_and_handoff_prepare(self):
        os.environ.setdefault("GEMINI_API_KEY", "test")
        import story_handoff
        import write_story
        beats = [dict(copy.deepcopy(INVENTED_BEAT),
                      text=f"beat {i}") for i in range(30)]
        script = write_story.validate(
            {"title": "t", "lang": "hindi", "beats": beats})
        # validate's location-diversity repair may move some beats, but every
        # set must be canonical (the invented "Classroom" became "class").
        self.assertIn("class", {b["set"] for b in script["beats"]})
        self.assertTrue(all(b["set"] in enums.SETS
                            for b in script["beats"]))
        prepared = story_handoff.validate_script(
            {"title": "t", "lang": "klingon",
             "beats": [copy.deepcopy(INVENTED_BEAT)]})
        self.assertEqual(prepared["lang"], "en")  # fallback, not a crash
        self.assertEqual(prepared["beats"][0]["amb"], "rain_h")


class JsMirrorTests(unittest.TestCase):
    def test_gen_build_spec_with_invented_values(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available")
        script = {"beats": [INVENTED_BEAT,
                            {"text": "x", "set": "moon", "cam": "drone",
                             "mood": "spooky", "speak": "villain",
                             "A": "happy", "B": True, "tell": "petals",
                             "ambient": "rain", "prop": "bicycle",
                             "fx": {"set": "moon", "mood": "spooky",
                                    "rain": 0.4},
                             "flash": "soon"},
                            {"text": "y", "location": "ocean",
                             "camera": "CUA", "fx": "climax"}]}
        code = """
import {buildSpec} from %s;
import * as E from %s;
const spec = buildSpec(JSON.parse(process.argv[1]));
const norms = [E.normStyle('Stick-Man'), E.normHair('pony-tail'),
  E.normPose('arms crossed'), E.normExpr('Happy'), E.normSet('woods'),
  E.normMood('spooky'), E.normCam('close-up B'), E.normProp('bicycle'),
  E.normAmbient('rain'), E.normTellKind('confetti'),
  E.normCharacter('mom')];
console.log(JSON.stringify({spec, norms}));
""" % (json.dumps(str(ROOT / "engine/gen.js")),
       json.dumps(str(ROOT / "engine/enums.js")))
        r = subprocess.run([node, "--input-type=module", "-e", code,
                            json.dumps(script)],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["norms"],
                         ["stickman", "ponytail", "cross", "grin", "forest",
                          None, "cuB", None, None, "sparkles", "B"])
        first, second, third = out["spec"]
        self.assertEqual(first["set"], "class")
        self.assertEqual(first["mood"], "dusk")
        self.assertEqual(first["speak"], "mom")
        self.assertEqual(first["act"]["kai"]["pose"], "cross")
        self.assertEqual(first["act"]["kai"]["e"], "grin")
        self.assertEqual(first["act"]["mom"]["pose"], "idle")
        self.assertEqual(first["prop"], {"kind": "bag", "who": "B"})
        self.assertEqual(first["fx"][0]["kind"], "leaves")
        self.assertEqual(second["set"], "square")       # invented -> square
        self.assertNotIn("mood", second)                # -> set default
        self.assertNotIn("speak", second)
        self.assertNotIn("prop", second)
        self.assertEqual(second["act"]["kai"]["e"], "grin")
        self.assertEqual(second["fx"][0]["kind"], "leaves")
        self.assertEqual(second["rain"], 0.4)           # whitelisted fx key
        self.assertEqual(third["set"], "beach")
        self.assertEqual(third["mood"], "storm")        # fx finale

    def test_consumption_side_guards_present(self):
        main = (ROOT / "engine/main.js").read_text()
        avatar = (ROOT / "engine/avatar.js").read_text()
        fx = (ROOT / "engine/fx.js").read_text()
        story = (ROOT / "engine/story.py").read_text()
        # No unguarded dict[...] lookups keyed by LLM enum values remain.
        self.assertIn("MOOD[normMood(sp.mood)]||MOOD[SETMOOD[sp.set]]||MOOD.day",
                      main)
        self.assertIn("normStyle(Q.get('style'))", main)
        self.assertIn("normProp(sp.prop.kind)", main)
        self.assertIn("EXPR[normExpr(name)]||EXPR.neutral", avatar)
        self.assertIn("normHair(o.hair)", avatar)
        self.assertIn("normPose(st.pose)", avatar)
        self.assertIn("KINDS[kind]", fx)
        self.assertIn("normTellKind(f.kind,null)", fx)
        self.assertIn('VOICES.get(norm_voice(v), VOICES["n"])', story)
        self.assertIn("amb_level.get(norm_ambience", story)
        self.assertIn("kind = norm_sfx(kind)", story)
        self.assertIn("mood = norm_music(mood)", story)
        self.assertNotIn("amb_level[b[", story)
        self.assertNotIn("VOICES[v]", story)


if __name__ == "__main__":
    unittest.main()
