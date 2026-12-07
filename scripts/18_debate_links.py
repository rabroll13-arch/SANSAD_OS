"""List every sitting day's debate PDF for both Houses, for the recorded-votes work.
Reads only the public sansad.in index (calendar and debate-link lookups); downloads no PDFs.
Writes parliament/debate_links.csv (one row per House per sitting day) plus plain URL lists for a
browser bulk-downloader: parliament/links_LS.txt and parliament/links_RS.txt.
Resumable: lookups are cached in parliament/.link_cache.json, so a rerun only asks for new days.

Coverage on sansad.in (checked Dec 2026):
  Lok Sabha   from the 15th Lok Sabha (June 2009). Earlier Lok Sabha debates are not on sansad.in;
              they are in the Lok Sabha Digital Library (eparlib.nic.in).
  Rajya Sabha from 2000 (session 189 onward), English/floor version, on cms.rajyasabha.nic.in."""
import urllib.request, json, sys, time, datetime as dt
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
R = Path(__file__).resolve().parent.parent
P = R / 'parliament'
P.mkdir(exist_ok=True)
CACHE = P / '.link_cache.json'
cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX']
# Lok Sabha terms covered by sansad.in: number, first and last sitting window
LS_TERMS = [(15, '2009-06-01', '2014-05-18'), (16, '2014-06-01', '2019-05-25'), (17, '2019-06-01', '2024-06-05'), (18, '2024-06-06', '2099-12-31')]
TODAY = dt.date.today()


def get(u):
    if u in cache:
        return cache[u]
    for n in range(4):
        try:
            r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (research data download)', 'Accept': 'application/json'})
            j = json.load(urllib.request.urlopen(r, timeout=60))
            break
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                j = None
                break
            time.sleep(3 * (n + 1))
        except Exception:
            time.sleep(3 * (n + 1))
    else:
        return None          # network trouble: not cached, so a rerun retries it
    time.sleep(0.3)
    cache[u] = j
    if len(cache) % 50 == 0:
        CACHE.write_text(json.dumps(cache))
    return j


def months(a, b):
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def sitting_days(api, a, b):
    out = []
    for y, m in months(a, b):
        j = get(f'https://sansad.in/{api}/ppHome/MonthlyCalendar?month={m}&year={y}') or {}
        for s in j.get('sessionDates', []):
            d = dt.datetime.strptime(s, '%d/%m/%Y').date()
            if a <= d <= b and d <= TODAY:
                out.append(d)
    return sorted(set(out))


rows = []
# ---- Lok Sabha: the session number is found by trying the current one, then the next few
for ls, a, b in LS_TERMS:
    a, b = dt.date.fromisoformat(a), min(dt.date.fromisoformat(b), TODAY)
    if a > TODAY:
        continue
    si = 0
    for d in sitting_days('api_ls', a, b):
        ds, url = f'{d.month}/{d.day}/{d.year}', None
        for k in range(si, min(si + 4, len(ROMAN))):
            j = get(f'https://sansad.in/api_ls/debate/text-of-debate?loksabha={ls}&sessionNo={ROMAN[k]}&debateDate={ds}&locale=en')
            if j and j.get('pdfUrl'):
                si, url = k, j['pdfUrl']
                break
        rows.append(dict(house='LS', date=d.isoformat(), term=ls, session=ROMAN[si] if url else None, version='Corrected', url=url, save_as=f'LS_{d.isoformat()}.pdf'))
    print('Lok Sabha', ls, sum(1 for r in rows if r['term'] == ls and r['house'] == 'LS'), 'days', flush=True)
    CACHE.write_text(json.dumps(cache))

# ---- Rajya Sabha from 2000: sessions are numbered across terms
sn = 188
for d in sitting_days('api_rs', dt.date(2000, 1, 1), TODAY):
    ds, hit = f'{d.day}/{d.month}/{d.year}', None
    for s in range(sn, sn + 4):
        j = get(f'https://sansad.in/api_rs/debate/date-wise-debate?sessionNo={s}&date={ds}&locale=en')
        if j:
            sn, hit = s, j[0]
            break
    files = {f['fileVersion']: f['fileUrl'] for f in (hit or {}).get('fileDetail', [])}
    rows.append(dict(house='RS', date=d.isoformat(), term=None, session=sn if hit else None, version='Floor' if 'Floor' in files else None, url=files.get('Floor'), save_as=f'RS_{d.isoformat()}.pdf'))
    if d.month == 12 and d.day >= 15:
        print('Rajya Sabha up to', d.year, flush=True)
CACHE.write_text(json.dumps(cache))

df = pd.DataFrame(rows)
# a file already in parliament/debates under its suggested name counts as saved
have = {p.name for p in (P / 'debates').glob('*.pdf')}
df['saved'] = df.save_as.isin(have).map({True: 'yes', False: ''})
df.to_csv(P / 'debate_links.csv', index=False)
for h in ['LS', 'RS']:
    (P / f'links_{h}.txt').write_text('\n'.join(df[(df.house == h) & df.url.notna()].url) + '\n', encoding='utf8')
print(df.groupby('house').agg(days=('date', 'size'), with_link=('url', 'count'), first=('date', 'min'), last=('date', 'max')).to_string())
