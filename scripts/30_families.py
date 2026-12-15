"""Families page: the MPs' family network from D:/Sansad/Graph, made into two files the site loads only when the
Families tab is first opened (so the ~4 MB of data and photos never slows the rest of the site):
  dashboard/families.json  the graph's data, taken from Graph/party_graph.html as build_party_graph.py wrote it
  dashboard/families.html  Graph/party_graph.template.html, restyled to the site's dark theme, fetching that JSON
23_pages.py copies both into docs/. Rerun after build_party_graph.py, then 11_build_site.py and 23_pages.py.
The Graph files are only read here, never changed."""
import json
import re
from pathlib import Path

R = Path(__file__).resolve().parent.parent
G = Path(r'D:/Sansad/Graph')
OUT = R / 'dashboard'

built = (G / 'party_graph.html').read_text(encoding='utf-8')
i = built.index('const D=') + len('const D=')
j = built.index(';\nconst NS=', i)
D = json.loads(built[i:j])
# nothing private may ride along: no e-mail addresses or phone numbers anywhere in the data
text = json.dumps(D, ensure_ascii=False)
assert not re.search(r'[\w.]+@[\w-]+\.\w+', text), 'an e-mail address is in the family data'
assert not re.search(r'(?<!\d)[6-9]\d{9}(?!\d)', re.sub(r'"ph":"[^"]*"', '', text)), 'a phone number is in the family data'
(OUT / 'families.json').write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

t = (G / 'party_graph.template.html').read_text(encoding='utf-8')


def sub(s, a, b):
    assert s.count(a) == 1, a[:60]
    return s.replace(a, b)


t = sub(t, '<html lang="en">', '<html lang="en" data-theme="dark">')
t = re.sub(r'<link rel="preconnect"[^>]*>\s*<link href="https://fonts.googleapis.com[^>]*>\s*', '', t)
# the site's colours and type; fixed heights, because the frame grows to fit the page (a height in vh would chase itself)
t = sub(t, '</style>', '''/* restyled for the elections site: its navy ground, gold accent and type */
:root{--bg:#161616;--panel:#1f1f1f;--ink:#ececea;--mut:#adadaa;--line:#333333;--rel:#8c8c8a;--band:#b9563d;--gold:#e0b25a;--link:#b4c7cc}
body{background:transparent;font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
#net text{font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
.zoom button{font-family:inherit}
header.band{background:transparent;color:var(--ink);padding:4px 0 18px}
h1{font-family:Georgia,"Times New Roman",serif;font-weight:400;font-size:24px;letter-spacing:0;color:#e4cba2}
.figs b{font-family:Georgia,"Times New Roman",serif;font-weight:400;color:#f4f4f2}.figs span{color:var(--mut);opacity:1}
main{background:var(--bg);border:1px solid var(--line);border-radius:12px;overflow:hidden;max-width:none}
.seg button[aria-pressed=true]{background:#b9563d;color:#fbf3e8}
.ftabs button[aria-pressed=true]{background:#b9563d;color:#fbf3e8;border-color:#b9563d}
.fig{height:720px}
footer.band{border-top:0;padding:16px 0 0}
@media(max-width:900px){.fig{height:520px}}
</style>''')
# load the data instead of having it written in, and tell the site how tall the page is
t = sub(t, '<script>\n{\nconst D=/*DATA*/null;', '''<script>
fetch('families.json').then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((D) => {''')
end = t.rindex('}\n</script>')
t = t[:end] + '''}).catch(() => { document.getElementById('fig').textContent = 'The family data could not be loaded.'; });
if (parent !== window) new ResizeObserver(() => parent.postMessage({familiesHeight: document.documentElement.scrollHeight}, location.origin === 'null' ? '*' : location.origin)).observe(document.body);
</script>''' + t[end + len('}\n</script>'):]
(OUT / 'families.html').write_text(t, encoding='utf-8')
print(f"families.json {len(D['mps'])} MPs, {len(D['edges'])} links, {(OUT / 'families.json').stat().st_size // 1024} KB; families.html written")
