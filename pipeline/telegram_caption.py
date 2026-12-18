"""Repo attribution line for every Telegram message/caption from this repo.

Bharat runs several video repos whose output lands in the same Telegram
chat, so every Telegram send must say which repo produced it.  All send
sites funnel their text/caption through :func:`with_repo_line` (directly,
or via ``common.tg``) so the line is added exactly once and is never the
part that gets truncated away.

Telegram limits: captions 1024 characters, text messages 4096.  Length is
measured in UTF-16 code units (how Telegram counts), so emoji-heavy text
is truncated a little earlier rather than rejected by the API.
"""

REPO_LINE = "Repo: bhajhonny/Autosport-s-"
CAPTION_LIMIT = 1024
TEXT_LIMIT = 4096


def _units(text):
    """Length in UTF-16 code units (astral-plane chars such as emoji = 2)."""
    return len(text.encode("utf-16-le")) // 2


def _truncate(text, max_units):
    """Longest prefix of *text* fitting in *max_units* UTF-16 code units."""
    if _units(text) <= max_units:
        return text
    out, used = [], 0
    for ch in text:
        w = 2 if ord(ch) > 0xFFFF else 1
        if used + w > max_units:
            break
        out.append(ch)
        used += w
    return "".join(out)


def with_repo_line(text, limit=CAPTION_LIMIT):
    """Return *text* with exactly one ``REPO_LINE`` line, within *limit*.

    Idempotent: any existing repo line(s) are removed first and a single
    one is appended at the end, so applying this twice (e.g. at a call
    site and again in ``common.tg``) never duplicates it.  When the text
    is too long, the other text is truncated -- the repo line is kept.
    """
    if limit < _units(REPO_LINE):
        raise ValueError(f"limit {limit} cannot fit the repo line")
    body = "" if text is None else str(text)
    # Drop any pre-existing repo line(s) so the result has exactly one.
    body = "\n".join(
        line for line in body.split("\n") if line.strip() != REPO_LINE
    ).strip("\n")
    if not body.strip():
        return REPO_LINE
    budget = limit - _units(REPO_LINE) - 1  # room for "\n" + repo line
    body = _truncate(body, budget).rstrip()
    if not body:
        return REPO_LINE
    return f"{body}\n{REPO_LINE}"


def telegram_caption(text):
    """Caption for sendVideo/sendDocument/etc. (1024-char limit)."""
    return with_repo_line(text, CAPTION_LIMIT)


def telegram_text(text):
    """Text for sendMessage (4096-char limit)."""
    return with_repo_line(text, TEXT_LIMIT)
