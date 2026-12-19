"""Writes a short plain-English summary of each election on the Results page with Gemini (free tier),
checks every number in it against that election's figures, and saves the ones that pass to data/election_summaries.json.

    python -I scripts/34_election_summaries.py            # write summaries that are missing or out of date
    python -I scripts/34_election_summaries.py --redo     # write them all again
    python -I scripts/34_election_summaries.py --only LS2014,BE2024   # also write these again
    python -I scripts/34_election_summaries.py --check    # check saved summaries against today's figures; no calls

Figures come from elect_facts.py, which works them out from data/*.csv the same way the Results page does.
Only public results are sent. Several elections go in one call to stay inside the free tier; progress is saved
after each call, so if a limit stops the run, the next run carries on. The site shows a summary only while its
figures are unchanged.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from elect_facts import facts, fingerprint  # noqa: E402
from gemini_client import MODEL, GeminiStopped, ask  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / 'data/election_summaries.json'
BATCH = 8

SYSTEM = """You write short, neutral summaries of official Indian election results for a public, non-partisan website.
Rules:
- Use only the figures given. Never add facts, causes, history, context or numbers that are not in the input.
- Copy numbers exactly as given. Do not round, convert, add, subtract or calculate new numbers (no seat changes, no differences).
- Name parties as given, full name with the abbreviation in brackets the first time, abbreviation after that.
- Do not name any candidate or leader. Seat names are fine.
- No judgement or colour: no "landslide", "sweep", "wave", "rout", "dominant", "impressive", "disappointing" or similar.
  Do not say why anything happened.
- Say a party won a majority only if its seats are at least the majority mark given; otherwise say it was the largest party.
- For by-elections, say they were by-elections in single seats, not a general election, and do not talk about a majority.
- Start straight with the result: no "According to", "Official results show" or similar.
- Where a party is given only as a code (no full name), use the code alone.
- Plain English for a general reader. 3 or 4 sentences, 55 to 85 words.
- Cover: who won the most seats and with what vote share, the next party or two, turnout, and one or two of:
  women elected, the closest seat, deposits lost, NOTA, or (for Lok Sabha) the same parties' figures at the previous election."""

NUM = re.compile(r'\d[\d,]*(?:\.\d+)?')
ORD = re.compile(r'(\d+)(?:st|nd|rd|th)\b')


def check(summary, ftext):
    """Numbers in the summary that do not appear in the election's figures (empty list = passes)."""
    allowed = {n.replace(',', '') for n in NUM.findall(ftext)}
    s = ORD.sub(r'\1', summary)
    if re.match(r'(According|Official)', summary):
        return ['(opens with "According to" or "Official")']
    return sorted({n for n in NUM.findall(s) if n.replace(',', '') not in allowed})


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    texts = facts()
    saved = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    if '--check' in sys.argv:
        for i, t in texts.items():
            s = saved.get(i)
            status = 'missing' if not s else 'out of date' if s['facts'] != fingerprint(t) else 'ok'
            bad = check(s['text'], t) if s else []
            print(f'{i:26} {status}{"  numbers not in figures: " + ", ".join(bad) if bad else ""}')
        return
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else []
    todo = [i for i, t in texts.items() if '--redo' in sys.argv or i in only or i not in saved or saved[i]['facts'] != fingerprint(t)]
    print(f'{len(todo)} elections to write, {BATCH} per call, model {MODEL}')
    for n in range(0, len(todo), BATCH):
        part = todo[n:n + BATCH]
        prompt = ('Write one summary for each election below. Reply as JSON: {"summaries": [{"id": "...", "summary": "..."}]}, '
                  'using the ids exactly as given.\n\n' + '\n\n'.join(f'id: {i}\n{texts[i]}' for i in part))
        try:
            reply = ask(prompt, system=SYSTEM, temperature=0.2, max_tokens=8192, json_reply=True)
        except GeminiStopped as e:
            print('Stopped:', e)
            break
        except RuntimeError as e:   # e.g. 503 when Gemini is busy: no retries here, so stop and leave the rest for the next run
            print('Stopped:', e)
            break
        try:
            got = {x['id']: x['summary'].strip() for x in json.loads(reply)['summaries']}
        except (ValueError, KeyError, TypeError):
            print('Reply was not in the expected form; left for the next run:', ', '.join(part))
            continue
        for i in part:
            s = got.get(i)
            if not s:
                print(f'  {i}: no summary in the reply')
                continue
            bad = check(s, texts[i])
            if bad:
                print(f'  {i}: NOT saved, numbers not in its figures: {", ".join(bad)}')
                continue
            saved[i] = {'text': s, 'model': MODEL, 'date': date.today().isoformat(), 'facts': fingerprint(texts[i])}
            print(f'  {i}: saved ({len(s.split())} words)')
        OUT.write_text(json.dumps(dict(sorted(saved.items())), ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'{sum(1 for i in texts if i in saved and saved[i]["facts"] == fingerprint(texts[i]))} of {len(texts)} elections have an up-to-date summary')


if __name__ == '__main__':
    main()
