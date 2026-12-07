"""Fast first scan (Windows text recognition): which affidavits are in English, and which pages hold the asset tables.
Writes only page numbers and an English yes/no, no text."""
import sys, json, subprocess, shutil, time, re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R = Path(__file__).resolve().parent.parent
PDF = R / 'affidavits' / 'pdf'
TMP = Path(sys.argv[1])
TMP.mkdir(parents=True, exist_ok=True)
OUTF = R / 'affidavits' / 'pages.json'
done = json.load(open(OUTF)) if OUTF.exists() else {}
REND = r'''
import sys, pypdfium2
from pathlib import Path
d = pypdfium2.PdfDocument(sys.argv[1]); o = Path(sys.argv[2])
for i in range(min(len(d), 80)):
    p = d[i]; w, h = p.get_size()
    p.render(scale=1500 / max(min(w, h), 1)).to_pil().convert('L').save(o / f'{i:02d}.png', compress_level=1)
'''


def one(f):
    t = TMP / f.stem
    shutil.rmtree(t, ignore_errors=True)
    t.mkdir()
    try:
        subprocess.run([sys.executable, '-I', '-c', REND, str(f), str(t)], capture_output=True, timeout=300)
        subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(R / 'scripts/ocr.ps1'), str(t)], capture_output=True, timeout=600)
        T = []
        for p in sorted(t.glob('*.png')):
            q = Path(str(p) + '.json')
            T.append(' '.join(w[0] for w in json.load(open(q, encoding='utf8'))['words']) if q.exists() else '')
    finally:
        shutil.rmtree(t, ignore_errors=True)
    full = ' '.join(T)
    letters = len(re.findall(r'[A-Za-z]{4,}', full)) / max(1, len(T))
    eng = letters >= 45 and bool(re.search(r'mov[ea]{0,2}ble', full, re.I))
    b = [i for i, x in enumerate(T) if re.search(r'abstract|gtract|details\s+given\s+in', x, re.I) and i > len(T) * .35]
    pages = set()
    if b:
        pages |= set(range(b[-1], min(b[-1] + 4, len(T))))
    for i, x in enumerate(T):
        if i < (b[-1] if b else len(T)) and re.search(r'spouse|self|gross|total', x, re.I) and re.search(r'gross|grand|total value|market|mov[ea]*ble|loan|dues|liabilit|purchase|inherit', x, re.I):
            pages.add(i)
        if i < (b[-1] if b else 0) and re.search(r'contracts?\s+entered', x, re.I):
            pages.add(i)
    return f.stem, dict(n=len(T), english=eng, b=b[-1] if b else None, pages=sorted(pages))


todo = [f for f in sorted(PDF.glob('*.pdf')) if f.stem not in done]
t0 = time.time()
with ThreadPoolExecutor(14) as ex:
    for i, (k, v) in enumerate(ex.map(one, todo)):
        done[k] = v
        if i % 100 == 0:
            print(i, len(todo), round(time.time() - t0), flush=True)
            json.dump(done, open(OUTF, 'w'))
json.dump(done, open(OUTF, 'w'))
E = [v for v in done.values() if v['english']]
print('files', len(done), 'english', len(E), 'with summary', sum(v['b'] is not None for v in E), 'pages', sum(len(v['pages']) for v in E if v['b'] is not None), round(time.time() - t0))
