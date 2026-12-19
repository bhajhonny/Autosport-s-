#!/bin/bash
# usage: bash pipeline/make_video.sh script.json out.mp4
# (needs python deps: kokoro-onnx soundfile numpy; node deps in engine/)
#
# PHASE splits the work so the workflow can shard segments across
# matrix jobs (run #27 rendered 68-88 min/style on one runner):
#   PHASE=audio   voice/music only -> engine/story.json + engine/audio.wav
#                 (identical for every style, so it runs ONCE, not 3x)
#   PHASE=render  render SEGMENTS="0,4,8" (default: all) -> engine/seg*.mp4
#                 needs engine/story.json from the audio phase
#   PHASE=stitch  concat engine/seg*.mp4 + engine/audio.wav -> out.mp4
#   PHASE=all     everything on one machine (default, local use)
# Speed knobs: RENDER_FPS (24), RENDER_DPR (1 = 720x1280), SEG_FRAMES
# (240), PARALLEL browsers per job (2; more thrashes SwiftShader).
set -euo pipefail
if [ $# -lt 2 ]; then echo "Usage: bash pipeline/make_video.sh <script.json> <out.mp4>" >&2; exit 2; fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPT="$(realpath "$1")"
OUT="$(realpath -m "$2")"
W="$ROOT/engine"
PHASE="${PHASE:-all}"
export RENDER_FPS="${RENDER_FPS:-24}" SEG_FRAMES="${SEG_FRAMES:-240}"
cd "$W"

if [ "$PHASE" = "all" ] || [ "$PHASE" = "audio" ]; then
  cp "$SCRIPT" script.json
  # --fail so an HTTP error page is never saved as a model file; download
  # to a temp name and move into place only on success.
  for pair in "kokoro.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx" \
              "voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"; do
    set -- $pair
    if [ ! -s "$1" ]; then
      echo "Downloading $1 ..."
      curl -fL --retry 3 -o "$1.tmp" "$2"
      mv "$1.tmp" "$1"
    fi
  done
  python3 story.py
  echo "Audio phase done: story.json + audio.wav"
  [ "$PHASE" = "audio" ] && exit 0
fi

if [ "$PHASE" = "all" ] || [ "$PHASE" = "render" ]; then
  [ -s story.json ] || { echo "engine/story.json missing; run PHASE=audio first" >&2; exit 1; }
  python3 -m http.server 8124 >/dev/null 2>&1 &
  HP=$!
  trap 'kill "$HP" 2>/dev/null || true' EXIT
  for _ in $(seq 1 30); do
    curl -sf -o /dev/null "http://localhost:8124/" && break
    sleep 0.5
  done
  N=$(python3 -c "import json,math,os;print(math.ceil(int(json.load(open('story.json'))['total']*int(os.environ['RENDER_FPS']))/int(os.environ['SEG_FRAMES'])))")
  if [ "$N" -lt 1 ]; then echo "story.json total is empty; nothing to render" >&2; exit 1; fi
  if [ -n "${SEGMENTS:-}" ]; then
    LIST="$SEGMENTS"
  else
    LIST=$(seq -s, 0 $((N-1)))
    rm -f seg*.mp4 tmp_*.mp4
  fi
  NP=${PARALLEL:-2}
  echo "Rendering segments [$LIST] of $N with $NP browsers at ${RENDER_FPS}fps"
  # Split the list round-robin across NP workers; each worker reuses one
  # browser for all its segments (render.js accepts a comma list).
  python3 - "$LIST" "$NP" <<'PYEOF' | xargs -P "$NP" -I{} node render.js {}
import sys
segs = [s for s in sys.argv[1].split(",") if s != ""]
np_ = max(1, int(sys.argv[2]))
for w in range(np_):
    chunk = segs[w::np_]
    if chunk:
        print(",".join(chunk))
PYEOF
  for s in ${LIST//,/ }; do
    f=$(printf "seg%02d.mp4" "$s")
    [ -s "$f" ] || { echo "Missing $f; a render worker failed" >&2; exit 1; }
  done
  echo "Render phase done: [$LIST]"
  [ "$PHASE" = "render" ] && exit 0
fi

if [ "$PHASE" = "all" ] || [ "$PHASE" = "stitch" ]; then
  [ -s audio.wav ] || { echo "engine/audio.wav missing; run PHASE=audio first" >&2; exit 1; }
  ls seg*.mp4 >/dev/null 2>&1 || { echo "no engine/seg*.mp4 to stitch" >&2; exit 1; }
  ls seg*.mp4 | sort | sed "s/^/file /" > list.txt
  ffmpeg -v error -y -f concat -i list.txt -c copy v_all.mp4
  ffmpeg -v error -y -i v_all.mp4 -i audio.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:a aac -b:a 192k -ar 44100 -shortest -movflags +faststart "$OUT"
  echo "Wrote $OUT"
  exit 0
fi

echo "Unknown PHASE=$PHASE (audio|render|stitch|all)" >&2
exit 2
