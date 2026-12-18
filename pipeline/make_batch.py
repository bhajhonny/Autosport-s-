"""Generate one video in each AutoShorts V2 visual style, sequentially for Windows stability."""
import os, sys, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
STYLES = ("roblox", "cartoon", "stickman")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from enums import norm_style
only = os.environ.get("VIDEO_STYLE", "all").strip().lower()
selected = STYLES if only == "all" else (norm_style(only),)
env = os.environ.copy()
env.setdefault("LANGUAGE", "en")
env.setdefault("WORKERS", "2")
env.setdefault("PYTHONUNBUFFERED", "1")
for index, style in enumerate(selected, 1):
    print(f"\n{'==='*68}\nAutoShorts V2: video {index}/{len(selected)} — {style.upper()}\n{'==='*68}", flush=True)
    run_env = env.copy(); run_env["VIDEO_STYLE"] = style
    result = subprocess.run([PY, str(ROOT / "pipeline" / "make_local.py")], cwd=ROOT, env=run_env)
    if result.returncode:
        raise SystemExit(f"{style} render failed with exit code {result.returncode}; earlier completed videos are preserved")
print("\nAll requested AutoShorts V2 videos are complete.", flush=True)
