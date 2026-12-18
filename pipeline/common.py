import os, json, urllib.request, urllib.parse
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

try:  # pipeline/ on sys.path (how approvals.py / draft_and_notify.py import us)
    from telegram_caption import telegram_caption, telegram_text
except ImportError:  # imported as pipeline.common from the repo root
    from pipeline.telegram_caption import telegram_caption, telegram_text

def require_env(name):
    """Return env var or fail with a clear message naming the missing secret."""
    v = os.environ.get(name, "").strip()
    if not v or v == "...":
        raise SystemExit(
            f"Missing {name}. Add it as a GitHub repository secret "
            f"(Settings > Secrets and variables > Actions) or set it in your environment."
        )
    return v

def yt():
    c = Credentials(None, refresh_token=require_env("YT_REFRESH_TOKEN"),
                    token_uri="https://oauth2.googleapis.com/token",
                    client_id=require_env("YT_CLIENT_ID"),
                    client_secret=require_env("YT_CLIENT_SECRET"),
                    scopes=["https://www.googleapis.com/auth/youtube"])
    c.refresh(Request())
    return build("youtube", "v3", credentials=c)

# Methods whose payload is a media caption (1024) vs a text message (4096).
_TG_CAPTION_METHODS = {"sendPhoto", "sendVideo", "sendDocument", "sendAnimation",
                       "sendAudio", "sendVoice", "sendVideoNote",
                       "editMessageCaption"}
_TG_TEXT_METHODS = {"sendMessage", "editMessageText"}

def tg(method, **kw):
    # Every Telegram message/caption names this repo, exactly once, within
    # Telegram's length limits. Idempotent, so call sites may also apply
    # telegram_caption()/telegram_text() themselves. Non-message calls
    # (getUpdates, answerCallbackQuery, ...) pass through untouched.
    if method in _TG_CAPTION_METHODS and kw.get("caption") is not None:
        kw["caption"] = telegram_caption(kw["caption"])
    elif method in _TG_TEXT_METHODS and kw.get("text") is not None:
        kw["text"] = telegram_text(kw["text"])
    url = f"https://api.telegram.org/bot{require_env('TG_TOKEN')}/{method}"
    data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in kw.items()}
    req = urllib.request.Request(url, urllib.parse.urlencode(data).encode())
    return json.loads(urllib.request.urlopen(req, timeout=60).read())

def load(p, d):
    if not os.path.exists(p):
        return d
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def save(p, o):
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, indent=1, ensure_ascii=False)
