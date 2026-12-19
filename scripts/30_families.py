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
# former MPs the Graph data has no photo for: official photos from their own sansad.in records, saved by 35_family_photos.py
import base64
_added = 0
for m in D['formers']:
    f = R / 'raw' / 'family_photos' / f"{m['id']}.jpg"
    if not m.get('ph') and f.exists():
        m['ph'] = base64.b64encode(f.read_bytes()).decode('ascii')
        _added += 1
print('former MPs given a photo from raw/family_photos:', _added)
# nothing private may ride along: no e-mail addresses or phone numbers anywhere in the data
text = json.dumps(D, ensure_ascii=False)
assert not re.search(r'[\w.]+@[\w-]+\.\w+', text), 'an e-mail address is in the family data'
assert not re.search(r'(?<!\d)[6-9]\d{9}(?!\d)', re.sub(r'"ph":"[^"]*"', '', text)), 'a phone number is in the family data'
(OUT / 'families.json').write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

t = (G / 'party_graph.template.html').read_text(encoding='utf-8')


def sub(s, a, b):
    assert s.count(a) == 1, a[:60]
    return s.replace(a, b)


t = sub(t, '<html lang="en">', '<html lang="en" data-theme="light">')   # warm paper, unlike the rest of the site (user's choice)
t = re.sub(r'<link rel="preconnect"[^>]*>\s*<link href="https://fonts.googleapis.com[^>]*>\s*', '', t)
# the site's colours and type; fixed heights, because the frame grows to fit the page (a height in vh would chase itself)
t = sub(t, '</style>', '''/* restyled for the elections site: its navy ground, gold accent and type */
:root{--bg:#fbf6ec;--panel:#fffcf6;--ink:#221d17;--mut:#5f574c;--line:#ddd2c0;--rel:#9c9284;--band:#9f452f;--gold:#b07f00;--link:#1c5fb8;--fa:rgba(122,84,48,.72);--mo:rgba(122,84,48,.72);--sp:rgba(122,84,48,.72);--sel:#9f452f}
body{background:var(--bg);padding:18px 18px 8px;font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
#net text{font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
.zoom button{font-family:inherit}
header.band{background:transparent;color:var(--ink);padding:4px 0 18px}
h1{font-family:Georgia,"Times New Roman",serif;font-weight:400;font-size:24px;letter-spacing:0;color:#8f3b26}
.figs b{font-family:Georgia,"Times New Roman",serif;font-weight:400;color:var(--ink)}.figs span{color:var(--mut);opacity:1}
main{background:var(--panel);border:1px solid var(--line);border-radius:12px;overflow:hidden;max-width:none}
.seg button[aria-pressed=true]{background:#9f452f;color:#fbf3e8}
.ftabs button[aria-pressed=true]{background:#9f452f;color:#fbf3e8;border-color:#9f452f}
.fig{height:720px}
footer.band{border-top:0;padding:16px 0 0}
@media(max-width:900px){.fig{height:520px}}
.howto{margin:0 16px 10px;color:var(--mut);font-size:14px;line-height:1.45;max-width:80ch}.howto b{color:var(--ink);font-weight:600}
h2{font-size:17px;font-weight:500}
.key[hidden],.howto[hidden]{display:none}#tree{min-height:460px;overflow:auto;padding:4px 16px 16px}#tree svg{display:block;margin:0 auto}.treehead{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;margin:4px 0 6px;font-size:15px}.treehead span{color:var(--mut);font-size:13px}.tlink{fill:none;stroke:var(--fa);stroke-width:2;stroke-linecap:round}.tsp{stroke-dasharray:1 6}.tmo{stroke-dasharray:8 5}.tnode{cursor:pointer}.tname{fill:var(--ink);font-size:13px}.tsub{fill:var(--mut);font-size:12px}
.fsort{display:flex;gap:8px;align-items:center;margin:4px 0 10px;color:var(--mut);font-size:14px}.fsort select{background:var(--panel);color:var(--ink);border:1px solid #b9ad99;border-radius:6px;padding:4px 8px;font:inherit}.fam .yr{display:block;color:var(--mut);font-size:13px;font-weight:400;margin:1px 0 2px}
</style>''')
# colour is for parties only, the same validated set as the home page's seat chart; every family link is one soft buff,
# told apart by line style (father solid, mother dashed, spouse dotted), as the legend already shows
t = sub(t, "const COL={BJP:'#f07d00',INC:'#1565c0',SP:'#d32f2f',AITC:'#2e9e5b',DMK:'#6d2a8c',TDP:'#e0b000',SHS:'#8d5524','JD(U)':'#00838f','NCP-SP':'#c2185b',IND:'#4a4a4a'};",
        "const COL={BJP:'#e8590c',INC:'#1c6dd0',SP:'#0f8a5f',AITC:'#c48a00',DMK:'#7048c8',TDP:'#a0522d','JD(U)':'#d1307e'};")
t = sub(t, "const OTHER='#93a39c';", "const OTHER='#a39d93';")
# a one-line guide on how to read the picture, under the legend
t = sub(t, '<div class="key" id="key"></div>',
        '<div class="key" id="key"></div>\n    <p class="howto"><b>How to read this:</b> each dot is an MP, grouped by party. '
        'Bright dots with lines are MPs whose parent or spouse also sat in Parliament; the faint dots have no such link. '
        'Pick a family on the right, or search a name, to zoom in on it.</p>')
# with nothing selected, fade the MPs who have no family link so the families stand out
t = sub(t, "const o=dim||!inHouse(m)?.12:1;",
        "const o=dim||!inHouse(m)?.12:(!lit&&!hiParty&&!hasFam.has(m.id)?.35:1);")
# families in time order: each family dated by the year its first member entered Parliament, members listed in the
# order they entered (Lok Sabha number -> general election year; Rajya Sabha years as given), with an Order menu
t = sub(t, "const famOf=new Map();families.forEach((F,i)=>F.ids.forEach(id=>famOf.set(id,i)));",
        "const famOf=new Map();families.forEach((F,i)=>F.ids.forEach(id=>famOf.set(id,i)));\n"
        "const LSY={1:1952,2:1957,3:1962,4:1967,5:1971,6:1977,7:1980,8:1984,9:1989,10:1991,11:1996,12:1998,13:1999,14:2004,15:2009,16:2014,17:2019,18:2024};\n"
        "const since=o=>{const y=[];String(o.ls||'').split(',').forEach(n=>{const v=LSY[+n];if(v)y.push(v);});(String(o.rs||'').match(/\\b(19|20)\\d\\d\\b/g)||[]).forEach(v=>y.push(+v));return y.length?Math.min(...y):null;};\n"
        "const born=o=>{const m=String(o.dob||'').match(/\\b(18|19|20)\\d\\d\\b/);return m?+m[0]:null;};\n"
        "families.forEach(F=>{F.ids.sort((a,b)=>{const A=byId.get(a),B=byId.get(b);return (since(A)??9999)-(since(B)??9999)||(born(A)??9999)-(born(B)??9999)||A.n.localeCompare(B.n);});\n"
        "  const ys=F.ids.map(id=>since(byId.get(id))).filter(Boolean);F.since=ys.length?Math.min(...ys):null;});\n"
        "let famSort='old';")
t = sub(t, "const list=families.map((F,i)=>[F,i]).filter(([F])=>famVis(F));",
        "const list=families.map((F,i)=>[F,i]).filter(([F])=>famVis(F)).sort(([A],[B])=>famSort==='big'?B.ids.length-A.ids.length||A.name.localeCompare(B.name)"
        ":famSort==='az'?A.name.localeCompare(B.name):(A.since??9999)-(B.since??9999)||B.ids.length-A.ids.length||A.name.localeCompare(B.name));")
t = sub(t, "<b>${esc(F.name)}</b>${F.cross?'<span class=\"xp\">Across parties</span>':''}",
        "<b>${esc(F.name)}</b>${F.since?`<span class=\"yr\">in Parliament since ${F.since}</span>`:''}${F.cross?'<span class=\"xp\">Across parties</span>':''}")
t = sub(t, "<i>(${isFormer(id)?'former':o.h})</i>",
        "<i>(${isFormer(id)?'former':o.h}${since(o)?`, from ${since(o)}`:''})</i>")
t = sub(t, '<ul class="fam" id="fam"></ul>',
        '<label class="fsort">Order <select id="fsort"><option value="old">Oldest family first</option>'
        '<option value="big">Largest family first</option><option value="az">A to Z</option></select></label>\n      <ul class="fam" id="fam"></ul>')
t = sub(t, "document.querySelectorAll('#ftabs button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));renderFam();paint();});",
        "document.querySelectorAll('#ftabs button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));renderFam();paint();});\n"
        "document.getElementById('fsort').addEventListener('change',e=>{famSort=e.target.value;renderFam();});")
# family tree view of the chosen family, beside the network; members ordered by generation
t = sub(t, "document.getElementById('fsort').addEventListener('change',e=>{famSort=e.target.value;renderFam();});",
        "document.getElementById('fsort').addEventListener('change',e=>{famSort=e.target.value;renderFam();});" + (Path(__file__).with_name('families_tree.js')).read_text(encoding='utf-8'))
t = sub(t, "'<li class=\"empty\">None.</li>';\n}", "'<li class=\"empty\">None.</li>';\n  if(layout==='tree')drawTree();\n}")
t = sub(t, '<div class="seg" role="group" aria-label="Colour dots by">',
        '<div class="seg" role="group" aria-label="Layout" id="layout"><button data-l="net" aria-pressed="true">Network by party</button>'
        '<button data-l="tree" aria-pressed="false">Family tree</button></div>\n      <div class="seg" role="group" aria-label="Colour dots by">')
t = sub(t, '  </section>\n  <aside>',
        '    <p class="howto" id="treenote" hidden><b>How to read this:</b> one family at a time, eldest generation at the top. '
        'Pick a family on the right to see its tree. A child hangs from the middle of their parents; a dotted line joins a couple, a dashed line comes from a mother alone; '
        'circle = sitting MP, square = former MP, colour = party. Click a person for their details.</p>\n'
        '    <div class="tree" id="tree" hidden></div>\n  </section>\n  <aside>')
# legend swatches for MPs: BJP orange as on the home page
t = t.replace("fill=\"#f07d00\"", "fill=\"#e8590c\"")
t = sub(t, 'height="10" rx="1.5" fill="#1565c0"', 'height="10" rx="1.5" fill="#1c6dd0"')   # legend swatch, Congress blue as elsewhere
t = sub(t, "const tcol=t=>mix('#cfe9dc','#08372a',(t-1)/7);", "const tcol=t=>mix('#eadfcb','#7a3415',(t-1)/7);   // more terms, darker")
# load the data instead of having it written in, and tell the site how tall the page is
t = sub(t, '<script>\n{\nconst D=/*DATA*/null;', '''<script>
fetch('families.json').then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((D) => {''')
end = t.rindex('}\n</script>')
t = t[:end] + '''}).catch(() => { document.getElementById('fig').textContent = 'The family data could not be loaded.'; });
if (parent !== window) new ResizeObserver(() => parent.postMessage({familiesHeight: document.documentElement.scrollHeight}, location.origin === 'null' ? '*' : location.origin)).observe(document.body);
</script>''' + t[end + len('}\n</script>'):]
# Prime Ministers: "Former Prime Minister" (or "Prime Minister") where the page would say MP.
# List: pmindia.gov.in, Former Prime Ministers, read 17 Dec 2026; matched to people on the page by sansad.in member number.
# (Chandra Shekhar, Prime Minister 1990-91, is not on the page as a member of his own; the sitting MP of that name is someone else.)
PM = {'f898': 'Former Prime Minister', 'f1012': 'Former Prime Minister', 'f1771': 'Former Prime Minister', 'f2336': 'Former Prime Minister',
      'f2731': 'Former Prime Minister', 'f3960': 'Former Prime Minister', '4589': 'Prime Minister'}
t = sub(t, "const who=o=>isFormer(o.id)?'former MP':`${HN[o.h]} MP`;",
        "const PM=" + json.dumps(PM) + ";\nconst who=o=>PM[o.id]?PM[o.id]:isFormer(o.id)?'former MP':`${HN[o.h]} MP`;")
t = sub(t, "const lines=former?[`Former MP · ${fHouses(m)}`", "const lines=former?[`${PM[m.id]||'Former MP'} · ${fHouses(m)}`")
t = sub(t, "<small>${label} · ${isFormer(o.id)?'former':'sitting'} MP · ${esc(o.p)}", "<small>${label} · ${PM[o.id]||(isFormer(o.id)?'former':'sitting')+' MP'} · ${esc(o.p)}")
# a relative's role: former or sitting, as it is (it said "sitting MP" for everyone)
kin = "<small>${esc(e.label)} of · sitting MP · ${esc(byId.get(e.mp).p)}"
assert t.count(kin) == 2
t = t.replace(kin, "<small>${esc(e.label)} of · ${PM[e.mp]||(isFormer(e.mp)?'former':'sitting')+' MP'} · ${esc(byId.get(e.mp).p)}")
# the photo goes inside the person's own box in the card, not floated top right
t = sub(t, "c.innerHTML=`<div class=\"card\">${photo(m,'ph')}<h3>${esc(m.n)}</h3><span class=\"chip\" style=\"background:${pcol(m.p)}\">${esc(m.p)}</span><span class=\"chip out\">Former MP</span>",
        "c.innerHTML=`<div class=\"card\"><h3>${esc(m.n)}</h3><span class=\"chip\" style=\"background:${pcol(m.p)}\">${esc(m.p)}</span><span class=\"chip out\">${PM[m.id]||'Former MP'}</span>")
t = sub(t, '<span class="pn me"><small>Former MP</small>${esc(m.n)}</span>', '<span class="pn me">${photo(m,\'pme\')}<small>${PM[m.id]||\'Former MP\'}</small>${esc(m.n)}</span>')
t = sub(t, "c.innerHTML=`<div class=\"card\">${photo(m,'ph')}<h3>${esc(m.n)}</h3><span class=\"chip\" style=\"background:${pcol(m.p)}\">${esc(m.p)}</span><span class=\"chip\" style=\"background:${tcol(m.t)}",
        "c.innerHTML=`<div class=\"card\"><h3>${esc(m.n)}</h3><span class=\"chip\" style=\"background:${pcol(m.p)}\">${esc(m.p)}</span>${PM[m.id]?`<span class=\"chip out\">${PM[m.id]}</span>`:''}<span class=\"chip\" style=\"background:${tcol(m.t)}")
t = sub(t, '<span class="pn me"><small>MP</small>${esc(m.n)}</span>', '<span class="pn me">${photo(m,\'pme\')}<small>${PM[m.id]||\'MP\'}</small>${esc(m.n)}</span>')
t = sub(t, "const subtitle=o=>isFormer(o.id)?`${o.p} · former MP · ${o.s}`", "const subtitle=o=>PM[o.id]?`${o.p} · ${PM[o.id]} · ${o.s}`:isFormer(o.id)?`${o.p} · former MP · ${o.s}`")
t = sub(t, '</style>', '.tpm{fill:#9f452f;font-weight:600}.pme{display:block;width:84px;height:104px;object-fit:cover;object-position:top;border-radius:6px;margin:2px auto 6px;background:var(--panel)}\n</style>')
# staggered list rows, as on the rest of the site
t = sub(t, '</body>', '<script>' + (Path(__file__).parent / 'stagger.js').read_text(encoding='utf-8') + '</script>\n</body>')
(OUT / 'families.html').write_text(t, encoding='utf-8')
print(f"families.json {len(D['mps'])} MPs, {len(D['edges'])} links, {(OUT / 'families.json').stat().st_size // 1024} KB; families.html written")
