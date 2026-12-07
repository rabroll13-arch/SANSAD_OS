"""Index + download Lok Sabha 2024 affidavits (winner and runner-up of each seat) from affidavit.eci.gov.in. Resumable.
Home addresses and parent/spouse names shown on profile pages are not stored."""
import http.cookiejar, urllib.request, urllib.parse, re, html, json, sys, time, difflib
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
R = Path(__file__).resolve().parent.parent
A = R / 'affidavits'
PDF = A / 'pdf'
PDF.mkdir(parents=True, exist_ok=True)
B = 'https://affidavit.eci.gov.in'
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
op.addheaders = [('User-Agent', 'Mozilla/5.0 (research data download)')]
def get(u, data=None):
    err = None
    for n in range(4):
        try:
            with op.open(u, data=urllib.parse.urlencode(data).encode() if data else None, timeout=120) as r:
                b = r.read()
            time.sleep(0.7)
            return b
        except Exception as e:
            err = e
            time.sleep(4 * (n + 1))
    raise err
def txt(u, data=None):
    return get(u, data).decode('utf8', 'replace')
def strip(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
EL = '24-PC-GENERAL-1-46'
def index():
    f = A / 'index.json'
    idx = json.load(open(f, encoding='utf8')) if f.exists() else {}
    tok = lambda t: re.search(r'name="_token"[^>]*value="([^"]+)"|value="([^"]+)"[^>]*name="_token"', t)
    t = txt(B + '/')
    states = STATES
    for code, name in states.items():
        if code in idx:
            continue
        m = tok(t)
        tk = m[1] or m[2]
        t = txt(B + '/CandidateCustomFilter', {'_token': tk, 'electionType': EL, 'election': EL + ' ', 'states': code, 'phase': '', 'constId': '', 'submitName': '100', 'search': ''})
        if not idx and not (A / 'sample_list.html').exists():
            (A / 'sample_list.html').write_text(t, encoding='utf8')
        out, page, last = [], 1, None
        while True:
            blocks = re.split(r'(?=<h4)', t)
            got = []
            for b in blocks:
                u = re.search(r'href="([^"]*show-profile/[^"]+)"', b)
                if u:
                    s = strip(b)
                    g = re.match(r'(.+?)\s*Party\s*:\s*(.+?)\s*Status\s*:\s*(.+?)\s*State\s*:\s*(.+?)\s*Constituency\s*:\s*(.+?)\s*View more', s)
                    if g:
                        got.append(dict(name=g[1], party=g[2], status=g[3], state=g[4], pc=g[5], url=u[1]))
            out += got
            nx = re.search(r'<a[^>]+href="([^"]+page=\d+[^"]*)"[^>]*rel="next"', t)
            if not nx or not got or got == last:
                break
            last = got
            page += 1
            t = txt(html.unescape(nx[1]).replace('http://', 'https://'))
        idx[code] = out
        json.dump(idx, open(f, 'w', encoding='utf8'), ensure_ascii=False)
        print('index', name, len(out), 'pages', page)
    return idx
STATES = {'U01':'Andaman','S01':'Andhra Pradesh','S02':'Arunachal Pradesh','S03':'Assam','S04':'Bihar','U02':'Chandigarh','S26':'Chhattisgarh','U03':'DNHDD','S05':'Goa','S06':'Gujarat','S07':'Haryana','S08':'Himachal Pradesh','U08':'Jammu and Kashmir','S27':'Jharkhand','S10':'Karnataka','S11':'Kerala','U09':'Ladakh','U06':'Lakshadweep','S12':'Madhya Pradesh','S13':'Maharashtra','S14':'Manipur','S15':'Meghalaya','S16':'Mizoram','S17':'Nagaland','U05':'Delhi','S18':'Odisha','U07':'Puducherry','S19':'Punjab','S20':'Rajasthan','S21':'Sikkim','S22':'Tamil Nadu','S29':'Telangana','S23':'Tripura','S24':'Uttar Pradesh','S28':'Uttarakhand','S25':'West Bengal'}
def key(s):
    return re.sub(r'[^a-z0-9]', '', re.sub(r'\((sc|st)\)', '', (s or '').lower()))
def toks(s):
    s = re.sub(r'\b(dr|shri|smt|adv|advocate|prof|alias|alais|kumari|sri)\b', ' ', re.sub(r'[^a-z ]', ' ', (s or '').lower()))
    return sorted(t for t in s.split() if len(t) > 1)
def sim(a, b):
    A1, B1 = toks(a), toks(b)
    r = difflib.SequenceMatcher(None, ' '.join(A1), ' '.join(B1)).ratio()
    r2 = difflib.SequenceMatcher(None, ''.join(key(a)), ''.join(key(b))).ratio()
    sub = len(set(A1) & set(B1)) / max(1, min(len(A1), len(B1)))
    return max(r, r2, 0.95 * sub if min(len(A1), len(B1)) > 1 else 0)
def match(idx):
    ca = pd.read_csv(R / 'data/candidates.csv')
    pt = dict(pd.read_csv(R / 'data/party_summary.csv')[['party', 'party_name']].values)
    ca = ca[(ca.election_id == 'LS2024') & ca.position.isin([1, 2])]
    allc = [dict(x, code=c) for c, v in idx.items() for x in v]
    by = {}
    for x in allc:
        by.setdefault(x['code'], {}).setdefault(key(x['pc']), []).append(x)
    sname = {key(n): c for c, n in STATES.items()}
    sname.update({key(k): v for k, v in {'Andaman & Nicobar Islands':'U01', 'Dadra & Nagar Haveli and Daman & Diu':'U03', 'NCT OF Delhi':'U05'}.items()})
    out = []
    for r in ca.itertuples():
        pcs = by.get(sname.get(key(r.state)), {})
        k = key(r.constituency)
        if k not in pcs and pcs:
            b = difflib.get_close_matches(k, list(pcs), 1, 0.7)
            k = b[0] if b else k
        best = None
        for x in pcs.get(k, []):
            s = sim(r.candidate, x['name'])
            pk1, pk2 = key(pt.get(r.party, r.party)), key(x['party'])
            p = difflib.SequenceMatcher(None, pk1, pk2).ratio() > 0.85
            sc = s + (0.35 if p else 0)
            if best is None or sc > best[0]:
                best = (sc, s, p, x)
        out.append(dict(state=r.state, no=int(r.no), constituency=r.constituency, position=int(r.position), candidate=r.candidate, party=r.party,
                        aff_name=best[3]['name'] if best else None, name_score=round(best[1], 2) if best else None, party_match=bool(best[2]) if best else None,
                        url=best[3]['url'] if best else None, ok=bool(best and ((best[2] and best[1] >= 0.45) or best[1] >= 0.8))))
    return out
def download(ms):
    log = []
    for i, m in enumerate(ms):
        f = PDF / (re.sub(r'[^A-Za-z0-9]+', '', m['state']) + f"_{m['no']:02d}_{m['position']}.pdf")
        m['file'] = f.relative_to(R).as_posix()
        if not m['ok'] or f.exists():
            m['got'] = f.exists()
            continue
        try:
            t = txt(m['url'])
            u = re.findall(r'value="([^"]+)"\s+id="pdfUrl\d+"', t)
            if not u:
                m['got'], m['err'] = False, 'no affidavit on profile'
                continue
            b = get(B + '/affidavit-pdf-download/' + html.unescape(u[-1]))
            if b[:5] != b'%PDF-':
                m['got'], m['err'] = False, 'not pdf'
                continue
            f.write_bytes(b)
            m['got'], m['n_affidavits'] = True, len(u)
        except Exception as e:
            m['got'], m['err'] = False, repr(e)[:120]
        if i % 25 == 0:
            s = sum(p.stat().st_size for p in PDF.glob('*.pdf'))
            print('pdf', i, 'of', len(ms), 'files', len(list(PDF.glob('*.pdf'))), 'MB', round(s / 1e6), m.get('err', ''))
            json.dump(ms, open(A / 'matched.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    json.dump(ms, open(A / 'matched.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
if __name__ == '__main__':
    idx = index()
    ms = match(idx)
    print('targets', len(ms), 'matched', sum(m['ok'] for m in ms))
    for m in ms:
        if not m['ok']:
            print('UNMATCHED', m['state'], m['constituency'], m['position'], m['candidate'], m['party'], '->', m['aff_name'], m['name_score'], m['party_match'])
    download(ms)
    print('DONE', sum(1 for m in ms if m.get('got')))
    for m in ms:
        if m['ok'] and not m.get('got'):
            print('FAILED', m['state'], m['constituency'], m['position'], m.get('err'))
