"""Read recorded divisions (named votes) from Lok Sabha debate PDFs saved by hand.
Input : any PDF under D:\\Sansad (except the RS folder). Its date comes from its sansad.in file id,
        looked up in parliament/debate_links.csv and parliament/ls_shortlist.csv.
        parliament/ls_members_all.csv  members of the 15th-18th Lok Sabha, with their party in that Lok Sabha
        parliament/bills.csv           bills, to name the bill and its type
Format: 'DIVISION No. 1  00:16 (03-04-2025)', then AYES / NOES (/ ABSTAIN) lists, one 'Surname, Title Given' per
        line, '*' = voted by slip; then 'Ayes: 226+ <slip voters> = 288' and 'Noes: ... = 232'.
Output: parliament/ls_divisions.csv and parliament/ls_votes.csv (same columns as the Rajya Sabha files).
A division is 'ok' when each list's name count equals its printed total and every name matched a member."""
import re, sys, subprocess, difflib
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
R = Path(__file__).resolve().parent.parent
P = R / 'parliament'
ROOT, TXT = Path(r'D:\Sansad'), Path(r'D:\Sansad\txt\LS')
TXT.mkdir(parents=True, exist_ok=True)
TERMS = [(15, '2009-06-01'), (16, '2014-06-01'), (17, '2019-06-01'), (18, '2024-06-06')]

# file id -> date
ids = {}
for f, col in [('debate_links.csv', 'date'), ('ls_shortlist.csv', 'date')]:
    t = pd.read_csv(P / f)
    t = t[t.url.notna() & t.url.str.contains('fetch/')]
    if 'house' in t:
        t = t[t.house == 'LS']
    ids.update(dict(zip(t.url.str.extract(r'fetch/([0-9a-f-]+)')[0], t[col])))

TITLES = r"(?:Shrimati|Shri|Smt\.?|Sushri|Kumari|Km\.?|Dr\.?|Prof\.?|Ms\.?|Adv\.?|Advocate|Sardar|Chh\.?|Kunwar|Rao|Raja|Rani|Thiru|Selvi|Capt\.?|Col\.?|Maj\.?|Gen\.?|Lt\.?|Mahant|Swami|Sadhvi|Pandit|Maulana|Mohd\.?|Haji|Begum|Mir|Er\.?|Smti\.?|Miss|Mr\.?|Mrs\.?|Choudhary|Chaudhary|Captain|Md\.?|Mohammed)"
ANCHOR = re.compile(r'(?:[,.]\s*' + TITLES + r'|(?<=[a-z])\s+(?:Shri|Shrimati|Smt\.|Sushri|Dr\.|Prof\.|Kumari)(?=\s+[A-Z]))(?=[\s.(]|$)')
DIVH = re.compile(r'^\s*Division\s+No\.?\s*(\d+)\b(.*)$', re.I)
HEAD = re.compile(r'\b(AYES|NOES|ABSTAIN|ABSTENTIONS?)\s*$')
RES = re.compile(r'^\s*(Ayes|Noes|Abstain|Abstentions?)\s*:\s*(\d+)', re.I)
JUNK = re.compile(r'^\s*\d{2}\.\d{2}\.\d{4}\s+\d+\s*$|Voted through slip|^\s*\d+\s*$|^\s*\(?\d+\)?\s*$')

M = pd.read_csv(P / 'ls_members_all.csv')
norm = lambda s: re.sub(r'[^a-z]', '', str(s).lower().replace('shrimati', 'smt'))
words = lambda s: re.findall(r'[a-z]+', str(s).lower().replace('shrimati', 'smt'))
drop_title = lambda s: re.sub(r'^\s*' + TITLES + r'\.?\s+', '', re.sub(r'[,.]\s*' + TITLES + r'\.?\s*', ' ', str(s), count=1))
M['key'] = M.name.map(lambda s: norm(drop_title(s)))
M['skey'] = M.name.map(lambda s: ''.join(sorted(words(drop_title(s)))))
M['sur'] = M.lastName.map(norm)
M['given1'] = M.firstName.map(lambda s: (words(s) or [''])[0])


def term_of(date):
    return [t for t, a in TERMS if date >= a][-1]


ALIAS = {'maharajswamisakshiji': 'Sakshi, Dr. Swami Sachidanand Hari'}   # printed as 'Maharaj, Dr. Swami Sakshiji' (Sakshi Maharaj, Unnao)


def match(name, term):
    p = M[M.term == term]
    keys, skeys = dict(zip(p.key, p.index)), dict(zip(p.skey, p.index))
    # 'Patel (Bakabhai), Shri Mitesh', 'Singh, Shri Rajiv Ranjan Singh alias Lalan': drop nicknames and a repeated surname
    name = re.sub(r'\s+alias\s+\S+.*$', '', re.sub(r'\s*\([^)]*\)', '', name)).strip()
    sur0 = name.split(',')[0].strip()
    if ',' in name and name.rstrip(' .').endswith(' ' + sur0) and len(name.split()) > 3:
        name = name.rstrip(' .')[:-len(sur0)].strip()
    if norm(drop_title(name)) in ALIAS:
        name = ALIAS[norm(drop_title(name))]
    for nm in (drop_title(name), re.sub(r',\s*' + TITLES + r'\.?\s*', ' ', name, count=1)):   # the second keeps a surname that is also a title ('Raja, Shri A.')
        k, sk = norm(nm), ''.join(sorted(words(nm)))
        if k in keys:
            return keys[k], 'exact'
        if sk in skeys:
            return skeys[sk], 'exact'
    k, sk = norm(drop_title(name)), ''.join(sorted(words(drop_title(name))))
    sur = norm(re.split(r'[,]', name)[0])
    g = words(drop_title(name))[len(words(re.split(r'[,]', name)[0])):]
    c = p[p.sur == sur]
    if g:
        c2 = c[c.given1.str[:3] == g[0][:3]]
        if len(c2) == 1:
            return c2.index[0], 'surname + first name'
    if g and len(g[0]) >= 4:                              # a short form of the first name: 'Mitesh' for 'Miteshbhai'
        c4 = c[c.given1.str.startswith(g[0])]
        if len(c4) == 1:
            return c4.index[0], 'surname + start of first name'
    if g and all(len(w) == 1 for w in g):                 # initials: 'Patil, Shri C. R.'
        c3 = c[c.firstName.map(lambda s: ''.join(w[0] for w in words(s))).str.startswith(''.join(g))]
        if len(c3) == 1:
            return c3.index[0], 'surname + initials'
    share = lambda r: not g or bool(set(g) & set(words(r.firstName))) or g[0][0] == (words(r.firstName) or ['?'])[0][0]
    if len(c) == 1 and share(c.iloc[0]):
        return c.index[0], 'surname only'
    pw = set(words(drop_title(name)))                    # every printed word is in one member's name: 'Pal, Shri Krishan'
    sub = p[p.name.map(lambda s: pw <= set(words(drop_title(s))))]
    if len(pw) >= 2 and len(sub) == 1:
        return sub.index[0], 'all words found'
    for cand, how in ((keys, k), (skeys, sk)):
        cm = difflib.get_close_matches(how, cand.keys(), n=2, cutoff=0.82)
        if len(cm) == 1 or (len(cm) == 2 and difflib.SequenceMatcher(None, how, cm[0]).ratio() - difflib.SequenceMatcher(None, how, cm[1]).ratio() > 0.05):
            return cand[cm[0]], 'close'
    return None, 'no match'


def ascii_share(s):
    s = s.strip()
    return sum(c.isascii() for c in s) / max(1, len(s))


def read_division(lines, i0, num):
    """From a 'Division No.' line: the name lists and the printed totals."""
    buckets, cur, totals, j = {'AYES': [], 'NOES': [], 'ABSTAIN': []}, None, {}, i0
    j = i0
    while j < min(i0 + 3000, len(lines)):
        ln = lines[j]
        d = DIVH.match(ln)
        if d and j > i0 and d.group(1) != num:
            break                                        # the next division
        h = HEAD.search(ln)
        if h and not ANCHOR.search(ln):
            k = h.group(1).upper()
            cur = 'ABSTAIN' if k.startswith('ABST') else k
            j += 1
            continue
        r = RES.match(ln)
        if r:
            k = r.group(1).upper()
            k = 'ABSTAIN' if k.startswith('ABST') else k
            blk = ln
            while not re.search(r'=\s*\d+', blk) and j + 1 < len(lines) and not RES.match(lines[j + 1]):
                j += 1
                blk += ' ' + lines[j]
            eq = re.search(r'=\s*(\d+)', blk)
            totals[k] = int(eq.group(1)) if eq else int(r.group(2))
            j += 1
            if k == 'NOES' and not re.match(r'^\s*Abst', lines[j] if j < len(lines) else '', re.I):
                break
            continue
        rev = re.match(r'^\s*\*?\s*(' + TITLES + r')\.?\s+([A-Z][^,]{2,40}),\s*$', ln)     # 'Shri Prasun Banerjee,'
        if cur and not totals and rev:
            parts = rev.group(2).split()
            buckets[cur].append(f"{parts[-1]}, {rev.group(1)} {' '.join(parts[:-1])}".strip())
        elif cur and not totals and ANCHOR.search(ln) and ascii_share(ln) > 0.7:
            buckets[cur].append(re.sub(r'[^ -~]', '', ln).strip().lstrip('*').strip())
        elif cur and not totals and buckets[cur] and ln.strip() and not JUNK.search(ln) and ascii_share(ln) > 0.95 \
                and re.match(r'^[A-Za-z.\' -]+$', ln.strip()) and len(ln.split()) <= 4 and not HEAD.search(ln):
            buckets[cur][-1] += ' ' + ln.strip()         # a wrapped given name
        j += 1
    return buckets, totals, j


B = pd.read_csv(P / 'bills.csv')
B['ls'] = pd.to_datetime(B.billPassedInLSDate, errors='coerce').dt.date.astype(str)
CAT = {'Constitutional Amendment Bill': 'constitution', 'Money Bill': 'money', 'Financial Bill': 'financial', 'Ordinary Bill': 'ordinary', 'Ordinance Replacing Bill': 'ordinary'}
STOPW = {'the', 'bill', 'amendment', 'and', 'of', 'for', 'second', 'third', 'no', 'a', 'an', 'to', 'in', 'on'}


def bill_on(date, lines, i):
    d = pd.Timestamp(date)
    c = B[B.ls.isin([str((d + pd.Timedelta(days=x)).date()) for x in (0, 1)])].drop_duplicates('billName')
    if c.empty:
        return None
    text = [l.lower() for l in lines[max(0, i - 4000):i]]
    best = None
    for _, r in c.iterrows():
        core = [w for w in re.findall(r'[a-z]+', r.billName.lower()) if w not in STOPW and len(w) > 2][:3]
        hit = max((j for j, l in enumerate(text) if core and all(w in l for w in core)), default=-1)
        if hit >= 0 and (best is None or hit > best[0]):
            best = (hit, r)
    return best[1] if best else (c.iloc[0] if len(c) == 1 else None)


def question(lines, i):
    near = ' '.join(l.strip() for l in lines[max(0, i - 80):i] if ascii_share(l) > 0.8)
    tail = near[-1500:]
    if re.search(r'Bill(?:,? as amended,?)? be passed', tail, re.I):
        return 'passing'
    if re.search(r'amendment|\(\d+\)\s*$|move:', tail, re.I):
        return 'amendment'
    if re.search(r'taken into consideration', tail, re.I):
        return 'consideration'
    return 'motion' if re.search(r'motion|resolution', tail, re.I) else 'other'


div, votes = [], []
for f in sorted(p for p in ROOT.rglob('*.pdf') if 'RS' not in p.parts and 'upload' not in p.parts):
    uid = f.stem
    date = ids.get(uid)
    t = TXT / (uid + '.txt')
    if not t.exists():
        subprocess.run(['pdftotext', '-layout', '-q', str(f), str(t)])
    lines = t.read_text(encoding='utf8', errors='replace').splitlines()
    if not date:
        m = re.search(r'(\d{2})\.(\d{2})\.(\d{4})', '\n'.join(lines[:400]))
        date = f'{m[3]}-{m[2]}-{m[1]}' if m else None
    if not date:
        print(f.name, 'date unknown, skipped')
        continue
    term, seen, n = term_of(date), set(), 0
    for i, ln in enumerate(lines):
        dh = DIVH.match(ln)
        if not dh or dh.group(1) in seen:
            continue
        L, totals, _ = read_division(lines, i, dh.group(1))
        if not any(L.values()):
            continue
        seen.add(dh.group(1))
        n += 1
        did = f'LS-{date}-{n}'
        r = bill_on(date, lines, i)
        q = question(lines, i)
        unmatched = 0
        for kind, names in L.items():
            for nm in names:
                mi, how = match(nm, term)
                unmatched += mi is None
                mm = M.loc[mi] if mi is not None else None
                votes.append(dict(division_id=did, vote={'AYES': 'aye', 'NOES': 'no'}.get(kind, 'abstain'), name_printed=nm,
                                  member_id=f'LS-{mm.mpsno}' if mm is not None else None, name=mm['name'] if mm is not None else None,
                                  party=mm.party if mm is not None else None, party_name=mm.party_name if mm is not None else None, match=how))
        cnt = {k: len(v) for k, v in L.items()}
        ok = all(cnt[k] == totals.get(k, 0) for k in cnt)
        div.append(dict(division_id=did, house='LS', date=date, term=term, bill=re.sub(r'\s+', ' ', r.billName.strip(' .')) if r is not None else None,
                        bill_type=CAT.get(str(r.billCategory).strip()) if r is not None else None, question=q, final='yes' if q == 'passing' else 'no',
                        ayes=totals.get('AYES'), noes=totals.get('NOES'), abstain=totals.get('ABSTAIN'), ayes_read=cnt['AYES'], noes_read=cnt['NOES'],
                        abstain_read=cnt['ABSTAIN'], unmatched=unmatched, check='ok' if ok and not unmatched else 'counts differ' if not ok else 'names unmatched',
                        source=uid, page_line=i + 1))
    print(date, uid[:8], n, 'divisions', flush=True)

D, V = pd.DataFrame(div), pd.DataFrame(votes)
D.to_csv(P / 'ls_divisions.csv', index=False)
V.to_csv(P / 'ls_votes.csv', index=False)
if len(D):
    print(D[['division_id', 'bill', 'question', 'ayes', 'ayes_read', 'noes', 'noes_read', 'abstain', 'abstain_read', 'unmatched', 'check']].to_string())
    print(V.match.value_counts().to_string())
