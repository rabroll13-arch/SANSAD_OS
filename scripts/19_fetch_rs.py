"""Download the Rajya Sabha debate PDFs listed in parliament/debate_links.csv into D:\\Sansad\\RS.
cms.rajyasabha.nic.in serves these to scripts. Resumable: a file already saved (and starting with %PDF) is skipped.
Usage: python scripts/19_fetch_rs.py [max_files]"""
import sys, time, urllib.request, urllib.parse
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
R = Path(__file__).resolve().parent.parent
OUT = Path(r'D:\Sansad\RS')
OUT.mkdir(parents=True, exist_ok=True)
df = pd.read_csv(R / 'parliament' / 'debate_links.csv')
df = df[(df.house == 'RS') & df.url.notna()].sort_values('date', ascending=False)
limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
done = bad = got = 0
for _, r in df.iterrows():
    f = OUT / r.save_as
    if f.exists() and f.stat().st_size > 1000 and f.read_bytes()[:4] == b'%PDF':
        done += 1
        continue
    if limit is not None and got >= limit:
        break
    for n in range(4):
        try:
            q = urllib.request.Request(urllib.parse.quote(r.url, safe=':/?=&%'), headers={'User-Agent': 'Mozilla/5.0 (research data download)'})
            b = urllib.request.urlopen(q, timeout=180).read()
            break
        except Exception as e:
            b, err = None, e
            time.sleep(5 * (n + 1))
    if b and b[:4] == b'%PDF':
        tmp = f.with_suffix('.part')
        tmp.write_bytes(b)
        tmp.replace(f)
        got += 1
        print(r.date, f'{len(b) / 1e6:.1f} MB', flush=True)
    else:
        bad += 1
        print(r.date, 'FAILED', err if b is None else 'not a PDF', r.url, flush=True)
    time.sleep(1)
print(f'new {got}, already had {done}, failed {bad}, total listed {len(df)}')

