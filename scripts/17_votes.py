"""Read recorded divisions (named votes) from the Rajya Sabha debate PDFs.
Input : D:\\Sansad\\RS\\RS_YYYY-MM-DD.pdf, converted to text in D:\\Sansad\\txt\\RS (pdftotext -layout; done here if missing)
        parliament/rs_members_all.csv  every current and former Rajya Sabha member (sansad.in directory; no contact fields)
        parliament/bills.csv           every bill with its category, to tag bill type
Output: parliament/rs_divisions.csv   one row per division: date, bill, question, printed and counted totals, check
        parliament/rs_votes.csv       one row per member per division: name as printed, matched member, party, vote
A division is 'ok' only when every list's name count equals the printed total and every name matched a member.
Party is the member's party in the sansad.in directory (their latest), not necessarily their party on the day."""
import re, sys, subprocess, difflib
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
R = Path(__file__).resolve().parent.parent
P = R / 'parliament'
SRC, TXT = Path(r'D:\Sansad\RS'), Path(r'D:\Sansad\txt\RS')
TXT.mkdir(parents=True, exist_ok=True)

TITLES = r"(?:Shrimati|Shri|Smt\.?|Dr\.?\s*\((?:Smt|Ms)\.?\)|Dr\.?|Prof\.?\s*\((?:Smt|Shrimati|Ms)\.?\)|Prof\.?|Ms\.?|Miss|Kumari|Km\.?|Sardar|Pandit|Maulana|Molana|Chaudhary|Chowdhary|Ch\.|Thakur|Begum|Mahant|Syed|Kazi|Rajkumari|Haji|Principal|Shaik|Mir|Khawa?ja|Raizada|Diwan|Hafiz|Kaka|Mohd\.?|Rao|Lt\.?\s*Col\.?|Lt\.?\s*Gen\.?|Col\.|Captain|Capt\.|Jathedar|Mirza|Babu|Kunwarani|Sadhvi|Swami|Sant|Mrs\.|Mr\.)"
STRONG = r"(?:Shrimati|Shri|Smt\.?|Dr\.?|Prof\.?|Ms\.?|Kumari|Sardar|Km\.?)"     # titles that are never part of a name
ANCHOR = re.compile(r'(?:,\s*' + TITLES + r'|\.\s*' + STRONG + r'|(?<![A-Z])\.\s*' + TITLES + r'|(?<=[a-z])\s+(?:Shri|Shrimati|Smt\.|Dr\.|Prof\.|Ms\.|Kumari|Sardar)(?=\s+[A-Z]))(?=[\s.(]|$)')
HEAD = re.compile(r'^\W*(AYES|NOES|ABSTENTIONS?|ABSTAIN(?:ED)?|NOTE(?=\s*[-–—]\s*\d))\b\s*[-–—:�]*\s*(\d+|NIL|None)?', re.I)
TOTAL = re.compile(r'\b(Ayes|Noes|Abstentions?|Abstain(?:ed)?)\s*[-–—:�]+\s*(\d+|NIL|None)', re.I)
TAILHEAD = re.compile(r'\s{3,}(AYES|NOES|ABSTENTIONS?|ABSTAIN(?:ED)?)\s*[-–—:�]+\s*(\d+|NIL|None)\s*$', re.I)
NAMELINE = re.compile(r'^\s*\*?\s*' + TITLES + r"\.?\s+[A-Z][A-Za-z.,' -]+$")     # 'Shri Arun Jaitley' (no comma)
MISPRINT = re.compile(r"^\s*\*?[A-Z][A-Za-z'-]+(?:\s[A-Z][A-Za-z'-]+)?,\s*(?:Shr\w|Sh\.|Smt\w*|Dr|Prof)\w*\.?\s+[A-Z][A-Za-z. ]*$")
isname = lambda ln: bool(ANCHOR.search(ln) or NAMELINE.match(ln.rstrip()) or MISPRINT.match(ln.rstrip()))
num = lambda x: int(x) if x[0].isdigit() else 0
STOP = re.compile(r"^\s*(MR\.|MADAM|THE (?:DEPUTY |VICE[- ])?CHAIR|THE MINISTER|SHRI [A-Z]|SHRIMATI [A-Z]|DR\. [A-Z]+|PROF\. [A-Z]+|The (?:motion|question|[Aa]mendment|Bill|House|Clause|result|Resolution|Schedule|Statutory)|Clauses?\b|Title|That |\(|\*|Subject|Corrections?|Enacting|Schedule)")
JUNK = re.compile(r'RAJYA SABHA|Contents? Page|^\s*\*\s*(?:Not recorded|Ex\w+ as ordered|Expunged)|\[\s*\d{1,2}\s+\w+,?\s+\d{4}\s*\]|^\W*\d+\W*$|Uncorrected|Not for publication|^\s*\d+\s*$|Bill,\s*\d{4}\s+\d+\s*$')
SPEAKER = re.compile(r"^\s*(?:[A-Z][A-Z.()' -]{3,}:|[A-Z]{3,}(?:\s+[A-Z]{2,}){2,}\s*$)")
VOTE = {'AYES': 'aye', 'NOES': 'no'}

M = pd.read_csv(P / 'rs_members_all.csv')
norm = lambda s: re.sub(r'[^a-z]', '', str(s).lower().replace('shrimati', 'smt'))
drop_title = lambda s: re.sub(r'^\s*' + TITLES + r'\.?\s+', '', re.sub(r'[,.]\s*' + TITLES + r'\.?\s*', ' ', str(s), count=1))
words = lambda s: re.findall(r'[a-z]+', str(s).lower().replace('shrimati', 'smt'))
M['key'] = M.name.map(lambda s: norm(drop_title(s)))
M['skey'] = M.name.map(lambda s: ''.join(sorted(words(drop_title(s)))))     # word order ignored
M['sur'] = M.lastName.map(norm)
M['given1'] = M.firstName.map(lambda s: (words(s) or [''])[0])
# rough membership window, only to narrow the candidates: latest term start minus earlier terms, to latest term end
nd = pd.to_datetime(M.notificationDate, format='%d/%m/%Y', errors='coerce')
ed = pd.to_datetime(M.expirationDate, format='%d/%m/%Y', errors='coerce')
M['from'] = (nd - pd.to_timedelta(365 * (6 * M.termCount.fillna(1) + 2), unit='D')).dt.date.astype(str)
M['to'] = (ed + pd.Timedelta(days=60)).dt.date.astype(str)
SURS = set(M.sur)
_pool = {}


def pool(date):
    if date not in _pool:
        p = M[((M['from'] <= date) | (M['from'] == 'NaT')) & ((M['to'] >= date) | (M['to'] == 'NaT'))]
        _pool[date] = (p, dict(zip(p.key, p.index)), dict(zip(p.skey, p.index)), set(p.sur))
    return _pool[date]


def split_names(text, date):
    """Split 'Surname, Title Given Surname, Title Given ...' into names. When names have run together, the
    member directory decides where a given name ends and the next surname starts; a line break breaks ties."""
    _, keys, skeys, surs = pool(date)
    L, carry = [], ''
    for l in text.split('\n'):
        l = re.sub(r'\bShru\b', 'Shri', re.sub(r'\|', '', re.sub(r'\s+\d{2,4}\s*$', '', l)))   # page numbers, stray bars, 'Shru'
        l, carry = carry + l, ''
        t = re.search(r'(?<=[a-z.])\s+((?:Shri|Shrimati|Smt\.|Dr\.|Prof\.|Sardar|Kumari)\.?)\s*$', l)
        if t and not re.search(r',\s*' + TITLES + r'\.?\s*$', l):
            l, carry = l[:t.start()], t.group(1) + ' '     # 'Shri Arun Shourie Shri' / 'Rajeev Shukla ...': a title printed at the end of the line above
        surfirst = re.match(r"\s*\*?\s*[A-Z][\w'()-]*(?:\s[A-Z][\w'()-]*)*[,.]\s*" + TITLES, l)
        if not surfirst:     # 'Shri Vedprakash P. Goyal Shri Hiphei': two title-first names on a line
            L += re.split(r"(?<=[a-z.\]])\s+(?=(?:Shri|Shrimati|Smt\.|Dr\.|Prof\.|Sardar|Kumari)\s+[A-Z(])", l)
        elif l.strip():
            L.append(l)
    if carry:
        L.append(carry)
    L = [l for l in L if l.strip()]
    known = lambda s: norm(drop_title(s)) in keys or ''.join(sorted(words(drop_title(s)))) in skeys
    n = [len(ANCHOR.findall(l)) or (1 if NAMELINE.match(l.rstrip()) or MISPRINT.match(l.rstrip()) else 0) for l in L]
    wrap = sum(bool(re.search(r"[A-Za-z]{2,},\s*$", a) and re.match(r'\s*' + TITLES + r'\.?\s', b)) for a, b in zip(L, L[1:]))   # 'Alphonse, Shri S. Peter Anand,' / 'Shri R. K.'
    if L and wrap < 2 and sum(x >= 2 for x in n) <= max(1, 0.05 * len(L)) and sum(x == 1 for x in n) >= 0.75 * len(L) and len(L) > 1:
        out = []                                       # one name per line; a line without a title continues the name above
        for l, x in zip(L, n):
            if x >= 2:
                out += split_names(l + '\n', date) if '\n' not in l else [l]
            elif x or not out:
                out.append(l)
            elif re.search(r'[,.]?\s*' + TITLES + r'\.?\s+\S', out[-1]) and re.match(r'\s*[A-Z][\w.\'-]+(\s+[A-Z][\w.\'-]*){0,4}\s*$', l) \
                    and not known(out[-1] + ' ' + l) and (known(l) or len(l.split()) > 1):
                out.append(l)                          # a whole name printed without its title (not the wrapped end of the name above)
            else:
                out[-1] += ' ' + l
        return [re.sub(r'\s+', ' ', x).strip(' ,.;') for x in out]
    a = list(ANCHOR.finditer(text))
    if not a:
        return [re.sub(r'\s+', ' ', l).strip(' ,.;') for l in L if NAMELINE.match(l.strip())]   # 'Shri Sharad Anantrao Joshi'
    out, start = [], 0
    for i, m in enumerate(a):
        sur = text[start:m.start()]
        if i + 1 == len(a):
            out.append(sur + m.group(0) + ' ' + text[m.end():])
            break
        seg = text[m.end():a[i + 1].start()]
        toks = [(t.start(), t.group()) for t in re.finditer(r'\S+', seg)]
        best = None
        for k in range(1, min(4, len(toks)) + 1):          # k = words that belong to the next surname
            g, nxt = toks[:len(toks) - k], toks[len(toks) - k:]
            prev = norm(sur + ' ' + ' '.join(w for _, w in g))
            s1 = prev in keys or ''.join(sorted(words(sur + ' ' + ' '.join(w for _, w in g)))) in skeys
            s2 = norm(' '.join(w for _, w in nxt)) in surs
            nl = '\n' in seg[(g[-1][0] + len(g[-1][1])) if g else 0:nxt[0][0]]
            score = (s1, s2, nl, -k)
            if best is None or score > best[0]:
                best = (score, nxt[0][0])
        cut = m.end() + best[1] if best else a[i + 1].start()
        out.append(sur + m.group(0) + ' ' + text[m.end():cut])
        start = cut
    return [re.sub(r'\s+', ' ', x).strip(' ,.;') for x in out]


soft = lambda s: words(re.sub(r'\b(?:Shrimati|Shri|Smt|Dr|Prof|Ms|Kumari|Km|Sardar|Chaudhary|Chowdhary|Maulana|Haji|Mahant|alias)\b\.?', ' ', str(s)))   # titles that are never a name


giv = lambda r: set(soft(r.firstName)) if isinstance(r.firstName, str) and r.firstName.strip() else set(soft(r.lastName)[:-1])   # 'Nirmala Sitharaman, Smt.' has no first name field


def fits(printed, member, given):
    """Do two spellings of a name pair up word for word, one word to one word? Allowed: an initial for a given name
    ('N' for 'Nirmala'; never for a surname word), two words run together ('Thaawar Chand' / 'Thaawarchand'), and
    extra words on one side only ('Abdul Wahab Peevee' / 'Abdul Wahab'). At least two words must pair, and every
    surname word must appear whole."""
    if len(printed) < 2 or len(member) < 2:
        return False
    sur = [w for w in member if w not in given]
    pw = list(printed) + [a + b for a, b in zip(printed, printed[1:])]
    pos = {i: {i} for i in range(len(printed))}
    pos.update({len(printed) + i: {i, i + 1} for i in range(len(printed) - 1)})
    used, pairs, loose = set(), 0, 0
    for w in sorted(member, key=lambda w: w not in sur):            # surname words first, whole words only
        x = next((i for i, v in enumerate(pw) if v == w and not pos[i] & used), None)
        if x is None and w in given:
            x = next((i for i, v in enumerate(pw) if len(v) == 1 and v == w[0] and not pos[i] & used), None)
        if x is None and w in given and len(w) == 1:                 # the directory has the initial, the debate the name
            x = next((i for i, v in enumerate(pw) if v[0] == w and len(v) > 1 and not pos[i] & used), None)
            loose += x is not None
        if x is None:
            if w in sur:
                return False
            continue
        used |= pos[x]; pairs += 1
    allm = pairs == len(member)
    allp = len(used) == len(printed)
    return pairs >= (3 if loose else 2) and (allm or allp)   # an initial in the directory standing for a printed name needs more support


def match(name, date):
    p, keys, skeys, _ = pool(date)
    k, sk = norm(drop_title(name)), ''.join(sorted(words(drop_title(name))))
    if k in keys:
        return keys[k], 'exact'
    if sk in skeys:
        return skeys[sk], 'exact'
    sur = norm(re.split(r'[,.]', name)[0])
    g = words(drop_title(name))[len(words(re.split(r'[,.]', name)[0])):]
    c = p[p.sur == sur]
    if g:
        c2 = c[c.given1.str[:3] == g[0][:3]]
        if len(c2) == 1:
            return c2.index[0], 'surname + first name'
    share = lambda r: not g or bool(set(g) & set(words(r.firstName))) or g[0][0] == (words(r.firstName) or ['?'])[0][0]
    if len(c) == 1 and share(c.iloc[0]):
        return c.index[0], 'surname only'
    pw = set(words(drop_title(name)))                    # every printed word is in one member's name
    sub = p[p.name.map(lambda s: pw <= set(words(drop_title(s))))]
    if len(pw) >= 2 and len(sub) == 1:
        return sub.index[0], 'all words found'
    hit = [x for x in p.index if fits(soft(name), soft(p.name[x]), giv(p.loc[x]))]
    if len(hit) == 1:
        return hit[0], 'words and initials'
    for cand, how in ((keys, k), (skeys, sk)):
        cm = difflib.get_close_matches(how, cand.keys(), n=2, cutoff=0.82)
        if len(cm) == 1 or (len(cm) == 2 and difflib.SequenceMatcher(None, how, cm[0]).ratio() - difflib.SequenceMatcher(None, how, cm[1]).ratio() > 0.05):
            return cand[cm[0]], 'close'
    gk, gs = dict(zip(M.key, M.index)), dict(zip(M.skey, M.index))     # outside the rough window: exact only
    if k in gk or sk in gs:
        return gk.get(k, gs.get(sk)), 'exact, outside term window'
    return None, 'no match'


def lists_after(lines, i0, date):
    """From the line after 'House divided': printed totals and the name lists."""
    lines, idx = columns(lines, i0)
    totals, buckets, cur, started, j, last = {}, {'AYES': [], 'NOES': [], 'ABSTAIN': []}, None, False, i0, 'A'
    skip, pend, listhead = 0, None, False
    heads = lists_after.heads = {}                  # the count printed at the top of each list, which can differ from the Chair's total
    for j in range(i0, min(i0 + 900, len(lines))):
        ln = re.sub(r'\((?:[A-Z][a-z]+\s?){1,3}\)', ' ', lines[j])   # state names in brackets, in some years' lists
        # scan misreadings of the titles: 'Shn', 'Shnmati', 'Shrr', 'ShriVijay'
        ln = re.sub(r'\bShn(?=\s|$)|\b(?:Shrr|Snri|Sriri|Shrl|Shii|Shir|Shti)\b', 'Shri', re.sub(r'\^', ', ', ln))
        ln = re.sub(r'\bShn[mn]ati\b|\bShrimali\b', 'Shrimati', ln)
        ln = re.sub(r'\b(Shrimati|Shri)(?=[A-Z][a-z])', r'\1 ', ln)
        parts = re.split(r'\s{3,}', ln.strip())
        if len(parts) > 1 and isname(parts[0]) and not any(isname(x) or HEAD.match(x) or TAILHEAD.search('   ' + x) for x in parts[1:]):
            ln = parts[0]                                # text the layout glued after a name
        ln = re.sub(r"(?i)(,\s*\S.*?)\s+(?:The (?:Amendment|motion|question|Bill|House|Clause)|Clause|\.\.\.\(Interruptions\)).*$", r'\1', ln)
        if not started and len(parts) == 2 and HEAD.match(parts[0]) and HEAD.match(parts[1]) and ':' in parts[0] and ':' not in parts[1]:
            for t in TOTAL.finditer(parts[0]):
                kind = t.group(1).upper()
                totals.setdefault('ABSTAIN' if kind.startswith('ABST') else kind, num(t.group(2)))
            ln = parts[1]
        h = HEAD.match(ln)
        if h and h.group(1).upper() == 'NOTE':
            ln = 'NOES' + ln[h.end(1):]
            h = HEAD.match(ln)
        if started and not h and SPEAKER.match(ln) and j >= skip:
            ln = 'MR. ' + ln                             # treated as the STOP line below
        elif not h and JUNK.search(ln) and not isname(ln):
            continue
        if h and isname(ln) and (started or cur) and h.group(1).upper()[:4] != (cur or '')[:4]:
            kind = h.group(1).upper()
            cur = 'ABSTAIN' if kind.startswith('ABST') else kind       # header and first name on one line
            ln = ln[h.end():]
        elif h and not isname(ln):
            kind = h.group(1).upper()
            kind = 'ABSTAIN' if kind.startswith('ABST') else kind
            if not started or kind != cur:
                pend = None
                if h.group(2) and (j - i0 < 60 or started):
                    totals.setdefault(kind, num(h.group(2)))
                if h.group(2):
                    heads[kind] = num(h.group(2))
                cur, listhead = kind, ':' not in ln[:h.end()] and bool(h.group(2)) and num(h.group(2)) > 0
                continue
        if not started and j - i0 < 25:
            for t in TOTAL.finditer(ln):
                kind = t.group(1).upper()
                totals.setdefault('ABSTAIN' if kind.startswith('ABST') else kind, num(t.group(2)))
            if re.search(r'House (?:then )?divided', ln, re.I) and j > i0 + 2:
                break
        if isname(ln) and not cur and not started and totals.get('AYES') and j - i0 < 30 and not ln.startswith('MR. '):
            cur = 'AYES'                                 # names straight after the Chair's totals, with no heading
        if isname(ln) and cur and not ln.startswith('MR. '):
            if not started and cur != 'AYES' and totals.get('AYES', 0) > 0 and not buckets['AYES'] and not listhead:
                cur = 'AYES'                             # the Ayes list always comes first, even without its own heading
            started = True
            first = re.sub(r'[^A-Za-z]', '', ln)[:1].upper()
            if pend and first and first < last:        # the list under a header printed at a line's end starts where the alphabet restarts
                cur, pend = pend, None
            tail = TAILHEAD.search(ln)                   # 'Thakur, Dr. C.P.        Noes-119'
            if tail:
                buckets[cur].append(ln[:tail.start()].strip())
                kind = tail.group(1).upper()
                pend = 'ABSTAIN' if kind.startswith('ABST') else kind
                heads[pend] = num(tail.group(2))
                last = first or last
                continue
            buckets[cur].append(ln.strip())
            last = first or last
            continue
        if j < skip:
            continue
        if started and STOP.match(ln):
            # a list announced but not yet read (often the abstentions) can come after a line of procedure
            miss = [k for k in ('NOES', 'ABSTAIN') if totals.get(k) and not buckets[k]]
            ahead = next((x for x in range(j + 1, min(j + 60, len(lines))) for k in miss if HEAD.match(lines[x]) and HEAD.match(lines[x]).group(1).upper()[:4] == k[:4]), None) if miss else None
            if ahead is None:
                break
            skip = ahead
            continue
        if started and len(ln.split()) > 12:
            break                                  # prose, not a list
        if started and ln.strip() and cur:
            buckets[cur].append(ln.strip())       # continuation of a wrapped name
    if not buckets['NOES'] and totals.get('NOES') and buckets['AYES']:
        # no Noes header found: the Noes list starts where the alphabet restarts (…Yadav, then Agrawal…)
        # the layout can break the order, so prefer the restart that leaves exactly the announced number of Ayes
        A, high, cand = buckets['AYES'], False, []
        for x, l in enumerate(A):
            c = re.sub(r'[^A-Za-z*]', '', l).lstrip('*')[:1].upper()
            if high and c in 'AB' and isname(l):
                cand.append(x)
            high = high or c >= 'S'
        want = {totals.get('AYES'), heads.get('AYES')}
        exact = [x for x in cand if sum(isname(l) for l in A[:x]) in want]
        if exact or cand:
            x = (exact or cand)[0]
            buckets['AYES'], buckets['NOES'] = A[:x], A[x:]
    return totals, {k: split_names('\n'.join(v), date) for k, v in buckets.items()}, idx[j]


def columns(lines, i0, n=900):
    """Pages printed in two columns come out of pdftotext with a name from each column on one line
    ('Azmi, Shri Abu Asim          Faguni Ram, Dr.'). Read the left column down the page, then the right one.
    Returns the lines from i0 on rearranged that way, and each new line's original line number."""
    out, idx, side = list(lines[:i0]), list(range(i0)), []
    short = lambda s: bool(re.fullmatch(r"[A-Z][A-Za-z.' ]{0,30}", s)) and len(s.split()) <= 3   # the wrapped end of a name

    def flush():
        for k, s in side:
            out.append(s); idx.append(k)
        side.clear()
    for k in range(i0, min(i0 + n, len(lines))):
        raw = lines[k]
        m = re.match(r'^(\s*)(\S.*?)\s{3,}(\S.*)$', raw.rstrip())
        if m and len(m.group(1)) + len(m.group(2)) < len(raw) and raw.find(m.group(3)) >= 28:
            a, b = m.group(2).strip(), m.group(3).strip()
            plain = lambda s: not (HEAD.match(s) or TOTAL.search(s) or JUNK.search(s) or SPEAKER.match(s))
            if plain(a) and plain(b) and (isname(a) or short(a)) and (isname(b) or short(b)) and (isname(a) or isname(b)):
                out.append(a); idx.append(k)
                side.append((k, b))
                continue
        s = raw.strip()
        if side and s and len(raw) - len(raw.lstrip()) >= 28 and (isname(s) or short(s)) and not HEAD.match(s):
            side.append((k, s))                    # the right column alone on a line
            continue
        if side and s and (JUNK.search(s) or HEAD.match(s) or STOP.match(s) or SPEAKER.match(s)) and not isname(s):
            flush()                                # end of the page or of the list
        out.append(raw); idx.append(k)
    flush()
    return out + list(lines[min(i0 + n, len(lines)):]), idx + list(range(min(i0 + n, len(lines)), len(lines)))


def context(lines, i):
    back = lines[max(0, i - 600):i]
    bill = None
    for ln in reversed(back):
        s = ln.strip()
        if re.search(r'\bBILL,?\s*\d{4}\b', s) and sum(c.isupper() for c in s) > 0.6 * sum(c.isalpha() for c in s):
            bill = re.sub(r'\s+', ' ', s).strip(' .-'); break
        if re.search(r'(STATUTORY )?RESOLUTION|MOTION FOR|MOTION OF THANKS', s) and s.isupper():
            bill = re.sub(r'\s+', ' ', s).strip(' .-'); break
    near = ' '.join(l.strip() for l in lines[max(0, i - 45):i])
    q = ('passing' if re.search(r'Bill(?:,? as amended,?)? be (?:passed|returned)', near, re.I) and not re.search(r'amendment\s*\(?No', near[-700:], re.I)
         else 'amendment' if re.search(r'amendment', near[-900:], re.I)
         else 'consideration' if re.search(r'taken into consideration', near, re.I)
         else 'resolution' if re.search(r'resolution|disapprov', near, re.I)
         else 'motion' if re.search(r'motion', near, re.I) else 'other')
    return bill, q, near[-500:]


B = pd.read_csv(P / 'bills.csv')
B['k'] = B.billName.fillna('').map(lambda s: norm(re.sub(r',?\s*\d{4}\s*$', '', s.strip(' .'))))
B['yr'] = B.billName.str.extract(r'(\d{4})\s*\.?\s*$', expand=False)
CAT = {'Constitutional Amendment Bill': 'constitution', 'Money Bill': 'money', 'Financial Bill': 'financial', 'Ordinary Bill': 'ordinary', 'Ordinance Replacing Bill': 'ordinary'}


def bill_type(bill):
    if not bill or 'BILL' not in bill.upper():
        return None, None
    k = norm(re.sub(r',?\s*\d{4}.*$', '', bill))
    yr = (re.search(r'(\d{4})', bill) or [None, None])[1]
    c = B[B.k == k]
    if c.empty:
        near = difflib.get_close_matches(k, B.k.unique(), n=1, cutoff=0.9)
        c = B[B.k == near[0]] if near else c
    if c.empty:
        return None, None
    c = c[c.yr == yr] if (c.yr == yr).any() else c
    r = c.iloc[0]
    return CAT.get(str(r.billCategory).strip()), f"{r.billName.strip()} (no. {r.billNumber}, {r.billYear})"


B['rs'] = pd.to_datetime(B.billPassedInRSDate, errors='coerce').dt.date.astype(str)
STOPW = {'the', 'bill', 'amendment', 'amendments', 'and', 'of', 'for', 'second', 'third', 'no', 'a', 'an', 'to', 'in', 'on', 'one', 'hundred', 'constitution'}


def bill_on(date, lines, i):
    """The bill being voted on: a bill the sansad.in list shows as passed by the Rajya Sabha that day (or the next,
    for votes after midnight), named in the debate shortly before the vote. Constitution bills keep their number words."""
    d = pd.Timestamp(date)
    c = B[B.rs.isin([str((d + pd.Timedelta(days=x)).date()) for x in (0, 1)])].drop_duplicates('billName')
    if c.empty:
        return None
    text = [l.lower() for l in lines[max(0, i - 2500):i]]
    best = None
    for _, r in c.iterrows():
        nm = r.billName.lower()
        core = [w for w in re.findall(r'[a-z]+', nm) if w not in STOPW or 'constitution' in nm and w in ('hundred', 'one')]
        core = [w for w in core if len(w) > 2][:3] or re.findall(r'[a-z]{4,}', nm)[:2]
        hit = max((j for j, l in enumerate(text) if all(w in (l + ' ' + (text[j + 1] if j + 1 < len(text) else '')) for w in core)), default=-1)
        if hit >= 0 and (best is None or hit > best[0]):
            best = (hit, r)
    if best is None:
        return c.iloc[0] if len(c) == 1 else None
    return best[1]


# ---- the bill a division is on, from the question put to the House
CABRX = re.compile(r'Con\w{4,9}\s*\(\s*[A-Za-z0-9,\- ]+?Amendment\s*\)\s*Bill,?\s*\d{4}', re.I)
NOT_BILL = re.compile(r'at the end of the Motion|chosen as the Deputy Chairman|disapproves the decision|Motion and the Address|Address be presented', re.I)


def last_question(near):
    """The question last put: the text after the last 'The question is'."""
    near = re.sub(r'\s+', ' ', near)
    return re.split(r'question is\s*[:\-]*', near, flags=re.I)[-1] if re.search(r'question is', near, re.I) else ''


def cab_named(lines, i, upto=20000):
    """The nearest 'Constitution (... Amendment) Bill, 2010' named above line i."""
    for j in range(i - 1, max(0, i - upto), -1):
        m = CABRX.search(re.sub(r'\s+', ' ', lines[j - 1].strip() + ' ' + lines[j].strip()))
        if m:
            return re.sub(r'\s+', ' ', m[0])
    return None


def cabs_on(date):
    d = pd.Timestamp(date)
    c = B[B.rs.isin([str((d + pd.Timedelta(days=x)).date()) for x in (0, 1)])].drop_duplicates('billName')
    return c[c.billCategory.astype(str).str.strip() == 'Constitutional Amendment Bill']


div, votes = [], []
files = sorted(SRC.glob('RS_*.pdf'))
for f in files:
    t = TXT / (f.stem + '.txt')
    if not t.exists():
        subprocess.run(['pdftotext', '-layout', '-q', str(f), str(t)])
    lines = t.read_text(encoding='utf8', errors='replace').splitlines()
    date = f.stem[3:]
    n, last_cab, last_i = 0, None, 0
    for i, ln in enumerate(lines):
        if not re.search(r'House (?:then )?divided', ln, re.I):
            continue
        totals, L, _ = lists_after(lines, i + 1, date)
        heads = dict(lists_after.heads)
        if not any(L.values()):
            continue
        n += 1
        did = f'RS-{date}-{n}'
        bill, q, near = context(lines, i)
        wide = ' '.join(l.strip() for l in lines[max(0, i - 45):i])
        qt = last_question(wide)
        r = bill_on(date, lines, i)
        bmatch = None
        pm = re.search(r"Bill further to amend the (.+?),?\s+(?:as passed|be taken)", qt)
        if pm and re.search(r"Private\s*\[?[A-Z ]*\]?\s*Members'?\s*Bills", wide):   # a Private Member's Bill: not in the Government's bill list
            r, bill, btype, bmatch = None, f"Private Member's Bill to amend the {pm[1].strip(' ,')}", 'ordinary', 'private member'
        if r is not None and not (pm and bmatch == 'private member'):
            bill, btype, bmatch = re.sub(r'\s+', ' ', r.billName.strip(' .')), CAT.get(str(r.billCategory).strip()), f"no. {r.billNumber} of {r.billYear}, {str(r.billCategory).strip()}"
        elif bmatch != 'private member':
            btype, bmatch = bill_type(bill)
        # a Constitution (Amendment) Bill: the question says so, or the run of votes on one goes on (clauses, title, passing)
        same_run = last_cab is not None and not re.search(r'taken into consideration|leave be granted', ' '.join(lines[last_i:max(last_i, i - 45)]), re.I)
        cab_q = re.search(r'amend the Con\w{4,9} of India', qt, re.I) or (re.search(r'Constitution \(Amendment\) Bill|majority of the total membership', wide, re.I)) or re.search(r'Divis\w* is mandatory|made by Lok\s+Sabha in the Con\w{4,9}\s*\(', ' '.join(lines[max(0, i - 150):i]), re.I)
        if re.search(r'leave be granted to introduce', qt, re.I):
            bill, btype, bmatch, q = None, None, None, 'introduction'
        elif NOT_BILL.search(qt) or NOT_BILL.search(wide[-1500:]) and not re.search(r'stands? part of the Bill|be passed', qt, re.I):
            bill, btype, bmatch, q = None, None, None, 'motion'
        elif cab_q or (same_run and btype != 'constitution' and not re.search(r'Bill (?:further )?to (?!amend the Constitution of India)', qt)):
            c = cabs_on(date)
            if btype == 'constitution':
                pass
            elif cab_q and len(c) == 1:
                rr = c.iloc[0]
                bill, btype, bmatch = re.sub(r'\s+', ' ', rr.billName.strip(' .')), 'constitution', f"no. {rr.billNumber} of {rr.billYear}, Constitutional Amendment Bill"
            elif same_run and not re.search(r'amend the Con\w{4,9} of India', qt, re.I):
                bill, btype, bmatch = last_cab
            else:
                bill, btype, bmatch = cab_named(lines, i), 'constitution', 'named in the debate'
        if bill:
            bill = re.sub(r'^(?:The\s+)?Con\w{4,9}\s*\(\s*', 'The Constitution (', bill) if CABRX.match(re.sub(r'^The\s+', '', bill)) else bill
            bill = {'The Constitution (95,h Amendment) Bill, 2003': 'The Constitution (Ninety-fifth Amendment) Bill, 2003',
                    'The Constitution (96th Amendment) Bill, 2003': 'The Constitution (Ninety-sixth Amendment) Bill, 2003'}.get(bill, bill)
        if bill and CABRX.search(bill):
            btype = 'constitution'                            # bills.csv lists 'The Constitution (Ninety-third Amendment) Bill, 2001' as ordinary
        if btype == 'constitution':
            last_cab, last_i = (bill, btype, bmatch), i
        elif bill is not None or q == 'introduction':
            last_cab = None
        unmatched = 0
        for kind, names in L.items():
            for nm in names:
                mi, how = match(nm, date)
                unmatched += mi is None
                mm = M.loc[mi] if mi is not None else None
                votes.append(dict(division_id=did, vote=VOTE.get(kind, 'abstain'), name_printed=nm, member_id=f"RS-{mm.mpsno}" if mm is not None else None,
                                  name=mm['name'] if mm is not None else None, party=mm.partyCode if mm is not None else None, match=how))
        cnt = {k: len(v) for k, v in L.items()}
        # a list is right if it has as many names as the Chair announced, or as its own printed heading says
        ok_counts = all(cnt[k] in (totals.get(k, 0 if k != 'ABSTAIN' or not cnt[k] else cnt[k]), heads.get(k, -1)) for k in cnt) and ('AYES' in totals or {'AYES', 'NOES'} <= set(heads))   # Chair's totals read out in Hindi: the printed headings stand in
        div.append(dict(division_id=did, house='RS', date=date, bill=bill, bill_type=btype, bill_match=bmatch, question=q,
                        final='yes' if q == 'passing' else 'no', ayes=totals.get('AYES', heads.get('AYES')), noes=totals.get('NOES', heads.get('NOES')), abstain=totals.get('ABSTAIN', heads.get('ABSTAIN')), list_ayes=heads.get('AYES'), list_noes=heads.get('NOES'), list_abstain=heads.get('ABSTAIN'),
                        ayes_read=cnt['AYES'], noes_read=cnt['NOES'], abstain_read=cnt['ABSTAIN'], unmatched=unmatched,
                        check='ok' if ok_counts and unmatched == 0 else 'counts differ' if not ok_counts else 'names unmatched',
                        source=f.name, page_line=i + 1, context=near))
    if n:
        print(date, n, 'divisions', flush=True)

D, V = pd.DataFrame(div), pd.DataFrame(votes)
D.to_csv(P / 'rs_divisions.csv', index=False)
V.to_csv(P / 'rs_votes.csv', index=False)
print('\ndivisions', len(D), 'on', D.date.nunique(), 'days')
print(D.check.value_counts().to_string())
print(V.match.value_counts().to_string())
