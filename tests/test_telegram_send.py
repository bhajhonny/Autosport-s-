"""Telegram step-down compression: run #27 died on the 50 MB limit."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import telegram_send as ts  # noqa: E402


def _file(size):
    fd, path = tempfile.mkstemp(suffix=".mp4")
    with os.fdopen(fd, "wb") as f:
        f.truncate(size)
    return path


class MaxrateTest(unittest.TestCase):
    def test_long_video_cap_fits_limit(self):
        # 200 s story: old fixed 2200k+128k = ~58 MB (run #27 failure).
        cap = ts.maxrate_kbps(45_000_000, 200, 96)
        total_mb = (cap + 96) * 1000 * 200 / 8 / 1e6
        self.assertLess(total_mb, 45)

    def test_unknown_duration_fallback(self):
        self.assertEqual(ts.maxrate_kbps(45_000_000, 0, 96), 1200)

    def test_floor(self):
        self.assertGreaterEqual(ts.maxrate_kbps(1_000_000, 3600, 96), 120)


class EnsureCopyTest(unittest.TestCase):
    def test_small_file_sent_as_is(self):
        src = _file(10_000_000)
        self.assertEqual(ts.ensure_telegram_copy(src, log=lambda *a: None), src)

    def test_ladder_steps_down_until_fit(self):
        src = _file(80_000_000)
        sizes = iter([60_000_000, 50_000_000, 44_000_000])
        calls = []

        def fake_encode(s, d, w, h, crf, ak, cap):
            calls.append((w, h, crf, cap))
            size = next(sizes)
            with open(d, "wb") as f:
                f.truncate(size)
            return size

        with mock.patch.object(ts, "_encode", fake_encode):
            out = ts.ensure_telegram_copy(
                src, duration_s=200, log=lambda *a: None)
        self.assertTrue(out.endswith("-tg.mp4"))
        self.assertEqual(os.path.getsize(out), 44_000_000)
        # First step is 720x1280 crf24; retries shrink the cap.
        self.assertEqual(calls[0][:3], (720, 1280, 24))
        self.assertLess(calls[1][3], calls[0][3])
        # Original untouched.
        self.assertEqual(os.path.getsize(src), 80_000_000)

    def test_impossible_raises_for_text_fallback(self):
        src = _file(80_000_000)

        def fake_encode(s, d, w, h, crf, ak, cap):
            with open(d, "wb") as f:
                f.truncate(60_000_000)
            return 60_000_000

        with mock.patch.object(ts, "_encode", fake_encode):
            with self.assertRaises(RuntimeError):
                ts.ensure_telegram_copy(src, duration_s=200,
                                        log=lambda *a: None)


class SendVideoTest(unittest.TestCase):
    def _resp(self, code, text=""):
        r = mock.Mock()
        r.status_code = code
        r.text = text
        return r

    def test_caption_keeps_single_repo_line(self):
        src = _file(1000)
        seen = {}

        def fake_post(token, method, data, files=None):
            seen.update(data)
            return self._resp(200)

        with mock.patch.object(ts, "_post", fake_post):
            ok = ts.send_video("tok", "123", src,
                               "[roblox] Title\n\nDesc", log=lambda *a: None)
        self.assertTrue(ok)
        self.assertTrue(seen["caption"].endswith(
            "Repo: bhajhonny/Autosport-s-"))
        self.assertEqual(seen["caption"].count("Repo: bhajhonny"), 1)

    def test_413_reencodes_then_sends(self):
        src = _file(1000)
        posts = [self._resp(413), self._resp(200)]
        with mock.patch.object(ts, "_post", side_effect=posts), \
                mock.patch.object(ts, "ensure_telegram_copy",
                                  side_effect=[src, src]) as ensure:
            ok = ts.send_video("tok", "123", src, "cap", log=lambda *a: None)
        self.assertTrue(ok)
        self.assertEqual(ensure.call_count, 2)
        self.assertEqual(ensure.call_args_list[1].kwargs["limit"],
                         int(ts.LIMIT_BYTES * 0.7))

    def test_size_failure_sends_text_not_raise(self):
        src = _file(1000)
        methods = []

        def fake_post(token, method, data, files=None):
            methods.append(method)
            return self._resp(200)

        with mock.patch.object(ts, "_post", fake_post), \
                mock.patch.object(ts, "ensure_telegram_copy",
                                  side_effect=RuntimeError("too big")):
            ok = ts.send_video("tok", "123", src, "cap", log=lambda *a: None)
        self.assertFalse(ok)
        self.assertEqual(methods, ["sendMessage"])


class CatDialogueHindiGateTest(unittest.TestCase):
    def test_cat_dialogue_requires_hindi_script(self):
        # The blue-cat dialogue format is Hindi-only like stickman2d:
        # no script (or an English one) must never reach Telegram.
        with self.assertRaises(ValueError):
            ts.assert_stickman_hindi(None, "cat_dialogue")
        fd, path = tempfile.mkstemp(suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write('{"title": "Cat story", "beats": '
                        '[{"text": "Where is my fish?"}]}')
            with self.assertRaises(ValueError):
                ts.assert_stickman_hindi(path, "cat_dialogue")
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
