"""Hand one shared story script from the write-story job to parallel renders.

The generate workflow used to run the whole pipeline (LLM story writing
included) once per visual style, sequentially, to protect free-tier LLM
quota.  Now the story is written exactly once in a single job and passed to
the parallel style-render matrix as an artifact, so the render jobs make no
LLM calls at all and can safely run at the same time.

This helper covers the two pieces of glue that split needs:

``prepare``
    Validate the shared ``script.json`` and stamp it with the rendering
    job's ``visual_style``.  (The engine itself picks the style from the
    ``VIDEO_STYLE`` environment variable; the field keeps each style's
    uploaded script artifact self-describing.)

``fanout-history``
    Record the shared story's title/concept in *every* selected style's
    history files.  ``write_story.py`` only appends to the one style it ran
    as, so without this the other styles could repeat the same premise on a
    later single-style run.  This runs once, in the write-story job, so no
    parallel render job ever writes state and there is no history race.

Stdlib only: the write-story job installs no pip dependencies.
"""
import argparse
import copy
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from enums import sanitize_script  # noqa: E402

STYLES = ("roblox", "cartoon", "stickman")
HISTORY_CAP = 100  # matches the cap write_story.py applies to concepts


def validate_script(data):
    """Raise ValueError unless *data* looks like a write_story.py script."""
    if not isinstance(data, dict):
        raise ValueError("script must be a JSON object")
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("script needs a non-empty string title")
    beats = data.get("beats")
    if not isinstance(beats, list) or not beats:
        raise ValueError("script needs a non-empty beats list")
    for i, beat in enumerate(beats):
        if not isinstance(beat, dict) or not str(beat.get("text", "")).strip():
            raise ValueError(f"beat {i} needs non-empty text")
    # Invented LLM enum values (lang/style/set/cam/voice/music/amb/sfx/...)
    # are normalised to safe defaults instead of failing the render job.
    return sanitize_script(data)


def load_script(path):
    with open(path, encoding="utf-8") as f:
        return validate_script(json.load(f))


def _write_json_atomic(path, data):
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, path)  # same-path prepare (in == out) is safe
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def prepare(src, dst, style):
    """Validate *src*, stamp visual_style=*style*, write to *dst*."""
    style = str(style).strip().lower()
    if style not in STYLES:
        raise ValueError(f"style must be one of {STYLES}, got {style!r}")
    data = copy.deepcopy(load_script(src))
    data["visual_style"] = style
    _write_json_atomic(dst, data)
    return data


def parse_styles(text):
    styles = [s.strip().lower() for s in str(text).split(",") if s.strip()]
    if not styles or any(s not in STYLES for s in styles):
        raise ValueError(f"styles must be a comma list from {STYLES}, got {text!r}")
    # Preserve caller order, drop duplicates.
    return list(dict.fromkeys(styles))


def _load_list(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"{path} must contain a JSON list")
    return data


def fanout_history(script_path, styles, state_dir="state"):
    """Append the shared story to each selected style's history files.

    Idempotent: a title/concept already recorded for a style is not
    duplicated, so re-running after a partial failure is safe.  Returns a
    {style: {"title_added": bool, "concept_added": bool}} summary.
    """
    script = load_script(script_path)
    title = script["title"].strip()

    # The concept write_story.py recorded (premise/twist/...) lives in the
    # history of whichever style it ran as; reuse it for the other styles.
    source_concept = None
    for style in STYLES:
        concepts = _load_list(os.path.join(state_dir, f"past_concepts_{style}.json"))
        for entry in reversed(concepts):
            if isinstance(entry, dict) and entry.get("title") == title:
                source_concept = entry
                break
        if source_concept is not None:
            break

    summary = {}
    for style in styles:
        titles_path = os.path.join(state_dir, f"past_titles_{style}.json")
        titles = _load_list(titles_path)
        title_added = title not in titles
        if title_added:
            titles.append(title)
            _write_json_atomic(titles_path, titles[-HISTORY_CAP:])

        concepts_path = os.path.join(state_dir, f"past_concepts_{style}.json")
        concepts = _load_list(concepts_path)
        concept_added = not any(
            isinstance(e, dict) and e.get("title") == title for e in concepts
        )
        if concept_added:
            entry = copy.deepcopy(source_concept) if source_concept else {"title": title}
            entry["title"] = title
            entry["style"] = style
            concepts.append(entry)
            _write_json_atomic(concepts_path, concepts[-HISTORY_CAP:])

        summary[style] = {"title_added": title_added, "concept_added": concept_added}
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("prepare", help="stamp a shared script for one style")
    p.add_argument("--style", required=True)
    p.add_argument("src")
    p.add_argument("dst")

    p = sub.add_parser("fanout-history", help="record the story in all styles' history")
    p.add_argument("--styles", required=True, help="comma list, e.g. roblox,cartoon,stickman")
    p.add_argument("--script", default="script.json")
    p.add_argument("--state-dir", default="state")

    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            data = prepare(args.src, args.dst, args.style.strip().lower())
            print(f"prepared {args.dst} for style {data['visual_style']}: "
                  f"{data['title']!r} ({len(data['beats'])} beats)")
        else:
            summary = fanout_history(args.script, parse_styles(args.styles), args.state_dir)
            print("history fan-out:", json.dumps(summary))
    except (OSError, ValueError) as e:
        print(f"story_handoff: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
