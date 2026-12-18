"""Synthetic tests for the write-once / render-in-parallel story handoff.

No LLM, network, or rendering: a fake shared script.json is stamped for each
style and fanned out into per-style history files in a temp directory.
Run with: python -m pytest tests/test_story_handoff.py  (or plain python).
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import story_handoff as handoff  # noqa: E402

SCRIPT = {
    "title": "इस शहर में झूठ बोलने पर बारिश होती है",
    "description": "एक छोटी कहानी #shorts",
    "lang": "hi",
    "visual_style": "roblox",
    "characters": [{"name": "आरव"}],
    "beats": [{"text": "इस दुनिया में एक नियम था।", "voice": "n", "set": "square"}] * 30,
}


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


class HandoffTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.script = self.dir / "script.json"
        write_json(self.script, SCRIPT)
        self.state = self.dir / "state"
        # State as write_story.py (run as roblox) leaves it behind.
        write_json(self.state / "past_titles_roblox.json", ["पुरानी कहानी", SCRIPT["title"]])
        write_json(self.state / "past_titles_cartoon.json", ["कार्टून कहानी"])
        write_json(self.state / "past_concepts_roblox.json", [
            {"title": SCRIPT["title"], "premise": "झूठ पर बारिश", "style": "roblox"}])
        write_json(self.state / "past_concepts_cartoon.json", [])

    def tearDown(self):
        self.tmp.cleanup()

    def test_prepare_stamps_each_style_without_touching_source(self):
        for style in handoff.STYLES:
            out = self.dir / f"script-{style}.json"
            data = handoff.prepare(str(self.script), str(out), style)
            self.assertEqual(data["visual_style"], style)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["title"],
                             SCRIPT["title"])
        source = json.loads(self.script.read_text(encoding="utf-8"))
        self.assertEqual(source["visual_style"], "roblox")

    def test_prepare_in_place_is_safe(self):
        # The workflow stamps script.json in place inside each render job.
        handoff.prepare(str(self.script), str(self.script), "stickman")
        data = json.loads(self.script.read_text(encoding="utf-8"))
        self.assertEqual(data["visual_style"], "stickman")
        self.assertEqual(len(data["beats"]), 30)

    def test_prepare_rejects_bad_style_and_bad_script(self):
        with self.assertRaises(ValueError):
            handoff.prepare(str(self.script), str(self.dir / "x.json"), "anime")
        bad = self.dir / "bad.json"
        write_json(bad, {"title": "", "beats": []})
        with self.assertRaises(ValueError):
            handoff.prepare(str(bad), str(self.dir / "x.json"), "roblox")
        write_json(bad, {"title": "t", "beats": [{"text": "  "}]})
        with self.assertRaises(ValueError):
            handoff.prepare(str(bad), str(self.dir / "x.json"), "roblox")

    def test_fanout_records_story_in_every_style_once(self):
        summary = handoff.fanout_history(
            str(self.script), ["roblox", "cartoon", "stickman"], str(self.state))
        # roblox was already recorded by write_story.py; the others gain it.
        self.assertEqual(summary["roblox"], {"title_added": False, "concept_added": False})
        self.assertEqual(summary["cartoon"], {"title_added": True, "concept_added": True})
        self.assertEqual(summary["stickman"], {"title_added": True, "concept_added": True})

        for style in handoff.STYLES:
            titles = json.loads((self.state / f"past_titles_{style}.json")
                                .read_text(encoding="utf-8"))
            self.assertEqual(titles.count(SCRIPT["title"]), 1, style)
            concepts = json.loads((self.state / f"past_concepts_{style}.json")
                                  .read_text(encoding="utf-8"))
            mine = [c for c in concepts if c["title"] == SCRIPT["title"]]
            self.assertEqual(len(mine), 1, style)
            self.assertEqual(mine[0]["style"], style)
            self.assertEqual(mine[0]["premise"], "झूठ पर बारिश")  # concept carried over

        # Idempotent: a re-run (e.g. after a partial failure) adds nothing.
        again = handoff.fanout_history(
            str(self.script), ["roblox", "cartoon", "stickman"], str(self.state))
        self.assertTrue(all(not v["title_added"] and not v["concept_added"]
                            for v in again.values()))

    def test_fanout_single_style_and_parse_styles(self):
        self.assertEqual(handoff.parse_styles(" cartoon, cartoon "), ["cartoon"])
        with self.assertRaises(ValueError):
            handoff.parse_styles("all")
        summary = handoff.fanout_history(str(self.script), ["cartoon"], str(self.state))
        self.assertEqual(list(summary), ["cartoon"])
        self.assertFalse((self.state / "past_titles_stickman.json").exists())

    def test_cli_round_trip(self):
        env = dict(os.environ)
        r = subprocess.run(
            [sys.executable, str(ROOT / "pipeline" / "story_handoff.py"),
             "fanout-history", "--styles", "roblox,cartoon,stickman",
             "--script", str(self.script), "--state-dir", str(self.state)],
            capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run(
            [sys.executable, str(ROOT / "pipeline" / "story_handoff.py"),
             "prepare", "--style", "cartoon", str(self.script), str(self.script)],
            capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("cartoon", r.stdout)
        r = subprocess.run(
            [sys.executable, str(ROOT / "pipeline" / "story_handoff.py"),
             "prepare", "--style", "nope", str(self.script), str(self.script)],
            capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main()
