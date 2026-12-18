"""Tests for the Telegram repo-attribution line.

Every Telegram send from this repo must carry exactly one
``Repo: bhajhonny/Autosport-s-`` line, within Telegram's limits
(caption 1024, text 4096), truncating other text instead of the repo line.
Stdlib only; no network.  Run: python -m pytest tests/test_telegram_caption.py
(or plain python).
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import telegram_caption as tc  # noqa: E402

REPO = "Repo: bhajhonny/Autosport-s-"


def units(s):
    return len(s.encode("utf-16-le")) // 2


class WithRepoLineTest(unittest.TestCase):
    def test_exact_repo_line(self):
        self.assertEqual(tc.REPO_LINE, REPO)

    def test_appends_line(self):
        self.assertEqual(tc.telegram_caption("hello"), f"hello\n{REPO}")
        self.assertEqual(tc.telegram_text("hello"), f"hello\n{REPO}")

    def test_empty_and_none(self):
        for empty in ("", None, "  \n\n"):
            self.assertEqual(tc.telegram_caption(empty), REPO)

    def test_idempotent(self):
        once = tc.telegram_caption("title\n\ndesc")
        self.assertEqual(tc.telegram_caption(once), once)
        self.assertEqual(tc.telegram_text(tc.telegram_text("x")), f"x\n{REPO}")

    def test_existing_line_not_duplicated_and_duplicates_collapsed(self):
        text = f"{REPO}\ntitle\n{REPO}\ndesc\n{REPO}  "
        out = tc.telegram_caption(text)
        self.assertEqual(out.split("\n").count(REPO), 1)
        self.assertTrue(out.endswith(REPO))
        self.assertIn("title", out)
        self.assertIn("desc", out)

    def test_caption_truncation_keeps_repo_line(self):
        out = tc.telegram_caption("x" * 5000)
        self.assertLessEqual(len(out), 1024)
        self.assertLessEqual(units(out), 1024)
        self.assertTrue(out.endswith("\n" + REPO))
        self.assertEqual(out.split("\n").count(REPO), 1)

    def test_text_truncation_keeps_repo_line(self):
        out = tc.telegram_text("y" * 9000)
        self.assertLessEqual(len(out), 4096)
        self.assertTrue(out.endswith("\n" + REPO))

    def test_emoji_truncation_respects_utf16_limit(self):
        out = tc.telegram_caption("\U0001F600" * 2000)  # each emoji = 2 units
        self.assertLessEqual(units(out), 1024)
        self.assertTrue(out.endswith(REPO))

    def test_short_text_untouched_apart_from_line(self):
        text = "[roblox] एक कहानी\n\nविवरण #shorts"
        self.assertEqual(tc.telegram_caption(text), text + "\n" + REPO)

    def test_limit_too_small_raises(self):
        with self.assertRaises(ValueError):
            tc.with_repo_line("hi", limit=5)


class SendSiteShapesTest(unittest.TestCase):
    """The exact caption/text shapes built at each Telegram send site."""

    def test_direct_style_captions(self):
        for style in ("roblox", "cartoon", "stickman"):
            base = f"[{style}] Title\n\n" + "desc " * 400
            out = tc.telegram_caption(base)
            self.assertTrue(out.startswith(f"[{style}] Title"), style)
            self.assertTrue(out.endswith(REPO), style)
            self.assertLessEqual(units(out), 1024, style)

    def test_draft_approval_caption(self):
        base = ("Title\n\n" + "d" * 300 +
                "\n\nPrivate on YouTube: https://studio.youtube.com/video/abc/edit")
        out = tc.telegram_caption(base)
        self.assertIn("Private on YouTube:", out)
        self.assertTrue(out.endswith(REPO))
        self.assertLessEqual(units(out), 1024)

    def test_approval_confirmation_text(self):
        out = tc.telegram_text("Title\nYouTube: public\nInstagram posted")
        self.assertEqual(
            out, f"Title\nYouTube: public\nInstagram posted\n{REPO}")


class SendSitesWiredTest(unittest.TestCase):
    """Guard: every Python Telegram send site routes through the helper.

    (The generate.yml sendDocument caption is built inline in the workflow
    YAML, which is updated separately -- it is not covered here.)
    """

    def read(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_common_tg_applies_helper(self):
        src = self.read("pipeline/common.py")
        self.assertIn("telegram_caption", src)
        self.assertIn("telegram_text", src)
        self.assertIn("sendMessage", src)
        self.assertIn("sendVideo", src)
        self.assertIn("sendDocument", src)

    def test_draft_and_notify_applies_helper(self):
        src = self.read("pipeline/draft_and_notify.py")
        self.assertIn("sendVideo", src)
        self.assertIn("telegram_caption(caption)", src)
        self.assertNotIn("caption[:1000]", src)

    def test_approvals_confirmation_applies_helper(self):
        src = self.read("pipeline/approvals.py")
        self.assertIn("sendMessage", src)
        self.assertIn("telegram_text(", src)
        # The Instagram caption is public-facing, not Telegram: no repo line.
        ig = src.split("def instagram")[1].split("for u in ups")[0]
        self.assertNotIn("telegram_", ig)
        self.assertNotIn(REPO, ig)


if __name__ == "__main__":
    unittest.main()
