import copy
import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import cat_dialogue as c


class TestCatDialogueScripts(unittest.TestCase):
    def test_all_builtin_scripts_valid(self):
        self.assertGreaterEqual(len(c.SCRIPTS), 4)
        topics = [s["topic"] for s in c.SCRIPTS]
        self.assertEqual(len(topics), len(set(topics)))
        for script in c.SCRIPTS:
            self.assertEqual(c.validate_script(script), [], script["topic"])

    def test_fifty_second_dialogue_no_narrator(self):
        for script in c.SCRIPTS:
            dur = c.estimate_duration(script)
            self.assertTrue(45 <= dur <= 55, (script["topic"], dur))
            speakers = [b["speak"] for b in script["beats"]]
            # Alternating character dialogue only: no narrator voice,
            # both the cat and the beetles get at least five lines.
            self.assertTrue(all(x != y for x, y in
                                  zip(speakers, speakers[1:])))
            self.assertGreaterEqual(speakers.count("A"), 5)
            self.assertGreaterEqual(speakers.count("B"), 5)
            for beat in script["beats"]:
                self.assertEqual(beat["voice"],
                                 "n" if beat["speak"] == "A" else "m")
                self.assertFalse(any("a" <= ch.lower() <= "z"
                                     for ch in beat["text"]))

    def test_pick_by_topic_and_rotation(self):
        self.assertEqual(c.pick_script("doodh")["topic"], "doodh")
        with self.assertRaises(ValueError):
            c.pick_script("no-such-topic")
        picked = {c.pick_script(today=date(2026, 12, d))["topic"]
                  for d in range(20, 28)}
        self.assertGreater(len(picked), 1)

    def test_validator_rejects_english_and_narrator(self):
        script = copy.deepcopy(c.pick_script("machhli"))
        script["beats"][0]["text"] = "Where is my fish?"
        self.assertTrue(any("beat 0" in e
                            for e in c.validate_script(script)))
        script = copy.deepcopy(c.pick_script("machhli"))
        script["beats"][1]["speak"] = "N"  # narrator is not allowed
        self.assertTrue(any("no narrator" in e
                            for e in c.validate_script(script)))
        script = copy.deepcopy(c.pick_script("machhli"))
        script["beats"] = script["beats"][:4]  # far under 50s
        self.assertTrue(any("duration" in e
                            for e in c.validate_script(script)))


class TestCatDialogueArt(unittest.TestCase):
    def _canvas(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGB", (720, 1280), (86, 156, 214))
        return img, ImageDraw.Draw(img, "RGBA")

    def test_blue_cat_draws_blue(self):
        img, d = self._canvas()
        head = c.draw_blue_cat(d, 274, 992, 1.12, "point", "angry",
                               1.0, speaking=True)
        self.assertAlmostEqual(head[0], 274)
        colours = img.getcolors(maxcolors=1000000)
        blue = sum(n for n, rgb in colours if rgb == c.CAT_BLUE)
        self.assertGreater(blue, 5000)

    def test_three_beetles_draw_three_colours(self):
        img, d = self._canvas()
        head = c.draw_bugs(d, 490, 992, 1.08, "wave", "grin", 1.0,
                           speaking=True, flip=True)
        self.assertAlmostEqual(head[0], 490)
        present = {rgb for _, rgb in img.getcolors(maxcolors=1000000)}
        for colour in c.BUG_COLOURS:
            self.assertIn(colour, present)

    def test_cat_props(self):
        img, d = self._canvas()
        for prop in ("fish", "cheese", "milk"):
            self.assertTrue(c.draw_cat_prop(d, prop, 360, 700, 1.0))
        self.assertFalse(c.draw_cat_prop(d, "lantern", 360, 700, 1.0))

    def test_install_renderer_dispatches_by_hair(self):
        class FakeStickman:
            def draw_character(self, *a, **k):
                return ("stickman", a[7])  # hair position

            def draw_prop(self, d, prop, x, y, t):
                return ("prop", prop)

        fake = c.install_renderer(FakeStickman())
        img, d = self._canvas()
        # Cat/beetle hair draws the new cast; other hair is untouched.
        head = fake.draw_character(d, 274, 992, 1.12, "talk", "grin",
                                   (58, 123, 213), "cat", (0, 0, 0),
                                   1.0, True)
        self.assertAlmostEqual(head[0], 274)
        self.assertEqual(
            fake.draw_character(d, 274, 992, 1.12, "talk", "grin",
                                (1, 2, 3), "cap", (0, 0, 0), 1.0, True),
            ("stickman", "cap"))
        # Installing twice must not wrap the wrapper.
        self.assertIs(c.install_renderer(fake), fake)

    @unittest.skipUnless(os.environ.get("CAT_DIALOGUE_FRAME_TEST"),
                         "set CAT_DIALOGUE_FRAME_TEST=1 for the full "
                         "stickman2d frame integration test (CI)")
    def test_full_frame_through_stickman_renderer(self):
        import stickman2d
        c.install_renderer(stickman2d)
        script = stickman2d.ensure_hindi_script(c.pick_script("machhli"))
        beat = script["beats"][0]
        beat.update(start=0.35, dur=2.0)
        beat["words"] = stickman2d.estimate_words(beat["text"], 0.35, 2.0)
        img = stickman2d.render_frame(script, 1.0, 50)
        self.assertEqual(img.size, (720, 1280))
        present = {rgb for _, rgb in img.getcolors(maxcolors=1000000)}
        self.assertIn(c.CAT_BLUE, present)


if __name__ == "__main__":
    unittest.main()
