"""Telegram-safe video delivery: step-down compression, never fail on size.

Run #27 rendered for 68 minutes and then died in "Send to Telegram"
because the workflow compressed at a fixed 2200k and hard-failed when
the result exceeded Telegram's 50 MB bot limit (a ~3-minute story at
2200k + 128k audio is ~52 MB, so long stories always failed).

This module mirrors the movie repo's telegram_send approach:

* files already under the limit are sent as-is;
* bigger files get a Telegram copy through a step-down ladder
  (720x1280 crf24 -> 720x1280 crf26 -> 540x960 -> 360x640), each step
  capped by a maxrate computed from the duration so the result is
  sized to fit, and the actual size is verified before sending;
* if a step still overshoots, the bitrate target shrinks and retries
  before dropping to the next resolution;
* a 413 from Telegram forces one more re-encode at 70% of the target;
* if delivery still cannot fit, the caption goes out as a text message
  instead of failing the run -- the full-quality file stays in the
  workflow artifact either way.

The caption always ends with exactly one ``Repo: bhajhonny/Autosport-s-``
line (see telegram_caption.py); compression never touches it.

CLI (used by the generate workflow's stitch job)::

    TG_TOKEN=... TG_CHAT_ID=... python pipeline/telegram_send.py \
        out-roblox.mp4 --script script.json --style roblox
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from telegram_caption import telegram_caption, telegram_text  # noqa: E402
from hindi_guard import hindi_text_errors, script_hindi_errors  # noqa: E402

LIMIT_BYTES = 45_000_000  # headroom under Telegram's 50 MB bot limit

# (width, height, crf, audio_kbps) -- tried in order until one fits.
LADDER = (
    (720, 1280, 24, 96),
    (720, 1280, 26, 96),
    (540, 960, 26, 80),
    (360, 640, 28, 64),
)


def probe_duration(path):
    """Seconds, via ffprobe; 0.0 when unknown (ladder still bounds size)."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=60, check=True,
        ).stdout.strip()
        return max(0.0, float(out))
    except Exception:
        return 0.0


def maxrate_kbps(target_bytes, duration_s, audio_kbps):
    """Video bitrate cap so video+audio lands near target_bytes."""
    if duration_s <= 0:
        return 1200
    total_kbps = target_bytes * 8 / duration_s / 1000
    # 8% container/overshoot headroom, floor so tiny targets still encode.
    return max(120, int(total_kbps * 0.92) - audio_kbps)


def _encode(src, dst, width, height, crf, audio_kbps, cap_kbps):
    cmd = [
        "ffmpeg", "-v", "error", "-y", "-i", src,
        "-vf", f"scale={width}:{height}:flags=lanczos,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
        "-maxrate", f"{cap_kbps}k", "-bufsize", f"{cap_kbps * 2}k",
        "-c:a", "aac", "-b:a", f"{audio_kbps}k", "-ar", "44100",
        "-movflags", "+faststart", dst,
    ]
    subprocess.run(cmd, check=True, timeout=1800)
    return os.path.getsize(dst)


def ensure_telegram_copy(src, limit=LIMIT_BYTES, duration_s=None, log=print):
    """Return a path to a copy of *src* that is <= limit bytes.

    The original file is never modified. Raises only if even the
    smallest ladder step cannot fit (callers turn that into a text
    fallback rather than a failed run).
    """
    size = os.path.getsize(src)
    log(f"telegram: {src} is {size / 1e6:.1f} MB (limit {limit / 1e6:.0f} MB)")
    if size <= limit:
        return src
    if duration_s is None:
        duration_s = probe_duration(src)
    stem, _ = os.path.splitext(src)
    dst = f"{stem}-tg.mp4"
    target = limit
    for width, height, crf, audio_kbps in LADDER:
        for attempt in range(3):
            cap = maxrate_kbps(target, duration_s, audio_kbps)
            got = _encode(src, dst, width, height, crf, audio_kbps, cap)
            log(f"telegram: {width}x{height} crf{crf} cap {cap}k "
                f"-> {got / 1e6:.1f} MB")
            if got <= limit:
                return dst
            # Overshoot: shrink the target by the observed ratio and retry
            # at this resolution before stepping down.
            target = int(target * (limit / got) * 0.95)
        target = limit  # next resolution starts from the full budget
    raise RuntimeError(
        f"could not compress {src} under {limit / 1e6:.0f} MB "
        f"(smallest step still {os.path.getsize(dst) / 1e6:.1f} MB)")


def _post(token, method, data, files=None):
    import requests  # in requirements.txt; imported lazily for tests

    resp = requests.post(
        f"https://api.telegram.org/bot{token}/{method}",
        data=data, files=files, timeout=600)
    return resp


def send_video(token, chat_id, path, caption, limit=LIMIT_BYTES, log=print):
    """Send *path* as a Telegram video; size problems never raise.

    Returns True when the video was delivered, False when only the
    caption text could be sent. Non-size API errors still raise so a
    bad token/chat is not silently swallowed.
    """
    caption = telegram_caption(caption)
    try:
        send_path = ensure_telegram_copy(path, limit=limit, log=log)
    except Exception as e:  # compression could not fit: text fallback
        log(f"telegram: compression failed ({e}); sending caption as text")
        _post(token, "sendMessage",
              {"chat_id": chat_id, "text": telegram_text(caption)})
        return False
    for attempt in range(2):
        with open(send_path, "rb") as fh:
            resp = _post(token, "sendVideo",
                         {"chat_id": chat_id, "caption": caption,
                          "supports_streaming": "true"},
                         files={"video": fh})
        if resp.status_code == 200:
            log(f"telegram: sent {send_path} "
                f"({os.path.getsize(send_path) / 1e6:.1f} MB)")
            return True
        if resp.status_code == 413 and attempt == 0:
            log("telegram: 413 too large; re-encoding at 70% target")
            try:
                send_path = ensure_telegram_copy(
                    path, limit=int(limit * 0.7), log=log)
                continue
            except Exception as e:
                log(f"telegram: re-encode failed ({e}); caption as text")
                break
        raise RuntimeError(
            f"Telegram sendVideo failed: HTTP {resp.status_code} "
            f"{resp.text[:300]}")
    _post(token, "sendMessage",
          {"chat_id": chat_id, "text": telegram_text(caption)})
    return False


def assert_stickman_hindi(script_path, style, caption=None):
    """Last gate before Telegram: stickman2d/cat_dialogue are Hindi-only.

    Refuses (raises ValueError) when there is no script to prove the
    story is Hindi, when the script is English/non-Devanagari, or when
    an explicit caption is not Hindi. Other styles are untouched.
    """
    if style not in ("stickman2d", "stickman", "cat_dialogue"):
        return
    if not script_path:
        raise ValueError(
            f"{style} Telegram send refused: --script used-script.json "
            "is required to prove the story is Hindi")
    with open(script_path, encoding="utf-8") as f:
        errors = script_hindi_errors(json.load(f))
    if caption:
        body = caption.replace(f"[{style}]", " ")
        body = "\n".join(line for line in body.splitlines()
                          if not line.strip().startswith("Repo:"))
        errors += hindi_text_errors("caption", body, required=False)
    if errors:
        raise ValueError(
            f"{style} Telegram send refused, story is not Hindi-only: "
            + "; ".join(errors[:5]))

def caption_from_script(script_path, style):
    with open(script_path, encoding="utf-8") as f:
        d = json.load(f)
    base = f"[{style}] {d.get('title', 'AutoShorts V2')}\n\n{d.get('description', '')}"
    return telegram_caption(base)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video")
    parser.add_argument("--script", help="script.json for title/description")
    parser.add_argument("--style", default="roblox")
    parser.add_argument("--caption", help="explicit caption (overrides --script)")
    args = parser.parse_args(argv)
    try:
        assert_stickman_hindi(args.script, args.style, args.caption)
    except (ValueError, OSError) as e:
        # Fail loudly instead of sending: an English stickman video
        # must never reach Telegram.
        print(f"telegram: {e}")
        return 2

    token = os.environ.get("TG_TOKEN", "")
    chat_id = os.environ.get("TG_CHAT_ID", "")
    if not token or not chat_id:
        print("telegram: TG_TOKEN/TG_CHAT_ID not set; skipping send")
        return 0
    if args.caption:
        caption = args.caption
    elif args.script:
        caption = caption_from_script(args.script, args.style)
    else:
        caption = f"[{args.style}] AutoShorts V2"
    ok = send_video(token, chat_id, args.video, caption)
    print("telegram: video delivered" if ok
          else "telegram: caption sent as text (video in artifact)")
    return 0  # size/delivery fallback must never fail the workflow


if __name__ == "__main__":
    raise SystemExit(main())
