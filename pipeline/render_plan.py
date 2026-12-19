"""Segment/shard planning for the parallel renderer.

One style used to render every frame on a single runner (68-88 min in
run #27). The video is already split into independent segments
(seg00.mp4, seg01.mp4, ...), so segments can be sharded across matrix
jobs: each shard renders an interleaved subset (shard 0 gets segments
0, 4, 8... so heavy late-story scenes spread evenly), then a stitch
job concatenates them with the shared audio.

Defaults are the speed/quality sweet spot for these flat-shaded
scenes: 720x1280 (the canvas size; the old dpr=1.5 rendered
1080x1920 and upscaled nothing -- the source art has no extra detail)
at 24 fps (animation is eased/puppet-style; 30 fps cost 25% more
frames for no visible gain). Both stay env-overridable
(RENDER_FPS / RENDER_DPR) for a higher-quality one-off.

CLI used by the workflow's prepare job to emit the matrix::

    python pipeline/render_plan.py --story engine/story.json \
        --styles roblox,cartoon,stickman --shards 4
    -> {"include": [{"style": ..., "shard": 0, "segments": "0,4,8"}, ...]}
"""
import argparse
import json
import math
import os
import sys

FPS = int(os.environ.get("RENDER_FPS", "24"))
SEG_FRAMES = int(os.environ.get("SEG_FRAMES", "240"))  # 10 s at 24 fps
SHARDS = int(os.environ.get("RENDER_SHARDS", "4"))


def segment_count(total_s, fps=FPS, seg_frames=SEG_FRAMES):
    if total_s <= 0:
        raise ValueError(f"story total must be positive, got {total_s!r}")
    return max(1, math.ceil(int(total_s * fps) / seg_frames))


def shard_segments(count, shards=SHARDS):
    """Interleaved segment lists, one per shard, covering 0..count-1."""
    shards = max(1, min(int(shards), count))
    return [[i for i in range(count) if i % shards == s]
            for s in range(shards)]


def matrix(styles, total_s, shards=SHARDS, fps=FPS, seg_frames=SEG_FRAMES):
    count = segment_count(total_s, fps, seg_frames)
    per_shard = shard_segments(count, shards)
    include = []
    for style in styles:
        for shard, segments in enumerate(per_shard):
            include.append({
                "style": style,
                "shard": shard,
                "segments": ",".join(str(i) for i in segments),
            })
    return {"include": include, "segments": count}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--story", default="engine/story.json")
    parser.add_argument("--styles", default="roblox,cartoon,stickman")
    parser.add_argument("--shards", type=int, default=SHARDS)
    parser.add_argument("--fps", type=int, default=FPS)
    parser.add_argument("--seg-frames", type=int, default=SEG_FRAMES)
    args = parser.parse_args(argv)
    with open(args.story, encoding="utf-8") as f:
        total = json.load(f)["total"]
    styles = [s.strip() for s in args.styles.split(",") if s.strip()]
    plan = matrix(styles, total, args.shards, args.fps, args.seg_frames)
    # Matrix include only on stdout (workflow captures it); summary to stderr.
    print(f"render plan: {total:.1f}s, {plan['segments']} segments, "
          f"{len(plan['include'])} shard jobs", file=sys.stderr)
    print(json.dumps({"include": plan["include"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
