"""Delhi Assembly 2025 Form 20 (polling-station results), official CEO Delhi site. Resumable."""
import urllib.request, time
from pathlib import Path
O = Path(__file__).resolve().parent.parent / 'form20' / 'delhi2025'
O.mkdir(parents=True, exist_ok=True)
for n in range(1, 71):
    f = O / f'AC{n:02d}.pdf'
    if f.exists():
        continue
    for a in range(4):
        try:
            b = b''
            r = urllib.request.urlopen(urllib.request.Request(f'https://www.ceodelhi.gov.in/Form20DetailsAss-2025.aspx?ac_no={n}', headers={'User-Agent': 'Mozilla/5.0 (research data download)'}), timeout=180)
            try:
                b = r.read()
            except Exception as e:
                b = getattr(e, 'partial', b'')
            if b[:5] == b'%PDF-' and b'%%EOF' in b[-2048:]:
                f.write_bytes(b)
                break
            print(n, 'bad', len(b), b[:20], flush=True)
        except Exception as e:
            print(n, repr(e)[:100], flush=True)
        time.sleep(4)
    time.sleep(1.5)
print('have', len(list(O.glob('*.pdf'))), 'MB', round(sum(p.stat().st_size for p in O.glob('*.pdf')) / 1e6), flush=True)
