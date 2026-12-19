import importlib
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import hindi_guard as hg  # noqa: E402
import stickman2d as s  # noqa: E402
import telegram_send as ts  # noqa: E402

HINDI = {"title": "इस दुनिया में झूठ वाला बादल",
         "description": "आरव ने सच बोलना सीखा।\n#hindi #shorts",
         "lang": "hi",
         "beats": [{"text": "इस दुनिया में हर झूठ पर बादल बनता था।"},
                   {"text": "आरव ने आख़िर सच बोल दिया।"}]}
ENGLISH = {"title": "In this world, lies make clouds",
           "description": "A boy learns to tell the truth. #shorts",
           "lang": "en",
           "beats": [{"text": "In this world, every lie made a cloud."},
                     {"text": "Aarav finally told the truth."}]}
HINGLISH = {"title": "Jhooth wala badal",
            "beats": [{"text": "Is duniya mein har jhooth par badal banta tha."}]}
MIXED = {"title": "झूठ वाला बादल",
         "beats": [{"text": "आरव स्कूल गया।"},
                   {"text": "Then the cloud rained on him."}]}


class TestHindiGuard(unittest.TestCase):
    def test_hindi_passes_english_hinglish_mixed_rejected(self):
        self.assertTrue(hg.is_hindi_script(HINDI))
        for bad in (ENGLISH, HINGLISH, MIXED):
            self.assertFalse(hg.is_hindi_script(bad), bad["title"])
            with self.assertRaises(ValueError):
                hg.assert_hindi_script(bad)

    def test_hashtags_and_emoji_ok_latin_word_not(self):
        self.assertEqual(hg.hindi_text_errors(
            "description", "मज़ेदार कहानी ☔ #hindi #shorts"), [])
        self.assertTrue(hg.hindi_text_errors("beat", "मज़ेदार story थी।"))

    def test_fallback_pool_is_hindi_and_long_enough(self):
        script = hg.fallback_hindi_script()
        self.assertTrue(hg.is_hindi_script(script))
        self.assertGreaterEqual(len(script["beats"]), 28)  # write_story gate

    def test_prompt_is_hindi_only(self):
        self.assertIn("HINDI ONLY", hg.HINDI_ONLY_PROMPT)
        self.assertIn("Devanagari", hg.HINDI_ONLY_PROMPT)
        self.assertIn("इस दुनिया में", hg.HINDI_ONLY_PROMPT)


class TestStickmanGate(unittest.TestCase):
    def test_english_script_replaced_by_hindi_builtin(self):
        script = s.ensure_hindi_script(ENGLISH, topic="lantern")
        self.assertTrue(hg.is_hindi_script(script))
        self.assertIn("लालटेन", script["title"])

    def test_hindi_script_kept(self):
        script = s.ensure_hindi_script(HINDI)
        self.assertEqual(script["title"], HINDI["title"])
        self.assertEqual(len(script["beats"]), 2)

    def test_all_builtins_are_hindi(self):
        for topic in ("lantern", "umbrella", "bus"):
            self.assertTrue(hg.is_hindi_script(s.pick_builtin(topic)), topic)


class TestTelegramGate(unittest.TestCase):
    def _script_file(self, script):
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(script, f, ensure_ascii=False)
        self.addCleanup(os.unlink, path)
        return path

    def test_english_stickman_never_sent(self):
        path = self._script_file(ENGLISH)
        with mock.patch.object(ts, "send_video") as send, \
                mock.patch.dict(os.environ,
                                {"TG_TOKEN": "x", "TG_CHAT_ID": "1"}):
            rc = ts.main(["v.mp4", "--script", path, "--style", "stickman2d"])
        self.assertEqual(rc, 2)
        send.assert_not_called()

    def test_stickman_without_script_refused(self):
        with mock.patch.object(ts, "send_video") as send, \
                mock.patch.dict(os.environ,
                                {"TG_TOKEN": "x", "TG_CHAT_ID": "1"}):
            rc = ts.main(["v.mp4", "--style", "stickman2d"])
        self.assertEqual(rc, 2)
        send.assert_not_called()

    def test_hindi_stickman_sent(self):
        path = self._script_file(HINDI)
        with mock.patch.object(ts, "send_video", return_value=True) as send, \
                mock.patch.dict(os.environ,
                                {"TG_TOKEN": "x", "TG_CHAT_ID": "1"}):
            rc = ts.main(["v.mp4", "--script", path, "--style", "stickman2d"])
        self.assertEqual(rc, 0)
        send.assert_called_once()


class TestWriteStoryGate(unittest.TestCase):
    """write_story honours DEFAULT_LANGUAGE=hi (the stickman2d.yml env)
    and rejects English in validate()/write_acts."""

    @classmethod
    def setUpClass(cls):
        os.environ["DEFAULT_LANGUAGE"] = "hi"
        os.environ.pop("LANGUAGE", None)
        import write_story as ws
        # Another test module may have imported it first (LANGUAGE=en);
        # reload so DEFAULT_LANGUAGE=hi takes effect like in the workflow.
        cls.ws = importlib.reload(ws)

    def test_default_language_env_means_hindi_prompt(self):
        self.assertEqual(self.ws.LANGUAGE, "hi")
        self.assertIn("HINDI ONLY", self.ws.HINDI_RULES)

    def test_validate_rejects_english_accepts_fallback(self):
        english = dict(ENGLISH, beats=[{"text": "Hello world, this is "
                                        "an English beat."}] * 30)
        with self.assertRaises(ValueError):
            self.ws.validate(english)
        ok = self.ws.validate(hg.fallback_hindi_script())
        self.assertTrue(hg.is_hindi_script(ok))

    def test_write_acts_retries_english_then_accepts_hindi(self):
        calls = []

        def fake_call(model, prompt, key=None, max_tokens=None):
            calls.append(prompt)
            if len(calls) == 1:  # act 1 in English -> must be rejected
                return {"title": "In this world", "characters": {"A": {"hair": "cap"}},
                        "beats": [{"text": "An English beat here."}] * 16}
            hindi_beats = [{"text": "आरव ने सच बोलना सीख लिया।"}] * 16
            if len(calls) == 2:
                return {"title": "इस दुनिया में बादल", "description": "सच की कहानी।",
                        "characters": {"A": {"hair": "cap"}}, "beats": hindi_beats}
            return {"beats": hindi_beats}

        story = self.ws.write_acts(fake_call, "m", "BASE", {"premise": "x"})
        self.assertEqual(len(calls), 4)  # 1 rejected + 3 Hindi acts
        self.assertIn("HINDI ONLY", calls[0])
        self.assertTrue(all(hg.is_hindi_script(
            {"title": story["title"], "beats": [b]})
            for b in story["beats"]))


if __name__ == "__main__":
    unittest.main()
