"""Official photos for former MPs on the Families page who have none in the Graph data.

Each photo comes from that person's own sansad.in member record (Lok Sabha: api_ls/member/<no>, photoUrl;
Rajya Sabha: api_rs/member/bio-data?mpCode=<no>, else the Rajya Sabha photo file for that number), so it is
always the right person. Saved as small JPEG thumbnails in raw/family_photos/<id>.jpg (not published as files;
30_families.py puts them into families.json). Photos already saved are skipped. Run with python -I.
    python -I scripts/35_family_photos.py            # from each person's sansad.in record
    python -I scripts/35_family_photos.py --gemini   # then, for the rest, Gemini search limited to official sites
The Graph folder is only read, never changed.
"""
import io
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image

R = Path(__file__).resolve().parent.parent
OUT = R / 'raw' / 'family_photos'
W = 120   # same thumbnail width as Graph/fetch_photos.py
OK_HOSTS = ('sansad.in', 'rajyasabha.nic.in', 'loksabha.nic.in')


def get(url, raw=True):
    host = re.sub(r'^https://([^/]+)/.*$', r'\1', url)
    if not url.startswith('https://') or not any(host == h or host.endswith('.' + h) for h in OK_HOSTS):
        raise ValueError(f'not an official address: {url}')
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as r:
        b = r.read(3_000_000)
    return b if raw else json.loads(b)


def thumb(b):
    im = Image.open(io.BytesIO(b))
    if im.format not in ('JPEG', 'PNG', 'GIF', 'WEBP') or im.width < 40 or im.height < 40:
        raise ValueError(f'not a usable photo ({im.format} {im.size})')
    im = im.convert('RGB')
    if len(set(im.resize((16, 16)).getdata())) < 4:
        raise ValueError('blank image')
    from PIL import ImageStat
    if ImageStat.Stat(im.convert('L')).mean[0] < 35:
        raise ValueError('too dark to make out')
    im.thumbnail((W, int(W * 1.4)))
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=72, optimize=True)
    return out.getvalue()


def photo_url(m):
    u = m.get('u') or ''
    if (n := re.search(r'sansad\.in/ls/members/biography/(\d+)', u)):
        return [get(f'https://sansad.in/api_ls/member/{n[1]}?locale=en', raw=False).get('photoUrl')]
    if (n := re.search(r'sansad\.in/rs/members/biography\w*/(\d+)', u)):
        urls = []
        try:
            d = get(f'https://sansad.in/api_rs/member/bio-data?mpCode={n[1]}&locale=en', raw=False)
            urls += [v for v in re.findall(r'"\w*(?:[Pp]hoto|[Ii]mage)\w*"\s*:\s*"(https://[^"]+)"', json.dumps(d))]
        except Exception:
            pass
        return urls + [f'https://sansad.in/getFile/newmembers/photos/P{n[1]}.jpg?source=rajyasabha']
    return []


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    D = json.loads((R / 'dashboard' / 'families.json').read_text(encoding='utf-8'))
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [m for m in D['formers'] if not m.get('ph') and not (OUT / f"{m['id']}.jpg").exists()]
    got, none = 0, []
    for m in todo:
        saved = False
        try:
            for url in filter(None, photo_url(m)):
                try:
                    (OUT / f"{m['id']}.jpg").write_bytes(thumb(get(url)))
                    saved = True
                    break
                except Exception as e:
                    last = e
        except Exception as e:
            last = e
        if saved:
            got += 1
        else:
            none.append((m['id'], m['n'], str(locals().get('last', 'no photo address'))[:80]))
        time.sleep(0.4)
    print(f'{got} photos saved, {len(none)} without one, {len(todo)} tried -> {OUT}')
    for x in none:
        print('  none:', *x)


GEMINI_SYSTEM = """You find official portrait photographs of former Indian MPs for a public, non-partisan website.
Use Google Search. Only use pages on official Indian government websites: addresses ending in .gov.in or .nic.in, or sansad.in.
Never use Wikipedia, Wikimedia, news sites, social media or any other site. For each person give the address of the official page
about that person and the direct address of the photo of that person shown on that page. If you are not sure the page and photo
are of that exact person, give null. Never guess an address."""


def official(url):
    host = re.sub(r'^https://([^/]+)/?.*$', r'\1', url or '')
    return bool(url) and url.startswith('https://') and (host.endswith('.gov.in') or host.endswith('.nic.in') or host in ('sansad.in', 'www.sansad.in'))


def fetch(url):
    if not official(url):
        raise ValueError(f'not an official address: {url}')
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(3_000_000)


def gemini():
    """For people sansad.in has no photo for: Gemini (with Google Search) suggests an official page and photo.
    A suggestion is used only if both are on official sites, the page names the person and shows that very photo,
    and the photo is a real, readable image. Every source is recorded in raw/family_photos/sources.json."""
    from gemini_client import GeminiStopped, ask
    D = json.loads((R / 'dashboard' / 'families.json').read_text(encoding='utf-8'))
    src_f = OUT / 'sources.json'
    src = json.loads(src_f.read_text(encoding='utf-8')) if src_f.exists() else {}
    left = [m for m in D['formers'] if not m.get('ph') and not (OUT / f"{m['id']}.jpg").exists()]
    clean = lambda n: re.sub(r'^(Shri|Smt|Dr|Prof|Kumari)\.?\s+', '', n, flags=re.I).strip()
    lines = [f"{m['id']}: {clean(m['n'])}; party {m.get('p')}; state {m.get('s') or ''}; "
             + (f"Lok Sabha {m['ls']}" if m.get('ls') else f"Rajya Sabha {m.get('rs')}") for m in left]
    print(len(left), 'people for Gemini')
    if not left:
        return
    prompt = ('For each person below, reply with only a JSON list: [{"id": "...", "page": "https://...", "photo": "https://..."}], '
              'with null for page and photo when there is no official photo.\n\n' + '\n'.join(lines))
    try:
        reply = ask(prompt, system=GEMINI_SYSTEM, temperature=0, max_tokens=8192, search=True)
    except GeminiStopped as e:
        print('Stopped:', e); return
    m_ = re.search(r'\[.*\]', reply, re.S)
    try:
        got = json.loads(m_[0]) if m_ else []
    except ValueError:
        got = []
    byid = {m['id']: m for m in left}
    for g in got:
        m = byid.get(str(g.get('id')))
        if not m or not g.get('photo'):
            continue
        why = None
        try:
            page = fetch(g.get('page')).decode('utf-8', 'replace')
            sur = clean(m['n']).split()[-1].strip('.').lower()
            img_path = re.sub(r'^https://[^/]+', '', g['photo'])
            if sur not in page.lower():
                why = 'page does not name the person'
            elif img_path not in page and g['photo'].rsplit('/', 1)[-1] not in page:
                why = 'page does not show that photo'
            else:
                (OUT / f"{m['id']}.jpg").write_bytes(thumb(fetch(g['photo'])))
                src[m['id']] = {'name': m['n'], 'page': g['page'], 'photo': g['photo'], 'via': 'Gemini search'}
        except Exception as e:
            why = str(e)[:80]
        print(f"  {m['id']} {m['n']}: " + (f'not used ({why}) {g.get("page")}' if why else f"saved from {g['page']}"))
    src_f.write_text(json.dumps(src, ensure_ascii=False, indent=1), encoding='utf-8')
    print('without a photo:', ', '.join(m['n'] for m in D['formers'] if not m.get('ph') and not (OUT / f"{m['id']}.jpg").exists()))


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    gemini() if '--gemini' in sys.argv else main()
