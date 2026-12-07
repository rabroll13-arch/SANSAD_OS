"""Reads the Part-B summary table of one affidavit (recognised words with positions) and confirms each amount
against the detailed Part A of the same document. Keeps only totals and contract/occupation answers of the candidate.
No PAN, address, or relatives' names are kept."""
import re

NIL = re.compile(r'\b(nil|n[i1l]l|not\s*appl|n\.?\s*/?\s*a\.?|none|zero|applicable)\b', re.I)


def mid(w):
    return w[1] + w[3] / 2, w[2] + w[4] / 2


def text(p):
    return ' '.join(w[0] for w in p)


VALID = re.compile(r'\d{1,2}(,\d{2})*,\d{3}(\.\d{1,2})?')
AMT = re.compile(r'\d{1,3}(?:[,\.]\d{2,3})+(?:[\.,\-]\d{2})?|\d{4,}(?:\.\d{1,2})?')


def digits(s):
    """amount written in one token -> int, or None"""
    s = re.sub(r'(?<=\d)[oO]|[oO](?=[\d,])', '0', s)
    s = re.sub(r'^\W*[a-dA-D]?\W*(?=(rs|inr|₹|\d))', '', s.strip(), flags=re.I)
    s = re.sub(r'(?i)^(rs|inr|₹)[\.:,]*', '', s).strip(' :;()[]|*=~')
    s = re.sub(r'/[-=_—–.]*$', '', s).rstrip('-_=—–')
    s = re.sub(r'^(\d{1,2}(?:,\d{2})*,\d{3})[1lI7]$', r'\1', s)        # "/-" read as "1-"
    s = re.sub(r'^(\d[\d,]*)-00$', r'\1', s)
    m = re.fullmatch(r'(\d{1,3}(?:[,\.]\d{2,3})+|\d+)(?:[\.,]\d{2})?[,\.]?', s)
    if not m:
        return None
    whole = m[1]
    if re.search(r'[\.,]\d{2}$', whole):
        whole = whole[:-3]
    v = int(re.sub(r'\D', '', whole) or 0)
    return v if v < 10 ** 12 else None


def split_cells(p):
    """a recognised box that spans two cells ("Rs.96,33,620/-Rs.18,10,000/-") becomes two boxes"""
    out = []
    for w in p:
        parts = re.split(r'(?<=\.\d\d)(?=\d)|(?<=\d)(?=(?:Appl|Not|NOT|APPL|Nil|NIL))|(?<=/-)\s*(?=\S)|(?<=\d)\s*(?=Rs)|(?<=[A-Za-z])\s+(?=Rs\.?\s*\d)|(?<=/-)(?=N)', w[0])
        parts = [x for x in parts if x.strip()]
        if len(parts) > 1 and len(w[0]):
            n = sum(len(x) for x in parts)
            x = w[1]
            for q in parts:
                wd = w[3] * len(q) / n
                out.append([q, int(x), w[2], int(wd), w[4]])
                x += wd
        else:
            out.append(w)
    return out


def raw(s):
    return re.sub(r'(?i)(rs|inr|₹)\.?', '', s).replace(' ', '')


def lines(ws):
    out = []
    for w in sorted(ws, key=lambda w: w[2] + w[4] / 2):
        y = w[2] + w[4] / 2
        if out and abs(y - out[-1][0]) < 10:
            out[-1][1].append(w)
        else:
            out.append([y, [w]])
    return [(y, sorted(r, key=lambda w: w[1])) for y, r in out]


def cell_amounts(ws):
    """amounts in one table cell, joining a number that wraps onto the next line"""
    parts = []
    for y, r in lines(ws):
        s = raw(''.join(w[0] for w in r))
        if re.search(r'\d', s):
            s = re.sub(r'^\W*[a-dA-D]\W+(?=\d)|^[a-dA-D]\)', '', s)
            parts.append(re.sub(r'[^0-9,\./\-=]', '', s))
    res, i = [], 0
    while i < len(parts):
        s = parts[i]
        i0 = i
        done = re.search(r'(/-|/=|\.\d\d|/)$', s)
        g = re.fullmatch(r'\d{1,2}(,\d{2})*(,\d{3})', re.sub(r'(/-|/=|/|\.\d\d)$', '', s))
        while not done and not g and i + 1 < len(parts) and re.match(r'^\d{0,3}[,\d]*', parts[i + 1]) and (',' in s or len(s) >= 4) and len(re.sub(r'\D', '', s)) < 12:
            i += 1
            s += parts[i]
            done = re.search(r'(/-|/=|\.\d\d|/)$', s)
            g = re.fullmatch(r'\d{1,2}(,\d{2})*(,\d{3})', re.sub(r'(/-|/=|/|\.\d\d)$', '', s))
        v = digits(s)
        if i > i0 and not VALID.fullmatch(re.sub(r'(/[-=]*|-)$', '', s)):
            v = -1          # joined pieces do not form a proper amount
        if v is not None:
            res.append(v)
        i += 1
    return res


def part_a_numbers(pages):
    from collections import Counter
    c = Counter()
    for p in pages:
        L = [w for w in p if re.search(r'\d', w[0])]
        seen = set()
        for w in L:
            for tok in AMT.findall(w[0]):
                v = digits(tok)
                if v and v >= 1000:
                    seen.add(v)
            v = digits(w[0])
            if v and v >= 1000:
                seen.add(v)
        # amounts split on one line ("1,25, 000") or wrapped to the next line in a narrow cell
        for a in L:
            ax, ay = mid(a)
            for b in L:
                if a is b:
                    continue
                bx, by = mid(b)
                same = abs(by - ay) < 10 and 0 < b[1] - (a[1] + a[3]) < 25
                below = 12 < by - ay < 60 and abs(b[1] - a[1]) < 70
                if same or below:
                    j = raw(a[0] + b[0])
                    v = digits(j) if VALID.fullmatch(re.sub(r'(/[-=]*|-)$', '', j)) else None
                    if v and v >= 1000:
                        seen.add(v)
        for v in seen:
            c[v] += 1
    return c


LAB = [('mov', r'^mov[ea]{0,2}[bv]le?'), ('imm', r'^im+ov[ea]*ble'), ('purchase', r'^purchase'), ('dev', r'^develop'), ('market', r'^(approx|current)'),
       ('selfacq', r'^self\W*acq'), ('inherit', r'^inherit'), ('dispute', r'^liabilit.*(under|disput)'), ('liab', r'^liabilit'), ('gov', r'^gov'), ('loan', r'^loans?')]


def extract(pages):
    out = dict(status='not readable')
    pages = [split_cells(p) for p in pages]
    T = [text(p) for p in pages]
    full = ' \n '.join(T)
    letters = len(re.findall(r'[A-Za-z]{4,}', full)) / max(1, sum(1 for p in pages if p))
    if letters < 45 or not re.search(r'mov[ea]{0,2}ble', full, re.I):
        out['status'] = 'not readable: handwritten, regional language or poor scan'
        return out
    out['status'] = 'summary table not found'
    bs = [i for i, t in enumerate(T) if re.search(r'abstract|gtract', t, re.I) and (re.search(r'part\W{0,4}b\b', t, re.I) or re.search(r'details\s+given', t, re.I))]
    if not bs:
        return out
    b = bs[-1]
    A = part_a_numbers(pages[:b])
    hdr = None
    for i in range(b, min(b + 4, len(pages))):
        for y, r in lines(pages[i]):
            s = [w for w in r if re.fullmatch(r'se[lI1]f\W?', w[0], re.I)]
            q = [w for w in r if re.match(r'spouse', w[0], re.I)]
            if s and q and q[0][1] > s[0][1]:
                nx = [w for w in r if w[1] > q[0][1] + 28 and re.match(r'(huf|h\.u|dep|hindu)', w[0], re.I)]
                hdr = (i, y, mid(s[0])[0], mid(q[0])[0], mid(nx[0])[0] if nx else None)
                break
        if hdr:
            break
    if not hdr:
        return out
    pi, hy, xs, xq, xn = hdr
    gap = xq - xs
    if gap < 40:
        return out
    left = xs - gap * 0.55
    self_hi = (xs + xq) / 2
    sp_hi = (xq + xn) / 2 if xn and xn > xq + 28 else xq + gap * 0.5
    rows = []   # (page, y, label)
    for i in range(pi, min(pi + 3, len(pages))):
        for y, r in lines([w for w in pages[i] if mid(w)[0] < left + 10]):
            if i == pi and y < hy:
                continue
            for w in r:
                k = next((n for n, p in LAB if re.match(p, re.sub(r'^\W*(?:[a-cA-C1-9]\W+)?', '', w[0]), re.I)), None)
                if k:
                    rows.append((i, y, k))
                    break
    if not rows:
        return out
    first = {}
    lb = next((r for r in rows if r[2] == 'liab'), None)
    for r in rows:
        if r[2] in ('gov', 'loan', 'dispute') and (lb is None or (r[0], r[1]) < (lb[0], lb[1])):
            continue
        first.setdefault(r[2], r)
    if 'mov' not in first:
        return out
    out['status'] = 'table found, figures not confirmed'

    def band(k, stops, hi_off=-12):
        """words of the self and spouse columns from row k up to the first of `stops`"""
        if k not in first:
            return None
        i, y, _ = first[k]
        ends = [r for r in rows if r[2] in stops and (r[0], r[1]) > (i, y + 5)]
        e = min(ends, default=(i + 1, 10 ** 6, ''))
        S, Q = [], []
        for pg in range(i, min(e[0] + 1, len(pages))):
            for w in pages[pg]:
                x, yy = mid(w)
                if pg == i and yy < y - 18:
                    continue
                if pg == e[0] and yy >= e[1] + hi_off:
                    continue
                if left <= x < self_hi:
                    S.append(w)
                elif self_hi <= x < sp_hi:
                    Q.append(w)
        def near(ws):
            # keep text that sits together; a stamp or footer further down is not part of the cell
            keep, last = [], None
            for w in sorted(ws, key=lambda w: (0 if w in pages[i] else 1, w[2])):
                pg = i if w in pages[i] else i + 1
                if last and pg == last[0] and w[2] - last[1] > 260:
                    break
                if last is None and pg == i and w[2] - y > 400:
                    break
                keep.append(w)
                last = (pg, w[2] + w[4])
            return keep
        return near(S), near(Q)

    def value(ws, total_of=1):
        """(kind, amount): confirmed / nil / unconfirmed"""
        am = cell_amounts(ws)
        if any(v == -1 for v in am):
            return ('unconfirmed', None)
        am = [v for v in am if v >= 500]
        if not am:
            return ('nil', 0) if NIL.search(text(ws)) else ('blank', None)
        tot = sum(am)
        hit = lambda v: A.get(v) or A.get(v - 1) or A.get(v + 1)
        if all(hit(v) for v in am):
            return ('ok', tot)
        if hit(tot):
            return ('ok', tot)
        return ('unconfirmed', tot)

    m = band('mov', {'imm', 'purchase'})
    mk = band('market', {'liab', 'gov', 'loan'})
    im = band('imm', {'purchase', 'dev', 'market'})
    pr = band('purchase', {'dev', 'market'})
    gv = band('gov', {'loan', 'dispute'})
    ln = band('loan', {'dispute', 'gov'})
    res = {}
    for who, idx in (('self', 0), ('spouse', 1)):
        mv = value(m[idx])
        mkv = value(mk[idx]) if mk else ('blank', None)
        imv = value(im[idx]) if im else ('blank', None)
        parts = cell_amounts(mk[idx]) if mk else []
        parts = [v for v in parts if v >= 500]
        both = len(parts) + len(re.findall(r'\b(?:nil|n\.?a\.?|not\s*appl\w*)', text(mk[idx]), re.I)) >= 2 if mk else False
        big = max(parts, default=0)
        nils = len(re.findall(r'\b(?:nil|n\.?a\.?|not\s*appl\w*)', text(mk[idx]), re.I)) if mk else 0
        if len(parts) >= 3 and big and sum(parts) == 2 * big:       # a total row followed by its parts
            mkv = ('ok' if A.get(big) else 'unconfirmed', big)
        elif len(parts) == 2 and parts[0] == parts[1] and nils:      # total on the heading row, repeated on line (a), (b) nil
            mkv = ('ok' if A.get(big) else 'unconfirmed', big)
        elif len(parts) == 2 and parts[0] == parts[1]:
            mkv = ('unconfirmed', big)       # could be a repeated total or two equal values: leave it out
        elif mkv[0] == 'ok' and not both and imv[1] != mkv[1]:
            mkv = ('unconfirmed', mkv[1])       # one of the two market-value lines was not read
        if imv[1] and mkv[1] and imv[1] == mkv[1]:
            mkv = ('ok', mkv[1])       # the immovable row repeats the market-value total
        imm = mkv if mkv[0] == 'ok' else imv if imv[0] == 'ok' else ('nil', 0) if mkv[0] == 'nil' and imv[0] in ('nil', 'blank') else mkv if mkv[0] != 'blank' else imv
        pu = value(pr[idx]) if pr else ('blank', None)
        if imm[0] == 'nil' and (pu[0] not in ('nil',) or imv[0] != 'nil' and mkv[0] != 'nil'):
            imm = ('blank', None)      # accept "no property" only if the purchase row says nil too
        if imm[0] == 'ok' and mkv[0] == 'ok' and imv[0] in ('ok', 'unconfirmed') and imv[1] and imv[1] > mkv[1]:
            imm = ('unconfirmed', mkv[1])   # part of the market-value cell may have been missed
        if imm[0] == 'ok' and mkv[0] == 'ok' and pu[0] == 'ok' and pu[1] > 3 * mkv[1]:
            imm = ('unconfirmed', mkv[1])
        g = value(gv[idx]) if gv else ('blank', None)
        l = value(ln[idx]) if ln else ('blank', None)
        res[who] = dict(mov=mv, imm=imm, gov=g, loan=l)
    out['detail'] = res
    out['cells'] = dict(market=text(mk[0]) if mk else None, imm=text(im[0]) if im else None)
    s = res['self']
    good = lambda t: t[0] in ('ok', 'nil')
    if s['mov'][0] == 'ok' and good(s['imm']):
        out.update(status='read', movable=s['mov'][1], immovable=s['imm'][1], assets=s['mov'][1] + s['imm'][1])
        lh = band('liab', {'gov', 'loan'})
        head = [v for v in cell_amounts(lh[0]) if v] if lh else []
        if good(s['loan']) and good(s['gov']) and (not head or sum(head) == s['loan'][1] + s['gov'][1]):
            out['liabilities'] = s['loan'][1] + s['gov'][1]
        q = res['spouse']
        if q['mov'][0] == 'ok' and good(q['imm']):
            out['spouse_assets'] = q['mov'][1] + q['imm'][1]
    t9 = re.search(r'contracts?\s+entered\s+(?:in\s*to\s+)?by\s+(?:the\s+)?candidate(.{0,220})', full, re.I | re.S)
    if t9:
        a = re.split(r'\(?\s*b\s*\)|details\s+of\s+contract', t9[1], maxsplit=1, flags=re.I)[0]
        a = re.sub(r'[\s\.\-–—_:;•„…]+', ' ', a).strip()
        if NIL.search(a) or re.fullmatch(r'(?i)(no|ni|nii|nl|nif|nit)?', a):
            out['contracts'] = 'None declared' if a else None
        elif len(re.findall(r'[A-Za-z]{3,}', a)) >= 3:
            out['contracts_raw'] = a[:200]
    return out


WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12,
         'thirteen': 13, 'fourteen': 14, 'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19, 'twenty': 20}


def count_after(pages, start, pat):
    """value printed to the right of a summary label, e.g. 'Total number of pending criminal cases | 2'"""
    for i in range(start, min(start + 3, len(pages))):
        L = lines(pages[i])
        for n, (y, r) in enumerate(L):
            s = ' '.join(w[0] for w in r)
            if not re.search(pat, s, re.I):
                continue
            lab = next((w for w in r if re.search(r'pending|convict|criminal', w[0], re.I)), r[-1])
            right = [w for w in r if w[1] > lab[1] + lab[3] - 5 and not re.search(pat, w[0], re.I)]
            if not right:     # value on the next line or two, to the right
                for y2, r2 in L[n + 1:n + 3]:
                    right = [w for w in r2 if w[1] > lab[1] + lab[3] * 0.6]
                    if right:
                        break
            v = ' '.join(w[0] for w in right)[:60].strip()
            v = re.split(r'\b[67]\s*[\.\)]|\bPAN\b|total\s+number', v, flags=re.I)[0].strip(' .:-')
            if re.fullmatch(r'(?i)(nil|nill|ni1|nll|mil|no|none|zero|0+|n\.?\s*/?\s*a\.?|not\s*applicable|-+)\.?', v):
                return 0, v
            m = re.match(r'^(\d{1,3})\b', v)
            if m:
                return int(m[1]), v
            m = re.match(r'(?i)^(' + '|'.join(WORDS) + r')\b', v)
            if m:
                return WORDS[m[1].lower()], v
            return None, v
    return None, None


def cases(pages):
    pages = [split_cells(p) for p in pages]
    T = [text(p) for p in pages]
    bs = [i for i, t in enumerate(T) if t and re.search(r'abstract|gtract', t, re.I)]
    if not bs:
        return {}
    b = bs[-1]
    p, pr = count_after(pages, b, r'pending\s+criminal')
    c, cr = count_after(pages, b, r'which\s+convicted|in\s+which\s+.{0,10}convict')
    return dict(cases_pending=p, cases_convicted=c, cases_raw=(pr, cr))
