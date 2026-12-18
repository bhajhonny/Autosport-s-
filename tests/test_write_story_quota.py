import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
os.environ.setdefault("GEMINI_API_KEY", "test-gem")
os.environ.setdefault("GEMINI_API_KEY_2", "test-gem2")
os.environ.setdefault("GROQ_API_KEY", "test-groq")
os.environ.setdefault("XAI_API_KEY", "test-xai")
import write_story as ws

class RetryTests(unittest.TestCase):
    def test_429_then_success_respects_retry_after(self):
        calls = {"n": 0}; sleeps = []
        def fn():
            calls["n"] += 1
            if calls["n"] < 3:
                raise ws.Quota("rate limit", status=429, retry_after=5)
            return {"ok": True}
        out = ws.call_with_retry("test", fn, sleep=sleeps.append, rand=lambda: 0)
        self.assertEqual(out, {"ok": True})
        self.assertEqual(calls["n"], 3)
        self.assertEqual(sleeps, [5, 5])

    def test_503_backoff_grows(self):
        sleeps = []
        def fn():
            raise ws.Quota("high demand", status=503)
        with self.assertRaises(ws.Quota):
            ws.call_with_retry("test", fn, sleep=sleeps.append, rand=lambda: 0)
        self.assertEqual(sleeps, [10.0, 20.0, 40.0])  # MAX_ATTEMPTS=4 default

    def test_persistent_failure_exhausts(self):
        calls = {"n": 0}
        def fn():
            calls["n"] += 1
            raise ws.Quota("quota", status=429, retry_after=1)
        with self.assertRaises(ws.Quota):
            ws.call_with_retry("test", fn, sleep=lambda s: None, rand=lambda: 0)
        self.assertEqual(calls["n"], ws.MAX_ATTEMPTS)

    def test_retry_after_parsing(self):
        self.assertEqual(ws._retry_after({"Retry-After": "12"}, ""), 12.0)
        self.assertAlmostEqual(ws._retry_after(None, "Please try again in 7.5s"), 7.5)
        self.assertAlmostEqual(ws._retry_after(None, "try again in 500ms"), 0.5)
        self.assertEqual(ws._retry_after(None, '{"retryDelay": "33s"}'), 33.0)

    def test_candidate_order_and_key_rotation(self):
        cands = ws.candidates()
        providers = [c[0] for c in cands]
        self.assertEqual(providers[0], "gemini")
        self.assertIn("xai", providers)
        # Gemini lite before flash-latest; Groq 20b before 120b
        models = [c[1] for c in cands]
        self.assertLess(models.index("gemini-3.5-flash-lite"), models.index("gemini-flash-latest"))
        self.assertLess(models.index("openai/gpt-oss-20b"), models.index("openai/gpt-oss-120b"))
        # both Gemini keys present in rotation
        gem_keys = {c[2] for c in cands if c[0] == "gemini"}
        self.assertEqual(len(gem_keys), 2)

    def test_token_budgets_smaller(self):
        self.assertLessEqual(ws.PLAN_MAX_TOKENS, 1000)
        self.assertLessEqual(ws.ACT_MAX_TOKENS, 3000)

if __name__ == "__main__":
    unittest.main()
