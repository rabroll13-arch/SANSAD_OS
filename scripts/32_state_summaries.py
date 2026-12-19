"""Writes a short plain-English summary of each state's Development report card with Gemini (free tier),
checks every number in it against the figures, and saves the ones that pass to data/state_summaries.json.

    python scripts/32_state_summaries.py            # write summaries that are missing or out of date
    python scripts/32_state_summaries.py --redo     # write them all again
    python scripts/32_state_summaries.py --check    # check saved summaries against today's figures; no calls

Figures come from scripts/dev_facts.js, which runs the built site's own code, so run 11_build_site.py first.
Only public figures from the site are sent. Several states go in one call to stay inside the free tier;
progress is saved after each call, so if a limit stops the run, the next run carries on.
A summary is kept only if every number in it appears in that state's figures.
"""
import hashlib
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gemini_client import MODEL, GeminiStopped, ask  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data/state_summaries.json'
BATCH = 6

SYSTEM = """You write short, neutral summaries of official figures about Indian states for a public, non-partisan website.
Rules:
- Use only the figures given. Never add facts, causes, history, comparisons or numbers that are not in the input.
- Copy numbers exactly as given (same units, Indian digit grouping, rupee sign). Do not round, convert or calculate new numbers.
- Use each measure's name as given; do not reinterpret it (for example, electricity per person is not generation or consumption).
- Call a union territory a union territory, not a state.
- Do not name any political party, leader or government, and do not praise or blame anyone. Do not say a change was caused by anyone.
- Plain English for a general reader, no jargon. Scores are out of 100 and are positions among states (100 = best), not targets.
- 3 or 4 sentences, 60 to 90 words. Write about the state in the third person.
- Cover: overall score and rank (or say there are too few figures for an overall score), the strongest and weakest sections,
  one or two standout measures compared with India, and, if given, how many measures got better or worse since its last election."""


def facts():
    r = subprocess.run(['node', str(ROOT / 'scripts/dev_facts.js')], capture_output=True, text=True, encoding='utf-8', check=True)
    return json.loads(r.stdout)


def compact(f):
    """The state's figures as short text: what Gemini sees and what the check uses."""
    L = [f"State: {f['state']}"]
    if f['overall_score'] is None:
        L.append(f"Overall score: none (too few figures; {len(f['sections'])} of 6 sections have scores)")
    else:
        L.append(f"Overall score: {f['overall_score']} out of 100 ({f['overall_band']}), {f['overall_rank']} of {f['of_states']} states")
    for s in sorted(f['sections'], key=lambda s: -s['score']):
        L.append(f"Section {s['section']}: score {s['score']}, rank {s['rank']}")
    for m in f['measures']:
        x = f"Measure {m['measure']} ({m['year']}): {m['value']}; India {m['india'] or 'n/a'}; rank {m['rank']} of {m['of']}"
        if m['lower_is_better']:
            x += '; lower is better'
        if m['since_election']:
            x += f"; since last election: {m['since_election']}"
        L.append(x)
    se = f['since_election']
    if se:
        L.append(f"Since its last election: {se['better']} measures better, {se['worse']} worse, of {se['measures']} with figures from before and after")
    elif f['governed_by'] and f['governed_by']['elected'] >= 2025:
        L.append('Since its last election: too soon to tell (no figures yet from after the election)')
    return '\n'.join(L)


def keys(f):
    """Headline figures the page compares before it shows a summary, so an out-of-date one is hidden."""
    se = f['since_election'] or {}
    return {'o': f['overall_score'], 'k': f['overall_rank'], 'b': se.get('better'), 'w': se.get('worse')}


def fingerprint(text):
    return hashlib.sha1(text.encode('utf-8')).hexdigest()[:12]


NUM = re.compile(r'\d[\d,]*(?:\.\d+)?')
ORD = re.compile(r'(\d+)(?:st|nd|rd|th)\b')
WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6}


def check(summary, ftext):
    """Numbers in the summary that do not appear in the state's figures (empty list = passes)."""
    allowed = {n.replace(',', '') for n in NUM.findall(ftext)} | {'100', '6'}
    s = ORD.sub(r'\1', summary)
    return sorted({n for n in NUM.findall(s) if n.replace(',', '') not in allowed})


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    F = facts()
    saved = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    texts = {f['state']: compact(f) for f in F}
    byst = {f['state']: f for f in F}

    if '--check' in sys.argv:
        for st, t in texts.items():
            s = saved.get(st)
            status = 'missing' if not s else 'out of date' if s['facts'] != fingerprint(t) else 'ok'
            bad = check(s['text'], t) if s else []
            print(f'{st:32} {status}{"  numbers not in figures: " + ", ".join(bad) if bad else ""}')
        return

    todo = [st for st, t in texts.items() if '--redo' in sys.argv or st not in saved or saved[st]['facts'] != fingerprint(t)]
    print(f'{len(todo)} states to write, {BATCH} per call, model {MODEL}')
    for i in range(0, len(todo), BATCH):
        part = todo[i:i + BATCH]
        prompt = ('Write one summary for each state below. Reply as JSON: {"summaries": [{"state": "...", "summary": "..."}]}, '
                  'using the state names exactly as given.\n\n' + '\n\n'.join(texts[st] for st in part))
        try:
            reply = ask(prompt, system=SYSTEM, temperature=0.2, max_tokens=8192, json_reply=True)
        except GeminiStopped as e:
            print('Stopped:', e)
            break
        try:
            got = {x['state']: x['summary'].strip() for x in json.loads(reply)['summaries']}
        except (ValueError, KeyError, TypeError):
            print('Reply was not in the expected form; these states are left for the next run:', ', '.join(part))
            continue
        for st in part:
            s = got.get(st)
            if not s:
                print(f'  {st}: no summary in the reply')
                continue
            bad = check(s, texts[st])
            if bad:
                print(f'  {st}: NOT saved, numbers not in its figures: {", ".join(bad)}')
                continue
            saved[st] = {'text': s, 'model': MODEL, 'date': date.today().isoformat(), 'facts': fingerprint(texts[st]), 'check': keys(byst[st])}
            print(f'  {st}: saved ({len(s.split())} words)')
        OUT.write_text(json.dumps(dict(sorted(saved.items())), ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{sum(1 for st in texts if st in saved and saved[st]["facts"] == fingerprint(texts[st]))} of {len(texts)} states have an up-to-date summary')


if __name__ == '__main__':
    main()
