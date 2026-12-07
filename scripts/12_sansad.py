"""Official Lok Sabha member profiles (sansad.in): positions, profession, social activities. No contact, address or family fields are stored."""
import urllib.request, json, sys, time, re, html, difflib
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
R = Path(__file__).resolve().parent.parent
O = R / 'sansad'
O.mkdir(exist_ok=True)


def get(u):
    for n in range(4):
        try:
            r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (research data download)', 'Accept': 'application/json'})
            j = json.load(urllib.request.urlopen(r, timeout=60))
            time.sleep(0.4)
            return j
        except Exception as e:
            err = e
            time.sleep(3 * (n + 1))
    raise err


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip() or None


def key(s):
    return re.sub(r'[^a-z0-9]', '', re.sub(r'\(.*?\)', '', (s or '').lower()).replace('&', 'and'))


def toks(s):
    return set(t for t in re.sub(r'[^a-z ]', ' ', (s or '').lower()).split() if len(t) > 1 and t not in ('shri', 'smt', 'dr', 'adv', 'kumari'))


B = 'https://sansad.in/api_ls/member'
KEEP = ('mpsno', 'mpFirstLastName', 'partySname', 'stateName', 'constName', 'profession', 'profession2', 'qualification', 'noOfTerms', 'status')
L = get(B + '?loksabha=18&state=&party=&gender=&ageFrom=&ageTo=&noOfTerms=&page=1&size=600&searchText=&constituency=&sitting=&locale=en&memberStatus=')['membersDtoList']
L = [{k: x.get(k) for k in KEEP} for x in L]
json.dump(L, open(O / 'list.json', 'w', encoding='utf8'), ensure_ascii=False)
w = pd.read_csv(R / 'data/constituencies.csv')
w = w[w.election_id == 'LS2024']
f = O / 'profiles.json'
done = json.load(open(f, encoding='utf8')) if f.exists() else {}
miss = []
al = {'nctofdelhi': 'delhi'}
for r in w.itertuples():
    sid = f"LS2024-{r.state.replace(' ', '')}-{r.no}"
    if sid in done:
        continue
    sk = al.get(key(r.state), key(r.state))
    st = [x for x in L if difflib.SequenceMatcher(None, key(x['stateName']), sk).ratio() > 0.7 or sk in key(x['stateName']) or key(x['stateName']) in sk]
    best = None
    for x in st:
        c = difflib.SequenceMatcher(None, key(x['constName']), key(r.constituency)).ratio()
        a, b = toks(x['mpFirstLastName']), toks(r.winner)
        n = max(difflib.SequenceMatcher(None, ''.join(sorted(a)), ''.join(sorted(b))).ratio(), len(a & b) / max(1, min(len(a), len(b))))
        if c > 0.7 and (best is None or c + n > best[0]):
            best = (c + n, c, n, x)
    if not best or best[2] < 0.5:
        miss.append((sid, r.winner, best and best[3]['mpFirstLastName'], best and round(best[2], 2)))
        continue
    x = best[3]
    d = get(f"{B}/{x['mpsno']}?locale=en")
    d = d[0] if isinstance(d, list) else d
    try:
        pos = get(f"{B}/positionHeld?mpCode={x['mpsno']}&locale=en")
    except Exception:
        pos = []
    P = [(clean(p.get('period')), clean(p.get('positionHeld'))) for p in pos]
    P = [p for p in P if p[1] and not re.match(r'(re-?)?elected to|resigned', p[1], re.I)]
    done[sid] = dict(mpsno=x['mpsno'], name=x['mpFirstLastName'], match=round(best[2], 2), status=x['status'], terms=x['noOfTerms'],
                     profession=', '.join(q for q in (clean(d.get('mainProfessionName')), clean(d.get('otherProfessionName'))) if q),
                     positions=P, social=clean(d.get('social')), url=f"https://sansad.in/ls/members/biography/{x['mpsno']}")
    if len(done) % 50 == 0:
        print(len(done))
        json.dump(done, open(f, 'w', encoding='utf8'), ensure_ascii=False)
json.dump(done, open(f, 'w', encoding='utf8'), ensure_ascii=False)
print('profiles', len(done), 'missing', len(miss))
for m in miss:
    print('MISS', m)
