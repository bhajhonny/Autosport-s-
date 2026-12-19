"""Shard planning: every segment rendered exactly once, evenly spread."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import render_plan as rp  # noqa: E402


class SegmentCountTest(unittest.TestCase):
    def test_200s_story(self):
        # 200 s * 24 fps / 240 frames = 20 segments of 10 s.
        self.assertEqual(rp.segment_count(200), 20)

    def test_short_story_one_segment(self):
        self.assertEqual(rp.segment_count(3), 1)

    def test_bad_total(self):
        with self.assertRaises(ValueError):
            rp.segment_count(0)


class ShardTest(unittest.TestCase):
    def test_coverage_exactly_once(self):
        shards = rp.shard_segments(20, 4)
        flat = sorted(i for s in shards for i in s)
        self.assertEqual(flat, list(range(20)))

    def test_interleaved_balance(self):
        shards = rp.shard_segments(21, 4)
        self.assertEqual(shards[0], [0, 4, 8, 12, 16, 20])
        sizes = [len(s) for s in shards]
        self.assertLessEqual(max(sizes) - min(sizes), 1)

    def test_more_shards_than_segments(self):
        self.assertEqual(rp.shard_segments(2, 4), [[0], [1]])


class MatrixTest(unittest.TestCase):
    def test_three_styles_four_shards(self):
        plan = rp.matrix(["roblox", "cartoon", "stickman"], 200, shards=4)
        self.assertEqual(len(plan["include"]), 12)
        for style in ("roblox", "cartoon", "stickman"):
            segs = sorted(
                int(i) for e in plan["include"] if e["style"] == style
                for i in e["segments"].split(","))
            self.assertEqual(segs, list(range(20)))


if __name__ == "__main__":
    unittest.main()
