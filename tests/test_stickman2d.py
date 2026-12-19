import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import stickman2d as s

class TestStickman2d(unittest.TestCase):
    def test_builtin_hindi_stories(self):
        for topic in ("lantern", "umbrella", "bus"):
            script = s.pick_builtin(topic)
            self.assertGreaterEqual(len(script["beats"]), 5)
            self.assertTrue(any("\u0900" <= c <= "\u097f"
                                for c in script["beats"][0]["text"]))
    def test_normalize_falls_back(self):
        script = s.normalize_script({"title": "x", "beats": [
            {"text": "नमस्ते दुनिया", "set": "moon", "mood": "lava",
             "A": {"pose": "fly", "e": "meh"}, "voice": "z"}]})
        b = script["beats"][0]
        self.assertEqual((b["set"], b["mood"], b["voice"]),
                         ("street", "dusk", "n"))
        self.assertEqual(b["A"], {"pose": "talk", "e": "neutral"})
    def test_english_script_falls_back_to_hindi_builtin(self):
        # Hindi-only: an English fresh story is never rendered.
        script = s.ensure_hindi_script(
            {"title": "In this world", "lang": "en", "beats": [
                {"text": "Every lie made a cloud appear."}]}, topic="bus")
        self.assertIn("बस", script["title"])
        for b in script["beats"]:
            self.assertTrue(any("\u0900" <= c <= "\u097f" for c in b["text"]))
            self.assertFalse(any("a" <= c.lower() <= "z" for c in b["text"]))
    def test_estimate_words_covers_span(self):
        words = s.estimate_words("एक दो तीन चार", 1.0, 2.0)
        self.assertEqual(len(words), 4)
        self.assertAlmostEqual(words[0][1], 1.0)
        self.assertAlmostEqual(words[-1][2], 3.0)
    def test_frame_renders(self):
        script = s.pick_builtin("lantern")
        script["beats"][0].update(start=0.35, dur=2.0)
        script["beats"][0]["words"] = s.estimate_words(
            script["beats"][0]["text"], 0.35, 2.0)
        img = s.render_frame(script, 1.0, 20)
        self.assertEqual(img.size, (720, 1280))
    def test_sfx_synth(self):
        for kind in ("chime", "whoosh", "boom", "heartbeat"):
            self.assertGreater(len(s.synth_sfx(kind)), 1000)

if __name__ == "__main__":
    unittest.main()
