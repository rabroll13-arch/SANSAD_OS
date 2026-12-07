"""Shortlist of Lok Sabha days likely to have a recorded (named) vote, so fewer PDFs need saving by hand.
Source: the public sansad.in bills list (parliament/bills.csv, every bill with its 'passed in Lok Sabha' date).
  Tier 1  a Constitution Amendment Bill passed that day: a recorded vote is required (special majority).
  Tier 2  any other Government Bill passed that day: a recorded vote is possible.
The sansad.in calendar misses some sitting days, so each shortlisted day's PDF link is looked up directly.
Writes D:\\Sansad\\shortlist.html, D:\\Sansad\\shortlist_batches\\*.txt and parliament/ls_shortlist.csv."""
import urllib.request, json, sys, time, html, re, datetime as dt
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
R = Path(__file__).resolve().parent.parent
P = R / 'parliament'
OUT = Path(r'D:\Sansad')
CACHE = P / '.link_cache.json'
cache = json.loads(CACHE.read_text())
ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX']
TERMS = [(15, '2009-06-01'), (16, '2014-06-01'), (17, '2019-06-01'), (18, '2024-06-06')]


def get(u):
    if u in cache:
        return cache[u]
    for n in range(3):
        try:
            r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (research data download)', 'Accept': 'application/json'})
            j = json.load(urllib.request.urlopen(r, timeout=60))
            break
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                j = None
                break
            time.sleep(3)
        except Exception:
            time.sleep(3)
    else:
        return None
    time.sleep(0.3)
    cache[u] = j
    return j


b = pd.read_csv(P / 'bills.csv')
b['cat'] = b.billCategory.fillna('').str.strip()
b['date'] = pd.to_datetime(b.billPassedInLSDate).dt.date.astype(str)
b = b[(b.billType == 'Government') & (b.date >= '2009-06-01') & (b.date != 'NaT')]
b['name'] = b.billName.str.strip().str.rstrip('.').str.title().str.replace(r"\bOf\b|\bAnd\b|\bThe\b(?!^)", lambda m: m[0].lower(), regex=True)
b['name'] = b.name.str.replace(r'^the ', 'The ', regex=True)
days = b.groupby('date').agg(bills=('name', lambda s: sorted(set(s))), constitution=('cat', lambda s: (s == 'Constitutional Amendment Bill').any())).reset_index()
days['tier'] = days.constitution.map({True: 1, False: 2})

links = pd.read_csv(P / 'debate_links.csv')
known = dict(zip(links[(links.house == 'LS') & links.url.notna()].date, links[(links.house == 'LS') & links.url.notna()].url))
urls = []
for d in days.date:
    u = known.get(d)
    if not u:
        D = dt.date.fromisoformat(d)
        term = [t for t, a in TERMS if d >= a][-1]
        for s in ROMAN[:16]:
            j = get(f'https://sansad.in/api_ls/debate/text-of-debate?loksabha={term}&sessionNo={s}&debateDate={D.month}/{D.day}/{D.year}&locale=en')
            if j and j.get('pdfUrl'):
                u = j['pdfUrl']
                break
        print(d, 'found' if u else 'no PDF on sansad.in yet', flush=True)
    urls.append(u)
CACHE.write_text(json.dumps(cache))
days['url'] = urls
days = days.sort_values(['tier', 'date'], ascending=[True, False])
saved = {p.stem for p in OUT.rglob('*.pdf')}
uid = lambda u: re.search(r'fetch/([0-9a-f-]+)', u or '') and re.search(r'fetch/([0-9a-f-]+)', u).group(1)
days['saved'] = [uid(u) in saved if u else False for u in days.url]
days.assign(bills=days.bills.str.join(' | ')).to_csv(P / 'ls_shortlist.csv', index=False)

B = OUT / 'shortlist_batches'
B.mkdir(exist_ok=True)
for f in B.glob('*.txt'):
    f.unlink()
css = ('body{font:14px system-ui;max-width:1000px;margin:2em auto;padding:0 1em;background:#111;color:#ddd}a{color:#6cf}a:visited{color:#777;text-decoration:line-through}'
       'li{margin:.35em 0}small{color:#9aa}.ok{color:#3fae6a}.no{color:#e5484d}h3{margin-top:1.4em}')
o = [f'<!doctype html><meta charset=utf-8><title>Lok Sabha shortlist</title><style>{css}</style>',
     '<h1>Lok Sabha days likely to have a recorded vote</h1>',
     '<p>Click a date to download that day\'s debate. Save into <b>D:\\Sansad\\LS</b>; file names don\'t matter. Clicked links turn grey.</p>',
     '<p><small>A bill passed after midnight is printed in the previous day\'s debate. If a day here has no vote list, the day before it may (the Waqf Bill is listed on 3 Apr 2025, but its votes are in the 2 Apr 2025 PDF).</small></p>']
for t, title, note in [(1, 'Tier 1: Constitution Amendment Bill passed', 'A named vote is required for these.'),
                       (2, 'Tier 2: other Government Bills passed', 'A named vote is possible. Newest first, in batches of 20; skim the bill names and start with the ones you know were contested.')]:
    d = days[days.tier == t].reset_index(drop=True)
    o.append(f'<h2>{title}: {len(d)} days</h2><p><small>{note}</small></p>')
    for k in range(0, len(d), 20):
        c = d.iloc[k:k + 20]
        n = k // 20 + 1
        (B / f'tier{t}_{n:02d}.txt').write_text('\n'.join(c.url.dropna()) + '\n', encoding='utf8')
        o.append(f'<h3>Tier {t}, batch {n}</h3><ol>' if t == 2 else '<ol>')
        for _, r in c.iterrows():
            a = f'<a href="{html.escape(r.url)}" target=_blank>{r.date}</a>' if r.url else f'{r.date} <span class=no>no PDF on sansad.in yet</span>'
            s = ' <span class=ok>saved</span>' if r.saved else ''
            o.append(f'<li>{a}{s}<br><small>{html.escape("; ".join(r.bills))}</small></li>')
        o.append('</ol>')
(OUT / 'shortlist.html').write_text('\n'.join(o), encoding='utf8')
print(days.groupby('tier').agg(days=('date', 'size'), with_pdf=('url', 'count'), saved=('saved', 'sum')).to_string())
