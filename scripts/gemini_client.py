"""Gemini (Google AI Studio, free tier) for Sansad OS.

Use:
    from gemini_client import ask
    text = ask("Summarise this in one line: ...")

    python scripts/gemini_client.py "your prompt"   # one call
    python scripts/gemini_client.py --status        # usage today, no call made

Rules this module keeps:
- The key comes from GEMINI_API_KEY in a .env file (this folder's parent,
  i.e. the repo root, or D:/Sansad/.env). It is never printed, logged or saved.
- Flash models only (the model name must contain "flash").
- Free tier only. Nothing here can turn on billing; keep billing off for the
  Google Cloud project behind the key, or calls stop being free.
- Stays under local caps (GEMINI_MAX_RPM, GEMINI_MAX_RPD; defaults 5 and 20,
  below Google's free-tier limits) and never retries.
- The first rate-limit error (HTTP 429 / RESOURCE_EXHAUSTED) stops all calls
  until the daily reset, midnight Pacific time, when Google resets daily quotas.
- Free-tier prompts may be used by Google to improve its products: send only
  public data, never affidavits, PAN numbers, addresses or phone numbers.
"""
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

ROOT = Path(__file__).resolve().parent.parent          # the repo root
STATE = ROOT / '.gemini_usage.json'                     # git-ignored (root /* rule)
PACIFIC = ZoneInfo('America/Los_Angeles')

for env in (ROOT / '.env', ROOT.parent / '.env'):
    if env.is_file():
        load_dotenv(env, override=False)

MODEL = os.getenv('GEMINI_MODEL', 'gemini-3.8-flash')
MAX_RPM = int(os.getenv('GEMINI_MAX_RPM', '5'))
MAX_RPD = int(os.getenv('GEMINI_MAX_RPD', '20'))


class GeminiStopped(RuntimeError):
    """A free-tier limit was reached (locally or by Google); no call was made."""


def _today():
    return datetime.now(PACIFIC).strftime('%Y-%m-%d')


def _next_reset():
    now = datetime.now(PACIFIC)
    return (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


def _load():
    try:
        s = json.loads(STATE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        s = {}
    if s.get('day') != _today():
        s = {'day': _today(), 'count': 0, 'recent': [], 'stopped': None}
    return s


def _save(s):
    STATE.write_text(json.dumps(s, indent=1), encoding='utf-8')


def status():
    s = _load()
    return {'model': MODEL, 'day_pacific': s['day'], 'calls_today': s['count'],
            'daily_cap': MAX_RPD, 'per_minute_cap': MAX_RPM, 'stopped': s['stopped'],
            'key_present': bool(os.getenv('GEMINI_API_KEY'))}


def _check(s):
    if s['stopped']:
        raise GeminiStopped(f"Stopped: {s['stopped']}. Resets {_next_reset():%Y-%m-%d %H:%M} Pacific.")
    if s['count'] >= MAX_RPD:
        raise GeminiStopped(f'Daily cap of {MAX_RPD} calls reached. Resets {_next_reset():%Y-%m-%d %H:%M} Pacific.')
    now = time.time()
    s['recent'] = [t for t in s['recent'] if now - t < 60]
    if len(s['recent']) >= MAX_RPM:
        wait = 60 - (now - s['recent'][0])
        time.sleep(max(wait, 0) + 1)        # stay under the per-minute cap
        s['recent'] = [t for t in s['recent'] if time.time() - t < 60]


_client = None


def _get_client():
    global _client
    if _client is None:
        key = os.getenv('GEMINI_API_KEY')
        if not key:
            raise GeminiStopped('GEMINI_API_KEY is missing or empty in .env.')
        _client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1)))
    return _client


def ask(prompt, *, model=None, system=None, temperature=0.2, max_tokens=1024, json_reply=False, search=False):
    """One call to a Flash model. Returns the reply text.
    search=True lets the model use Google Search (free-tier grounding); its answers still need checking.
    Raises GeminiStopped if a limit is reached; never retries."""
    model = model or MODEL
    if 'flash' not in model.lower():
        raise ValueError(f'Only Flash models are allowed, not {model!r}.')
    s = _load()
    _check(s)
    client = _get_client()
    # count the attempt before sending, so a crash can't undercount
    s['count'] += 1
    s['recent'].append(time.time())
    _save(s)
    cfg = types.GenerateContentConfig(temperature=temperature, max_output_tokens=max_tokens,
                                      system_instruction=system,
                                      response_mime_type='application/json' if json_reply and not search else None,
                                      tools=[types.Tool(google_search=types.GoogleSearch())] if search else None)
    try:
        r = client.models.generate_content(model=model, contents=prompt, config=cfg)
    except errors.APIError as e:
        if e.code == 429 or 'RESOURCE_EXHAUSTED' in str(e.status):
            s = _load()
            s['stopped'] = f'Google free-tier limit reached ({e.status}) at {datetime.now(PACIFIC):%H:%M} Pacific'
            _save(s)
            raise GeminiStopped(s['stopped'] + '. No more calls today.') from None
        # report code and status only, so nothing sensitive is echoed
        raise RuntimeError(f'Gemini error {e.code} {e.status}') from None
    return r.text or ''


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if len(sys.argv) < 2 or sys.argv[1] == '--status':
        print(json.dumps(status(), indent=1))
        sys.exit(0)
    try:
        print(ask(' '.join(sys.argv[1:])))
    except GeminiStopped as e:
        print(e, file=sys.stderr)
        sys.exit(2)
