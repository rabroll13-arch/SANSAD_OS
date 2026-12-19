"""Download ECI statistical-report Excel files (www.eci.gov.in only). Resumable.
Use is subject to ECI's notice: academic/research use; statutory forms are the final record."""
import json, re, time, sys, hashlib, urllib.request, urllib.parse
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
API = "https://www.eci.gov.in/eci-backend/public/api/election-result?category_id="
CATS = [1,2,3,4,5,6,7,8,9,10,12,13,14,16,17,23,24,25,26,27,28,37,38,
        29,30,31,32,33,34,35,36]   # 2023 assembly elections (MZ, MP, RJ, TG) and by-elections Jul 2023 - Dec 2024
UA = {"User-Agent": "Mozilla/5.0 (research data download)"}

def get(url):
    for n in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return r.read()
        except Exception as e:
            err = e; time.sleep(3 * (n + 1))
    raise err

man, fail = [], []
for c in CATS:
    j = json.loads(get(API + str(c))); time.sleep(1)
    d = RAW / f"{c:02d}"; d.mkdir(parents=True, exist_ok=True)
    for r in j["results"]:
        u = r["xlsx_url"]
        p = urllib.parse.urlsplit(u)
        if p.scheme != "https" or p.hostname != "www.eci.gov.in":
            fail.append((c, r["title"], "unexpected host: " + str(u))); continue
        ext = r["xls_extension"].lower()
        f = d / (f"{r['id']}_" + re.sub(r"[^A-Za-z0-9]+", "_", r["title"]).strip("_")[:70] + "." + ext)
        if not f.exists():
            try:
                b = get(urllib.parse.urlunsplit(p._replace(path=urllib.parse.quote(urllib.parse.unquote(p.path)))))
                if b[:4] != b"PK\x03\x04" and b[:4] != b"\xd0\xcf\x11\xe0":
                    fail.append((c, r["title"], "not Excel: " + repr(b[:60])));
                f.write_bytes(b); time.sleep(1.2)
            except Exception as e:
                fail.append((c, r["title"], repr(e))); continue
        man.append(dict(category_id=c, election=j["cat_name"].strip(), id=r["id"], title=r["title"].strip(),
                        url=u, file=f.relative_to(ROOT).as_posix(), bytes=f.stat().st_size))
    print(c, j["cat_name"], len(j["results"]), flush=True)
(ROOT / "data" / "manifest.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf8")
print("files", len(man), "MB", round(sum(m["bytes"] for m in man) / 1e6, 1)); print("FAILED/ODD", len(fail)); [print(" ", x) for x in fail]
