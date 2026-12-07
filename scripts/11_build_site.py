"""Turns the one-page dashboard into the multi-page control-room site (dashboard/site.html)."""
import re, json
from pathlib import Path
O = Path(__file__).resolve().parent.parent / 'dashboard'
t = (O / 'index.html').read_text(encoding='utf8')


def cut(start, end):
    i = t.index(start)
    return t[i:t.index(end, i)]


kpis = cut('  <div class="ei-kpis"', '  <div class="ei-two">')
charts = cut('  <div class="ei-two">\n    <section class="ei-card" id="seats-by-party">', '  <section class="ei-card" id="seat-table">')
table = cut('  <section class="ei-card" id="seat-table">', '  <div class="ei-two">\n    <section class="ei-card" id="across-turnout">')
across = cut('  <div class="ei-two">\n    <section class="ei-card" id="across-turnout">', '  <details class="ei-foot"')
lead = cut('    <p class="ei-lead" id="lead">', '  </header>')
filters = cut('  <div class="ei-filters" id="filters">', '  <div class="ei-kpis"')
css = re.search(r'<style>(.*?)</style>', t, re.S)[1]
js = re.search(r'<script>(.*)</script>', t, re.S)[1]

CSS2 = '''
#dash-root { --dash-gutter: 0; }
.ei { --color-fg: #e8eefb; --color-fg-muted: #9db0d0; --color-bg: #0a111f; --color-panel: #0e1728; --color-border-line: #22324f; --cds-text-secondary: #a9bbd9; --cds-chart-grid: #1b2942; --cds-chart-axis: #3a4f76; --cds-chart-reference: #46608f; --cds-chart-muted: #7386a8; --cds-surface-popover: #16233b; --cds-border: #35507f;
  color-scheme: dark; background: #0a111f; background-image: linear-gradient(#111c31 1px, transparent 1px), linear-gradient(90deg, #111c31 1px, transparent 1px); background-size: 44px 44px; min-height: 100%; padding: 0 max(16px, env(safe-area-inset-right, 0px)) 48px max(16px, env(safe-area-inset-left, 0px)); gap: 20px; align-content: start; }
.ei a { color: #8fc1ff; }
.ei-mast { display: flex; flex-wrap: wrap; gap: 8px 24px; align-items: center; margin: 0 calc(-1 * max(16px, env(safe-area-inset-right, 0px))) 0 calc(-1 * max(16px, env(safe-area-inset-left, 0px))); padding: 14px max(16px, env(safe-area-inset-right, 0px)) 14px max(16px, env(safe-area-inset-left, 0px)); background: #070c17; border-bottom: 2px solid #f2b233; }
.ei-brand { font-family: var(--font-anthropic-serif); font-size: 22px; font-weight: 400; margin: 0; color: #fff; display: flex; gap: 12px; align-items: center; }
.ei-lamp { width: 10px; height: 10px; border-radius: 50%; background: #f2b233; box-shadow: 0 0 12px #f2b233; }
.ei-nav { display: flex; flex-wrap: wrap; gap: 4px; }
.ei-nav button { all: unset; cursor: pointer; padding: 8px 14px; border-radius: 6px; color: #a9bbd9; font-size: 14px; }
.ei-nav button:hover { color: #fff; background: #14203a; }
.ei-nav button[aria-current="page"] { color: #0a111f; background: #f2b233; font-weight: 600; }
.ei button:focus-visible, .ei select:focus-visible, .ei input:focus-visible { outline: 2px solid #f2b233; outline-offset: 2px; }
.ei-page { display: grid; gap: 20px; }
.ei-page > * { min-width: 0; }
.ei-v { color: #ffd27a; font-size: 30px; }
.ei .ei-card, .ei .ei-btn, .ei .ei-input, .ei .dash-select { background-color: #0e1728; color: #e8eefb; border-color: #2a3e63; }
.ei-hero { display: grid; gap: 12px; padding-top: 18px; }
.ei-hero .ei-lead { font-size: 19px; max-width: 60ch; }
.ei-big { font-family: var(--font-anthropic-serif); font-weight: 400; font-size: clamp(30px, 5vw, 52px); line-height: 1.08; margin: 0; color: #fff; text-wrap: balance; }
.ei-doors { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr)); gap: 12px; }
.ei-doors button { all: unset; cursor: pointer; background: #0e1728; border: 1px solid #2a3e63; border-radius: 10px; padding: 16px; display: grid; gap: 6px; }
.ei-doors button:hover { border-color: #f2b233; }
.ei-doors b { color: #ffd27a; font-weight: 600; }
.ei-doors span { color: #a9bbd9; font-size: 13px; }
.ei-mapgrid { display: grid; grid-template-columns: minmax(0, 1.7fr) minmax(0, 1fr); gap: 16px; align-items: start; }
@media (max-width: 820px) { .ei-mapgrid { grid-template-columns: minmax(0, 1fr); } }
.ei-seg { display: flex; flex-wrap: wrap; gap: 6px; }
.ei-seg button { all: unset; cursor: pointer; padding: 7px 12px; border: 1px solid #2a3e63; border-radius: 999px; font-size: 13px; color: #c5d4ee; }
.ei-seg button[aria-pressed="true"] { background: #f2b233; color: #0a111f; border-color: #f2b233; font-weight: 600; }
.ei-map { position: relative; min-height: 520px; }
.ei-map svg { display: block; width: 100%; touch-action: none; cursor: grab; }
.ei-map svg:active { cursor: grabbing; }
.ei-zoom { display: flex; gap: 6px; justify-content: flex-end; margin-bottom: 8px; }
.ei-zoom button { all: unset; cursor: pointer; min-width: 34px; height: 34px; padding: 0 10px; box-sizing: border-box; text-align: center; line-height: 34px; border: 1px solid #2a3e63; border-radius: 8px; color: #e8eefb; background: #14203a; font-size: 16px; }
.ei-zoom button:hover { border-color: #f2b233; }
.ei-map path.s { stroke: #0a111f; stroke-width: .6; vector-effect: non-scaling-stroke; cursor: pointer; }
.ei-map path.s:hover { stroke: #fff; stroke-width: 1.5; }
.ei-map path.on { stroke: #ffd27a; stroke-width: 2.4; }
.ei-key { display: flex; flex-wrap: wrap; gap: 8px 16px; font-size: 12px; color: #a9bbd9; margin-top: 8px; }
.ei-key i { display: inline-block; width: 14px; height: 14px; border-radius: 3px; margin-right: 6px; vertical-align: -2px; }
.ei-dl { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 6px 14px; font-size: 14px; margin: 10px 0 0; }
.ei-dl dt { color: #9db0d0; }
.ei-dl dd { margin: 0; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.ei-table td.ei-wrap { white-space: normal; min-width: 180px; }
.ei-table td.ei-wide { min-width: 300px; vertical-align: top; }
.ei-src { display: grid; gap: 10px; line-height: 1.55; max-width: 80ch; }
.ei-src p { margin: 0; }
@media (prefers-reduced-motion: no-preference) { .ei-lamp { animation: eilamp 2.4s ease-in-out infinite; } @keyframes eilamp { 50% { opacity: .35; } } }
@media print { .ei-page[hidden] { display: grid !important; } }
'''

CSS2 += '''
.ei-qcard { position: relative; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 4px 18px; align-items: center; margin: 0 calc(-1 * max(16px, env(safe-area-inset-right, 0px))) 0 calc(-1 * max(16px, env(safe-area-inset-left, 0px))); padding: 16px max(16px, env(safe-area-inset-right, 0px)) 18px max(16px, env(safe-area-inset-left, 0px)); background: radial-gradient(120% 160% at 0% 0%, rgba(242, 154, 51, .22), transparent 45%), radial-gradient(120% 160% at 100% 100%, rgba(46, 160, 90, .16), transparent 45%), #0b1426; border-bottom: 1px solid #2a3e63; overflow: hidden; }
.ei-qcard:focus-visible { outline: 2px solid #f2b233; outline-offset: -2px; }
.ei-qmark { font-family: var(--font-anthropic-serif); font-size: 88px; line-height: .6; height: 44px; color: #f2b233; opacity: .9; align-self: start; padding-top: 8px; text-shadow: 0 0 24px rgba(242, 178, 51, .45); }
.ei-qbody { min-width: 0; display: grid; gap: 6px; }
.ei-qhead { display: flex; gap: 12px; align-items: baseline; }
.ei-qlab { font-size: 11px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: #f2b233; }
.ei-qnum { font-size: 11px; color: #7f93b6; font-variant-numeric: tabular-nums; }
.ei-qlist { margin: 0; padding: 0; list-style: none; min-height: 3.6em; display: grid; }
.ei-qlist li { display: none; gap: 6px; align-content: center; }
.ei-qlist li.on { display: grid; }
.ei-qlist q { font-family: var(--font-anthropic-serif); font-size: clamp(17px, 2.1vw, 22px); line-height: 1.35; color: #fff; quotes: none; text-wrap: balance; }
.ei-qby { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: baseline; }
.ei-qby cite { font-style: normal; font-weight: 600; color: #ffd27a; font-size: 13px; }
.ei-qby cite::before { content: "— "; }
.ei-qby small { color: #8ea3c6; font-size: 12px; }
.ei-qctl { display: flex; gap: 6px; align-self: center; }
.ei-qbtn { all: unset; cursor: pointer; width: 34px; height: 34px; box-sizing: border-box; display: grid; place-items: center; border: 1px solid #2a3e63; border-radius: 50%; color: #ffd27a; background: rgba(10, 17, 31, .6); font-size: 15px; }
.ei-qbtn:hover { border-color: #f2b233; background: #14203a; }
.ei-qbtn:focus-visible { outline: 2px solid #f2b233; outline-offset: 2px; }
.ei-qbar { position: absolute; left: 0; right: 0; bottom: 0; height: 3px; display: flex; }
.ei-qbar i { flex: 1; transform-origin: left; transform: scaleX(0); background: linear-gradient(90deg, #f29a33, #fff 50%, #2ea05a); opacity: .85; }
.ei-qcard.paused .ei-qbar i { opacity: .3; }
@media (prefers-reduced-motion: no-preference) { .ei-qlist li.on { animation: eiqin .6s var(--cds-ease-out, ease-out); } @keyframes eiqin { from { opacity: 0; transform: translateY(6px); } } .ei-qbar i { transition: transform .1s linear; } }
@media (prefers-reduced-motion: reduce) { .ei-qbar { display: none; } }
@media (max-width: 560px) { .ei-qcard { grid-template-columns: minmax(0, 1fr); } .ei-qmark { display: none; } .ei-qctl { justify-self: end; } }
@media print { .ei-qcard { display: none; } }
'''

# Freedom-struggle quotes for the scrolling ribbon: (quote, who, where/when). "attributed" = widely quoted, no primary record.
QUOTES = [
    ('It takes a loud voice to make the deaf hear.', 'Bhagat Singh & B. K. Dutt', 'Central Assembly leaflet, 1929, quoting Vaillant'),
    ('Revolution is an inalienable right of mankind. Freedom is an imperishable birthright of all.', 'Bhagat Singh & B. K. Dutt', 'statement in court, 1929'),
    ('Azad. Father: Swatantrata. Address: Jail.', 'Chandrashekhar Azad', 'his replies in court, aged 15, 1921'),
    ('Swaraj is my birthright, and I shall have it!', 'Bal Gangadhar Tilak', 'Home Rule movement'),
    ('Striving and sacrificing one’s life for a superior ideal can never be called suicide.', 'Bhagat Singh', 'letter to Sukhdev'),
    ('Sarfaroshi ki tamanna ab hamare dil mein hai…', 'Ram Prasad Bismil', 'verse by Bismil Azimabadi'),
    ('Tum mujhe khoon do, main tumhe azadi dunga.', 'Subhas Chandra Bose', 'to the INA, 1944'),
    ('The war neither began with us nor is it going to end with our lives.', 'Bhagat Singh, Sukhdev & Rajguru', 'last petition, 1931'),
    ('Dushman ki goliyon ka hum samna karenge, Azad hi rahe hain, Azad hi rahenge.', 'Chandrashekhar Azad', 'attributed'),
    ('Karo ya Maro — Do or Die.', 'Mahatma Gandhi', 'Quit India, 1942'),
    ('The sword of revolution is sharpened on the whetting-stone of ideas.', 'Bhagat Singh', 'statement in court, 1929'),
    ('I wish the downfall of the British Empire.', 'Ram Prasad Bismil', 'at the gallows, Gorakhpur, 1927'),
    ('Every blow aimed at me tonight is a nail in the coffin of the British Empire.', 'Lala Lajpat Rai', 'after the lathi charge, 1928'),
    ('Obstacles make a man perfect.', 'Bhagat Singh', 'letter to Sukhdev'),
    ('Kuchh aarzoo nahin hai, hai aarzoo to yeh, rakh de koi zara si khaak-e-watan kafan mein.', 'Ashfaqulla Khan', 'attributed'),
    ('Non-cooperation with evil is as much a duty as is cooperation with good.', 'Mahatma Gandhi', 'trial statement, 1922'),
    ('Crush your individuality first. Shake off the dreams of personal comfort.', 'Bhagat Singh', 'To Young Political Workers, 1931'),
    ('I say down with British Imperialism.', 'Udham Singh', 'Old Bailey, London, 1940'),
    ('At the stroke of the midnight hour, when the world sleeps, India will awake to life and freedom.', 'Jawaharlal Nehru', '14 August 1947'),
    ('Any man who stands for progress has to criticise, disbelieve and challenge every item of the old faith.', 'Bhagat Singh', 'Why I Am an Atheist, 1930'),
    ('I am not going to die, but going to be reborn in independent India.', 'Rajendra Lahiri', 'attributed, 1927'),
    ('I am proud of being an Indian. I am part of the indivisible unity that is Indian nationality.', 'Maulana Abul Kalam Azad', 'Ramgarh, 1940'),
    ('I leave to you only one thing, that is my dream, a golden dream – the dream of free India.', 'Surya Sen', 'attributed, last letter, 1934'),
    ('Main apni Jhansi nahi doongi.', 'Rani Lakshmibai', '1857, attributed'),
    ('Educate, Agitate, Organise.', 'Dr B. R. Ambedkar', ''),
    ('Inquilab Zindabad!', 'Bhagat Singh', 'slogan coined by Hasrat Mohani'),
    ('Dilli Chalo!', 'Subhas Chandra Bose', 'the INA’s call'),
    ('Where the mind is without fear and the head is held high…', 'Rabindranath Tagore', 'Gitanjali'),
]
_esc = lambda s: s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
_items = ''.join(f'<li><q>{_esc(q)}</q><cite>— {_esc(w)}</cite>' + (f'<small>{_esc(s)}</small>' if s else '') + '</li>' for q, w, s in QUOTES)
_dur = round(sum(len(q) + len(w) + len(s) + 12 for q, w, s in QUOTES) * 0.14)  # seconds per loop, about 55 px/s
_items = ''.join(f'<li{" class=\"on\"" if i == 0 else ""}><q>{_esc(q)}</q><span class="ei-qby"><cite>{_esc(w)}</cite>' + (f'<small>{_esc(s)}</small>' if s else '') + '</span></li>' for i, (q, w, s) in enumerate(QUOTES))
RIBBON = (f'<section class="ei-qcard" id="quotes" tabindex="0" aria-roledescription="carousel" aria-label="Voices of freedom: quotes from India’s freedom struggle. Left and right arrow keys change the quote.">'
          f'<div class="ei-qmark" aria-hidden="true">“</div>'
          f'<div class="ei-qbody"><div class="ei-qhead"><span class="ei-qlab">Voices of freedom</span><span class="ei-qnum" data-draw="qcount">—</span></div>'
          f'<ul class="ei-qlist" aria-live="polite">{_items}</ul></div>'
          f'<div class="ei-qctl"><button type="button" class="ei-qbtn" data-q="-1" aria-label="Previous quote">‹</button>'
          f'<button type="button" class="ei-qbtn" id="quotes-pause" aria-pressed="false" aria-label="Pause quotes"><span data-i="pause">❚❚</span><span data-i="play" hidden>▶</span></button>'
          f'<button type="button" class="ei-qbtn" data-q="1" aria-label="Next quote">›</button></div>'
          f'<div class="ei-qbar" aria-hidden="true"><i></i></div></section>')

PARL_JS = (Path(__file__).parent / 'home_parl.js').read_text(encoding='utf8')
CSS2 += '''
.ei-parl { display: grid; gap: 12px; }
.ei-parlbar { display: flex; flex-wrap: wrap; gap: 10px; align-items: end; }
.ei-parlbar label { display: grid; gap: 4px; font-size: 12px; color: #9db0d0; min-width: min(100%, 420px); }
.ei-parlbar select { width: 100%; }
.ei-chips button { display: inline-flex; align-items: center; gap: 6px; }
.ei-chips i { width: 10px; height: 10px; border-radius: 50%; }
.ei-chips select { width: auto; }
.ei-houses { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: 20px; align-items: end; }
@media (max-width: 760px) { .ei-houses { grid-template-columns: minmax(0, 1fr); } }
.ei-house { margin: 0; display: grid; gap: 6px; }
.ei-house figcaption { font-family: var(--font-anthropic-serif); font-size: 20px; color: #fff; text-align: center; }
.ei-house figcaption span { display: block; font-family: var(--font-anthropic-sans); font-size: 12px; color: #7f93b6; }
.ei-hemi { position: relative; min-height: 120px; }
.ei-hemi svg { display: block; width: 100%; height: auto; cursor: pointer; }
.ei-hemibig { font-family: var(--font-anthropic-serif); font-size: 30px; fill: #ffd27a; }
.ei-hemismall { font-size: 12px; fill: #a9bbd9; }
.ei-pvsum:empty { display: none; }
.ei-pvsum .ei-key i { width: 12px; height: 12px; }
.ei-hemi rect { transition: transform .9s cubic-bezier(.2, .7, .2, 1), fill .5s ease, opacity .3s ease; }
.ei-cut line { stroke: #ffd27a; stroke-width: 1.5; stroke-dasharray: 4 3; transition: transform .9s cubic-bezier(.2, .7, .2, 1); }
.ei-cutlab { font-size: 12px; fill: #ffd27a; transition: transform .9s cubic-bezier(.2, .7, .2, 1); }
.ei-ring { fill: none; stroke: #fff; stroke-width: 1.5; pointer-events: none; }
@media (prefers-reduced-motion: reduce) { .ei-hemi rect, .ei-cut line, .ei-cutlab { transition: none !important; } }
.ei-rules { font-size: 13px; color: #c3d0e6; }
.ei-rules summary { cursor: pointer; color: #9db0d0; }
.ei-rules dl { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; margin: 10px 0 0; }
.ei-rules dt { color: #fff; font-weight: 600; }
.ei-rules dd { margin: 2px 0 0; }
'''

NAV = [('home', 'Home'), ('map', 'Map'), ('results', 'Results'), ('people', 'People'), ('booths', 'Booths'), ('sources', 'Sources')]
nav = ''.join(f'<button type="button" data-go="{i}" id="nav-{i}">{n}</button>' for i, n in NAV)

HTML = f'''<meta name="dash-one-writer">
<meta name="dash-form" content="freeform">
<style>{css}{CSS2}</style>
<div class="ei">
  <div class="ei-mast"><h1 class="ei-brand" id="title"><span class="ei-lamp" aria-hidden="true"></span>India Elections 2024–2026</h1><nav class="ei-nav" aria-label="Pages">{nav}</nav></div>
  {RIBBON}

{filters.replace('class="ei-filters" id="filters"', 'class="ei-filters" id="filters" data-for="results"')}
  <section class="ei-page" id="home">
    <div class="ei-hero"><h2 class="ei-big" id="parl-h">Parliament today</h2>
    <p class="ei-lead" id="parl-lead">The Lok Sabha has <b data-draw="parlstat" data-source="parlstats" data-field="ls_seats" data-row="0">—</b> seats and the Rajya Sabha <b data-draw="parlstat" data-source="parlstats" data-field="rs_seats" data-row="0">—</b>. The largest party is <b data-draw="parlstat" data-source="parlstats" data-field="ls_top" data-row="0">—</b> in the Lok Sabha, with <b data-draw="parlstat" data-source="parlstats" data-field="ls_top_n" data-row="0">—</b> seats, and <b data-draw="parlstat" data-source="parlstats" data-field="rs_top" data-row="0">—</b> in the Rajya Sabha, with <b data-draw="parlstat" data-source="parlstats" data-field="rs_top_n" data-row="0">—</b>.</p></div>
    <section class="ei-card ei-parl" id="parliament">
      <div class="ei-parlbar"><label>Bill <select class="dash-select" data-draw="pbill" aria-label="Bill with a recorded vote" data-source="divisions"></select></label><label hidden>Vote <select class="dash-select" data-draw="pq" aria-label="Which recorded vote on this bill" data-source="divisions"></select></label></div>
      <div class="ei-seg ei-chips" role="group" aria-label="Highlight a party" data-draw="pchips" data-source="members"></div>
      <p class="ei-note" data-draw="pbillnote">—</p>
      <div class="ei-houses">
        <figure class="ei-house" id="house-ls"><figcaption>Lok Sabha <span>House of the People</span></figcaption><div class="ei-hemi" data-draw="hemi" data-house="LS" data-source="members benches divisions votes"></div></figure>
        <figure class="ei-house" id="house-rs"><figcaption>Rajya Sabha <span>Council of States</span></figcaption><div class="ei-hemi" data-draw="hemi" data-house="RS" data-source="members benches divisions votes"></div></figure>
      </div>
      <div class="ei-pvsum" id="vote-by-party" data-draw="pvsum" data-source="votes divisions members"></div>
      <p class="ei-note">Point at a seat for the member; choose one to light up their party. Seats are grouped by party with the ruling party on the right, as on the treasury benches; this is not the chamber’s real seating plan.</p>
      <details class="ei-rules" id="votes-needed"><summary>How many votes a bill needs</summary><dl>
        <dt>Ordinary Bill (Article 107)</dt><dd>Non-financial matters; starts in either House. Needs a simple majority in each House: more than half of the members present and voting.</dd>
        <dt>Money Bill (Article 110)</dt><dd>Taxes, borrowing and the Consolidated Fund; starts only in the Lok Sabha, on the President’s recommendation. Needs a simple majority in the Lok Sabha. The Rajya Sabha cannot reject or amend it and must return it within 14 days; the Lok Sabha may accept or reject its recommendations.</dd>
        <dt>Financial Bill (Article 117)</dt><dd>Revenue or spending, but not only Money Bill matters. Needs a simple majority in both Houses.</dd>
        <dt>Constitution Amendment Bill (Article 368)</dt><dd>Needs a special majority in each House separately: more than half of the House’s total membership, and at least two-thirds of the members present and voting. Changes to federal provisions must also be ratified by at least half the state legislatures.</dd>
      </dl></details>
    </section>
    <div class="ei-doors">
      <button type="button" data-go="map" id="door-map"><b>Map</b><span>All 543 Lok Sabha seats, coloured by party, margin, turnout or declared assets</span></button>
      <button type="button" data-go="results" id="door-results"><b>Results</b><span>18 sets of elections, every seat and every candidate</span></button>
      <button type="button" data-go="people" id="door-people"><b>People</b><span>Lok Sabha 2024 winners and runners-up, with what they declared</span></button>
      <button type="button" data-go="booths" id="door-booths"><b>Booths</b><span>Delhi 2025, vote by polling station</span></button>
    </div>
  </section>

  <section class="ei-page" id="map" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="map-h">Lok Sabha 2024, constituency map</h2></div>
    <div class="ei-filters">
      <div class="ei-seg" role="group" aria-label="Colour seats by"><button type="button" data-metric="party" aria-pressed="true" id="m-party">Winning party</button><button type="button" data-metric="margin" aria-pressed="false" id="m-margin">Winning margin</button><button type="button" data-metric="turnout" aria-pressed="false" id="m-turnout">Turnout</button><button type="button" data-metric="assets" aria-pressed="false" id="m-assets">Winner’s declared assets</button><button type="button" data-metric="cases" aria-pressed="false" id="m-cases">Winner’s pending criminal cases</button></div>
      <label>State or UT <select class="dash-select" data-draw="mapstate" aria-label="State or UT on the map" data-source="mapseats"></select></label>
      <label>Spotlight a party <select class="dash-select" data-draw="mapparty" aria-label="Spotlight a party" data-source="mapseats"></select></label>
    </div>
    <div class="ei-seg" role="group" aria-label="Highlight seats by winning margin" id="bands" hidden><span class="ei-k" style="align-self:center">Highlight:</span><button type="button" data-band="all" aria-pressed="true" id="b-all">All seats</button><button type="button" data-band="u2" aria-pressed="false" id="b-u2">Under 2%</button><button type="button" data-band="u5" aria-pressed="false" id="b-u5">Under 5%</button><button type="button" data-band="b510" aria-pressed="false" id="b-510">5–10%</button><button type="button" data-band="b1020" aria-pressed="false" id="b-1020">10–20%</button><button type="button" data-band="o20" aria-pressed="false" id="b-o20">20% and over</button></div>
    <div class="ei-mapgrid">
      <section class="ei-card" id="map-card"><div class="ei-zoom" role="group" aria-label="Map zoom"><button type="button" data-zoom="in" aria-label="Zoom in" id="z-in">+</button><button type="button" data-zoom="out" aria-label="Zoom out" id="z-out">−</button><button type="button" data-zoom="reset" id="z-reset">Reset</button></div><div data-source="mapseats shapes people"><div class="ei-map" data-draw="map"></div><div class="ei-key" data-draw="mapkey"></div></div><p class="ei-note">Boundaries are approximate. Assam and Jammu and Kashmir use their redrawn 2024 seats. Not a legal depiction of borders.</p></section>
      <section class="ei-card" id="map-seat"><h3 class="ei-h2" data-draw="ms_name" data-source="mapseat" data-field="name" data-row="0">—</h3>
        <dl class="ei-dl">
          <dt>Winner</dt><dd data-draw="ms" data-source="mapseat" data-field="winner" data-row="0">—</dd>
          <dt>Runner-up</dt><dd data-draw="ms" data-source="mapseat" data-field="runner" data-row="0">—</dd>
          <dt>Margin</dt><dd data-draw="ms" data-source="mapseat" data-field="margin" data-row="0">—</dd>
          <dt>Margin share</dt><dd data-draw="ms" data-source="mapseat" data-field="margin_pct" data-row="0">—</dd>
          <dt>Turnout</dt><dd data-draw="ms" data-source="mapseat" data-field="turnout" data-row="0">—</dd>
          <dt>Electors</dt><dd data-draw="ms" data-source="mapseat" data-field="electors" data-row="0">—</dd>
          <dt>Winner’s assets</dt><dd data-draw="ms" data-source="mapseat" data-field="assets" data-row="0">—</dd>
          <dt>Winner’s pending cases</dt><dd data-draw="ms" data-source="mapseat" data-field="cases" data-row="0">—</dd>
        </dl>
        <p class="ei-note">Choose a seat on the map to see it here. Zoom with the mouse wheel, a pinch or the + and − buttons, and drag to move around.</p>
        <button class="ei-btn" type="button" id="seat-open">See all candidates</button>
      </section>
    </div>
  </section>

  <section class="ei-page" id="results" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="hero">The count, seat by seat</h2>
{lead}    </div>
{kpis}
{charts}
{table}
{across}  </section>

  <section class="ei-page" id="people" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="people-h">Winners and runners-up, Lok Sabha 2024</h2>
    <p class="ei-lead">Declared figures come from the candidate’s own sworn affidavit on ECI’s portal. An amount is shown only when the same figure was read in two places in the document. <b data-draw="pstat" data-source="pstats" data-field="read" data-row="0">—</b> of <b data-draw="pstat" data-source="pstats" data-field="total" data-row="0">—</b> people have a confirmed asset figure, and <b data-draw="pstat" data-source="pstats" data-field="cases" data-row="0">—</b> have a case count read from the affidavit, of whom <b data-draw="pstat" data-source="pstats" data-field="with_cases" data-row="0">—</b> declare at least one pending criminal case. Pending cases are charges or complaints not yet decided, not findings of guilt. Convictions are as the candidate declared them and can include small fines or cases under appeal. A blank means it could not be read, never that it is zero; about half the affidavits are handwritten or in a regional language. Posts and activities come from winners’ own profiles on Parliament’s site. The web search has covered mainly winners whose profile lists a business, and only outlets open to the search tool. A blank report is not a finding of no links.</p></div>
    <div class="ei-filters"><label>State or UT <select class="dash-select" data-draw="pstate" aria-label="State or UT for people" data-source="people"></select></label>
      <label>Result <select class="dash-select" id="presult" aria-label="Result"><option value="">Both</option><option>Won</option><option>Runner-up</option></select></label>
      <label>Search <input class="ei-input" id="psearch" type="search" placeholder="Name, seat or party"></label>
      <span class="ei-k"><span data-draw="pshown">—</span> people match</span></div>
    <section class="ei-card" id="people-table"><div class="ei-scroll"><table class="ei-table" data-source="people" data-row-key="id"><thead><tr>
      <th data-field="candidate"><button class="ei-psort" type="button" data-sort="candidate">Name <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="candidate">—</span></button></th><th data-field="constituency"><button class="ei-psort" type="button" data-sort="constituency">Seat <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="constituency">—</span></button></th><th data-field="party"><button class="ei-psort" type="button" data-sort="party">Party <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="party">—</span></button></th><th data-field="result">Result</th><th class="ei-n" data-field="age"><button class="ei-psort" type="button" data-sort="age">Age <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="age">—</span></button></th><th class="ei-n" data-field="vote_share"><button class="ei-psort" type="button" data-sort="vote_share">Vote share % <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="vote_share">—</span></button></th><th class="ei-n" data-field="assets"><button class="ei-psort" type="button" data-sort="assets">Own assets, ₹ <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="assets">—</span></button></th><th class="ei-n" data-field="liabilities"><button class="ei-psort" type="button" data-sort="liabilities">Own liabilities, ₹ <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="liabilities">—</span></button></th><th class="ei-n" data-field="spouse_assets"><button class="ei-psort" type="button" data-sort="spouse_assets">Spouse’s assets, ₹ <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="spouse_assets">—</span></button></th><th class="ei-n" data-field="cases_pending"><button class="ei-psort" type="button" data-sort="cases_pending">Pending criminal cases <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="cases_pending">—</span></button></th><th class="ei-n" data-field="cases_convicted"><button class="ei-psort" type="button" data-sort="cases_convicted">Convictions <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="cases_convicted">—</span></button></th><th data-field="profession">Profession (Parliament)</th><th class="ei-n" data-field="posts_now"><button class="ei-psort" type="button" data-sort="posts_now">Current posts <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="posts_now">—</span></button></th><th data-field="posts_list">Which posts</th><th data-field="activities">Organisations and social activity (own words)</th><th data-field="contracts">Declared government contracts</th><th data-field="reports">Cited reports</th><th data-field="web_search">Web search</th><th data-field="affidavit">Affidavit</th>
    </tr></thead><tbody data-draw="pbody"></tbody></table></div><p><button class="ei-btn" type="button" id="pmore">Show 50 more</button></p></section>
    <p class="ei-foot">Relatives are not named. Tenders are not matched by name, because a shared name can attach a contract to the wrong person.</p>
  </section>

  <section class="ei-page" id="booths" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="booths-h">Delhi 2025, booth by booth</h2>
    <p class="ei-lead"><b data-draw="bstat" data-source="bstats" data-field="booths" data-row="0">—</b> polling stations read from Form 20 in <b data-draw="bstat" data-source="bstats" data-field="seats" data-row="0">—</b> of 70 seats. The booth-level lead matched the seat’s winner in <b data-draw="bstat" data-source="bstats" data-field="match" data-row="0">—</b> of those booths.</p></div>
    <div class="ei-filters"><label>Seat <select class="dash-select" data-draw="bseat" aria-label="Seat" data-source="boothseats"></select></label></div>
    <div class="ei-two">
      <section class="ei-card" id="booth-dots"><h3 class="ei-h2">How close was it, booth by booth?</h3><p class="ei-note">Who led more polling stations, how many of those were close, and how few voters switching sides would have flipped the close ones. Choose the gap that counts as “close” above the near-miss table.</p><div class="ei-chart" data-draw="bdots" data-source="boothgaps"></div></section>
      <section class="ei-card" id="booth-sum"><h3 class="ei-h2">All 70 seats</h3><p class="ei-note">Share of read booths led by the party that won the seat. Seats whose scans failed the checks are left out.</p><div class="ei-scroll" style="max-height:420px;overflow-y:auto"><table class="ei-table" data-source="boothseats" data-row-key="no"><thead><tr><th data-field="seat">Seat</th><th data-field="winner">Winner</th><th class="ei-n" data-field="booths_read">Booths read</th><th class="ei-n" data-field="booths_won">Led by winner</th><th class="ei-n" data-field="coverage">Votes covered %</th></tr></thead><tbody data-draw="bsum"></tbody></table></div></section>
    </div>
    <section class="ei-card" id="booth-grid"><h3 class="ei-h2">Booth grid</h3><p class="ei-note">Every polling station in the seat as one square, in booth-number order (left to right, row by row), so neighbouring squares are usually neighbouring areas. Colour shows who led; stronger colour means a bigger lead. Squares with a yellow border are close booths. This is not a map: squares are not placed by location.</p><div class="ei-chart" data-draw="bgrid" data-source="boothgaps"></div></section>
    <section class="ei-card" id="booth-near"><h3 class="ei-h2">Near-miss booths</h3><p class="ei-note">Booths where the seat’s two main parties finished within the chosen gap of each other, closest first. “Votes to flip” is how many voters switching sides would have reversed the booth.</p>
      <div class="ei-seg" role="group" aria-label="Near-miss threshold" style="margin-bottom:10px"><span class="ei-k" style="align-self:center">Near miss means within:</span><button type="button" data-near="2" aria-pressed="false" id="n-2">2 points</button><button type="button" data-near="5" aria-pressed="true" id="n-5">5 points</button><button type="button" data-near="10" aria-pressed="false" id="n-10">10 points</button></div>
      <div class="ei-scroll" style="max-height:360px;overflow-y:auto"><table class="ei-table" data-source="boothgaps" data-row-key="id"><thead><tr><th data-field="booth">Booth</th><th data-field="ahead">Narrowly ahead</th><th class="ei-n" data-field="w_votes" data-draw="bnearhead">—</th><th class="ei-n" data-field="u_votes" data-draw="bnearhead2">—</th><th class="ei-n" data-field="margin_votes">Gap (votes)</th><th class="ei-n" data-field="margin_pts">Gap (points)</th><th class="ei-n" data-field="flip">Votes to flip</th><th class="ei-n" data-field="valid">Valid votes</th></tr></thead><tbody data-draw="bnear"></tbody></table></div></section>
    <section class="ei-card" id="booth-table"><h3 class="ei-h2">Booths</h3><p class="ei-note">A booth named “row” came from a scan where its number could not be tied safely to the sheet.</p><div class="ei-scroll"><table class="ei-table" data-source="boothview" data-row-key="id"><thead><tr><th data-field="booth">Booth</th><th data-field="lead">Leading</th><th class="ei-n" data-field="lead_votes">Votes</th><th class="ei-n" data-field="lead_share">Share %</th><th data-field="second">Second</th><th class="ei-n" data-field="second_votes">Votes</th><th class="ei-n" data-field="valid">Valid votes</th><th data-field="source">Read from</th></tr></thead><tbody data-draw="bbody"></tbody></table></div><p><button class="ei-btn" type="button" id="bmore">Show 50 more</button></p></section>
    <p class="ei-foot">A vote is secret. Booth figures say how a polling station voted in total and cannot show how any person voted.</p>
  </section>

  <section class="ei-page" id="sources" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="sources-h">Where the numbers come from</h2></div>
    <section class="ei-card ei-src" id="method">
      <p><b>Results.</b> <a href="https://www.eci.gov.in/statistical-reports">ECI statistical reports</a>, prepared by ECI for academic and research purposes from Index Card data. The statutory forms held by Returning Officers are final.</p>
      <p>Vote share excludes NOTA. Seats won unopposed (Surat in 2024 and ten in Arunachal Pradesh in 2024) count as seats, but not in turnout, margins, NOTA or deposits. A deposit is lost at one-sixth of valid votes or less, unless the candidate won. Parties are counted singly, not as alliances. Two Maharashtra parties share the abbreviation BTJSP. West Bengal 2026 includes AC 144 (Falta). Bye-elections are grouped by year.</p>
      <p><b>Booths.</b> Form 20 result sheets for the Delhi Assembly election of 2025, from the <a href="https://www.ceodelhi.gov.in/PSWiseVotersAss2025.aspx">Chief Electoral Officer, Delhi</a>. Most sheets are scans and were read by software. A row is kept only if its votes fit its printed total, and a seat only if its party shares agree with ECI’s within 1.5 points. Booths where a main party had fewer than ten votes are often missing from scanned seats. Independents are not shown separately.</p>
      <p><b>People.</b> Affidavits on <a href="https://affidavit.eci.gov.in/">ECI’s affidavit portal</a>. Figures are self-declared and have not been audited. Net worth is the candidate’s own movable plus immovable assets, shown only when the same amount appears twice in the affidavit; liabilities are shown separately. Criminal case counts are read from the affidavit’s summary (items 5 and 6 of Part B). Handwritten and regional-language affidavits often cannot be read by software and are left blank. Home addresses, PAN numbers and relatives’ names are not kept.</p>
      <p><b>Posts and organisations.</b> Member profiles on <a href="https://sansad.in/ls/members">Digital Sansad</a>. Current posts are those Parliament lists with no end date. Wayanad is blank because Parliament now lists the by-election winner.</p>
      <p><b>Parliament.</b> Current members of both Houses from the member lists on <a href="https://sansad.in/ls/members">Digital Sansad (Lok Sabha)</a> and <a href="https://sansad.in/rs/members">Digital Sansad (Rajya Sabha)</a>, with vacancies counted against 543 and 245 seats. Party names follow Parliament’s lists, with one spelling per party across both Houses. Recorded votes are divisions only: most bills pass by voice vote, which records no names. Each division is read from the House’s own printed debate, linked beside it, and kept only when the names add up to the printed Ayes and Noes (or to the count printed at the head of each list, where the Chair’s count was later corrected or was read out in Hindi). So far these are Rajya Sabha divisions from 2000 to 2025 and the Lok Sabha’s Waqf Bill divisions of April 2025; more Lok Sabha days will follow. For the Lok Sabha, a member’s party comes from the member list of that Lok Sabha. The chart shows the members who voted that day, former members included; seats left over did not vote. Party is each member’s party now, as listed on Digital Sansad, which keeps no party history: a member who has since changed party appears under the new party. A few printed names are not yet matched to a member and are shown as Unknown. The ruling party is drawn on the right, from a short list of party sides kept with the data. The line on each chart is the votes needed: a simple majority of members present and voting, or for a Constitution amendment the larger of a majority of the full House and two-thirds of those present and voting.</p>
      <p><b>Map.</b> <a href="https://github.com/shijithpk/2024_maps_supplement">2024 maps supplement</a> (public domain), based on <a href="https://github.com/datameet/maps">DataMeet</a>, simplified.</p>
    </section>
  </section>
</div>
<script>
{js}
const $$ = (q) => document.querySelectorAll(q);
const PAGES = ['home', 'map', 'results', 'people', 'booths', 'sources'];
function go(p, quiet) {{
  if (!PAGES.includes(p)) p = 'home';
  $$('.ei-page').forEach((s) => {{ s.hidden = s.id !== p; }});
  $$('#filters').forEach((f) => {{ f.hidden = !(f.dataset.for || '').split(' ').includes(p); }});
  $$('.ei-nav button').forEach((b) => {{ if (b.dataset.go === p) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current'); }});
  if (!quiet) {{ dash.setLink(p); document.querySelectorAll('#title').forEach((h) => h.scrollIntoView({{block: 'start'}})); }}
}}
$$('[data-go]').forEach((b) => b.addEventListener('click', () => go(b.dataset.go)));
dash.draw('qcount', (el) => {{ el.textContent = `${{(window.EI_Q || 0) + 1}} / {len(QUOTES)}`; }});
// quote card: one quote at a time; the script only switches classes, styles and aria (the quotes are in the HTML)
$$('#quotes').forEach((card) => {{
  const items = [...card.querySelectorAll('.ei-qlist li')], bar = card.querySelector('.ei-qbar i'), pb = card.querySelector('#quotes-pause');
  if (!items.length) return;
  const D = 9000, still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let k = Math.floor(Math.random() * items.length), t = 0, paused = still, over = false;
  const show = (n) => {{ items[k].classList.remove('on'); k = (n + items.length) % items.length; items[k].classList.add('on'); t = 0; if (bar) bar.style.transform = 'scaleX(0)'; window.EI_Q = k; dash.draw('qcount'); }};
  const setPause = (p) => {{ paused = p; card.classList.toggle('paused', p); if (pb) {{ pb.setAttribute('aria-pressed', String(p)); pb.setAttribute('aria-label', p ? 'Play quotes' : 'Pause quotes'); pb.querySelectorAll('[data-i]').forEach((s) => {{ s.hidden = s.dataset.i !== (p ? 'play' : 'pause'); }}); }} }};
  items.forEach((li) => li.classList.remove('on')); show(k); setPause(paused);
  card.querySelectorAll('[data-q]').forEach((b) => b.addEventListener('click', () => show(k + Number(b.dataset.q))));
  if (pb) pb.addEventListener('click', () => setPause(!paused));
  card.addEventListener('pointerenter', () => {{ over = true; }}); card.addEventListener('pointerleave', () => {{ over = false; }});
  card.addEventListener('keydown', (e) => {{ if (e.key === 'ArrowRight') show(k + 1); else if (e.key === 'ArrowLeft') show(k - 1); }});
  setInterval(() => {{ if (paused || over || document.hidden) return; t += 100; if (bar) bar.style.transform = `scaleX(${{Math.min(1, t / D)}})`; if (t >= D) show(k + 1); }}, 100);
}});
{PARL_JS}
go((location.hash || '').slice(1), true);
window.addEventListener('hashchange', () => {{ const h = location.hash.slice(1); if (PAGES.includes(h)) go(h, true); }});

dash.calc('mapseats', {{inputs: ['seats'], title: 'Lok Sabha seats for the map', description: 'One row per Lok Sabha 2024 seat.', fn: (seats) => seats.filter((s) => s.election === 'LS2024').map((s) => ({{id: s.id, name: s.constituency, state: s.state, party: s.party, winner: s.winner, runner_up: s.runner_up, runner_up_party: s.runner_up_party,
  margin: s.margin ? Number(s.margin) : null, margin_pct: s.margin_pct ? Number(s.margin_pct) : null, turnout: s.turnout_pct ? Number(s.turnout_pct) : null, electors: Number(s.electors)}}))}});
dash.calc('mapseat', {{inputs: ['mapseats', 'people'], title: 'Chosen seat', description: 'The seat chosen on the map.', fn: (mapseats, people) => {{
  const p = dash.params(), M = mapseats || [], s = M.find((x) => x.id === p.mapseat) || M.find((x) => x.name === 'Varanasi') || M[0]; if (!s) return [];
  const a = people.find((x) => x.seat === s.id && x.result === 'Won');
  return [{{id: s.id, name: s.name + ', ' + s.state, winner: s.winner + ' (' + s.party + ')', runner: s.runner_up ? s.runner_up + ' (' + s.runner_up_party + ')' : 'Unopposed', margin: s.margin, margin_pct: s.margin_pct, turnout: s.turnout, electors: s.electors, assets: a && a.assets ? Number(a.assets) : null, cases: a && a.cases_pending !== null && a.cases_pending !== '' ? Number(a.cases_pending) : null}}];
}}}});
dash.calc('pstats', {{inputs: ['people'], title: 'Affidavit coverage', description: 'People with a confirmed asset figure.', fn: (people) => [{{total: people.length, read: people.filter((p) => p.assets !== null && p.assets !== '').length, cases: people.filter((p) => p.cases_pending !== null && p.cases_pending !== '').length, with_cases: people.filter((p) => Number(p.cases_pending) > 0).length}}]}});
dash.calc('boothview', {{inputs: ['booths'], title: 'Booths in this seat', description: 'Booths of the chosen Delhi seat.', fn: (booths) => {{ const p = dash.params(), n = String(p.boothseat || '50'); return booths.filter((b) => b.no === n).map((b) => ({{...b, valid: Number(b.valid), lead_votes: Number(b.lead_votes), second_votes: Number(b.second_votes), lead_share: Number(b.lead_share), AAAP: b.AAAP === null || b.AAAP === '' ? null : Number(b.AAAP), BJP: b.BJP === null || b.BJP === '' ? null : Number(b.BJP)}})); }}}});
dash.calc('bstats', {{inputs: ['boothseats'], title: 'Booth coverage', description: 'Booths read and how often the booth leader won the seat.', fn: (boothseats) => {{ const S = boothseats.filter((s) => s.included === 'yes'), b = S.reduce((a, s) => a + Number(s.booths_read), 0); return [{{booths: b, seats: S.length, match: b ? 100 * S.reduce((a, s) => a + Number(s.booths_won), 0) / b : null}}]; }}}});

const inr = (v) => v === null || v === undefined ? '—' : v >= 1e7 ? '₹' + (v / 1e7).toFixed(2) + ' crore' : v >= 1e5 ? '₹' + (v / 1e5).toFixed(2) + ' lakh' : '₹' + d3.format(',')(v);
const one = (id) => (el, fmt) => {{ const d = dash.data(id), v = d.status === 'ok' && d.data && d.data[0] ? d.data[0][el.dataset.field] : null; el.textContent = v === null || v === undefined ? '—' : (fmt[el.dataset.field] || String)(v); }};
const MF = {{cases: (v) => String(v), margin: d3.format(','), margin_pct: (v) => v.toFixed(2) + '%', turnout: (v) => v.toFixed(2) + '%', electors: d3.format(','), assets: inr}};
dash.draw('ms', (el) => one('mapseat')(el, MF)); dash.draw('ms_name', (el) => one('mapseat')(el, {{}}));
dash.draw('pstat', (el) => one('pstats')(el, {{total: d3.format(','), read: d3.format(','), cases: d3.format(','), with_cases: d3.format(',')}}));
dash.draw('bstat', (el) => one('bstats')(el, {{booths: d3.format(','), match: pct1}}));

let metric = 'party', spot = '', mstate = '';
const PC = {{BJP: '#d95926', INC: '#3987e5', SP: '#199e70'}}, GREY = '#5d6d8c', NODATA = '#24324c';
const RAMP = ['#17304f', '#1f4f7f', '#2b74b0', '#5b9fd6', '#a9d2f5'], AMB = ['#3a2c12', '#6b4d14', '#a07119', '#d69a2a', '#ffd27a'];
const MARG = ['#ff6b5e', '#c4544f', '#6d788c', '#3566a8', '#1f3d6b'];
const BINS = {{margin: [2, 5, 10, 20], turnout: [55, 62, 70, 78], assets: [1e7, 5e7, 1e8, 5e8], cases: [1, 2, 5, 10]}};
const LAB = {{margin: ['Under 2% (very close)', '2–5% (close)', '5–10%', '10–20%', '20% and over (safe)'], turnout: ['Under 55%', '55–62%', '62–70%', '70–78%', '78% and over'], assets: ['Under ₹1 crore', '₹1–5 crore', '₹5–10 crore', '₹10–50 crore', '₹50 crore and over'], cases: ['None', '1', '2–4', '5–9', '10 or more']}};
const RED = ['#203048', '#5a2c3c', '#8f3446', '#c8464f', '#ff7a6b'];
const ramp = (m) => m === 'assets' ? AMB : m === 'cases' ? RED : m === 'margin' ? MARG : RAMP;
const BANDS = {{all: [-1, 1e9], u2: [0, 2], u5: [0, 5], b510: [5, 10], b1020: [10, 20], o20: [20, 1e9]}};
let band = 'all';
const inBand = (s) => s.margin_pct !== null && s.margin_pct >= BANDS[band][0] && s.margin_pct < BANDS[band][1];
function assetsMap() {{ const d = dash.data('people'); return new Map((d.status === 'ok' ? d.data : []).filter((p) => p.result === 'Won' && p.assets).map((p) => [p.seat, Number(p.assets)])); }}
function casesMap() {{ const d = dash.data('people'); return new Map((d.status === 'ok' ? d.data : []).filter((p) => p.result === 'Won' && p.cases_pending !== null && p.cases_pending !== '').map((p) => [p.seat, Number(p.cases_pending)])); }}
let CM = new Map();
function fillOf(s, A) {{
  if (spot) return s.party === spot ? '#ffd27a' : NODATA;
  if (metric === 'margin' && band !== 'all' && !inBand(s)) return NODATA;
  if (metric === 'party') return PC[s.party] || GREY;
  const v = metric === 'margin' ? s.margin_pct : metric === 'turnout' ? s.turnout : metric === 'cases' ? CM.get(s.id) : A.get(s.id);
  return v === null || v === undefined ? NODATA : ramp(metric)[BINS[metric].filter((b) => v >= b).length];
}}
$$('[data-band]').forEach((b) => b.addEventListener('click', () => {{ band = b.dataset.band; $$('[data-band]').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); dash.draw('map'); dash.draw('mapkey'); }}));
$$('[data-metric]').forEach((b) => b.addEventListener('click', () => {{ metric = b.dataset.metric; spot = ''; band = 'all'; $$('[data-band]').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.band === 'all'))); $$('#bands').forEach((g) => {{ g.hidden = metric !== 'margin'; }}); $$('[data-metric]').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); ['map', 'mapkey', 'mapparty'].forEach((n) => dash.draw(n)); }}));
dash.draw('mapstate', (sel) => {{ const d = dash.data('mapseats'), st = [...new Set((d.status === 'ok' ? d.data || [] : []).map((s) => s.state))].sort(); sel.replaceChildren(new Option('All India', ''), ...st.map((s) => new Option(s))); sel.value = mstate; sel.onchange = () => {{ mstate = sel.value; dash.draw('map'); }}; }});
dash.draw('mapparty', (sel) => {{ const d = dash.data('mapseats'), c = d3.rollups(d.status === 'ok' ? d.data || [] : [], (v) => v.length, (s) => s.party).sort((a, b) => b[1] - a[1]); sel.replaceChildren(new Option('None', ''), ...c.map(([p, n]) => new Option(p + ' (' + n + ')', p))); sel.value = spot; sel.onchange = () => {{ spot = sel.value; dash.draw('map'); dash.draw('mapkey'); }}; }});
dash.draw('mapkey', (el) => {{
  const items = spot ? [['#ffd27a', spot], [NODATA, 'Other parties']] : metric === 'party' ? [...Object.entries(PC).map(([k, v]) => [v, k]), [GREY, 'Other parties']] : [...LAB[metric].map((l, i) => [ramp(metric)[i], l]), [NODATA, metric === 'assets' || metric === 'cases' ? 'Not read' : 'Unopposed']];
  el.replaceChildren(...items.map(([c, l]) => {{ const s = document.createElement('span'), i = document.createElement('i'); i.style.background = c; s.append(i, l); return s; }}));
  if (metric === 'margin' && band !== 'all') {{
    const d = dash.data('mapseats'), n = (d.status === 'ok' ? d.data || [] : []).filter((s) => (!mstate || s.state === mstate) && inBand(s)).length;
    const b = document.createElement('b'); b.style.color = '#ffd27a'; b.textContent = n + ' seats highlighted' + (mstate ? ' in ' + mstate : ''); el.append(b);
  }}
}});
let SH = null, ZOOM = {{key: null, t: d3.zoomIdentity}};
$$('[data-zoom]').forEach((b) => b.addEventListener('click', () => {{
  if (!ZOOM.svg || !ZOOM.b) return;
  const z = b.dataset.zoom, s = ZOOM.svg.transition().duration(matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 250);
  if (z === 'reset') s.call(ZOOM.b.transform, d3.zoomIdentity); else s.call(ZOOM.b.scaleBy, z === 'in' ? 1.8 : 1 / 1.8);
}}));
dash.draw('map', (el) => {{
  const d = dash.data('mapseats'), g = dash.data('shapes'); if (problem(el, d) || problem(el, g)) return;
  const A = assetsMap(), S = new Map(d.data.map((s) => [s.id, s])); CM = casesMap();
  if (!SH || SH.n !== g.data.length) {{ SH = {{n: g.data.length, m: g.data.map((r) => ({{id: r.id, rings: (typeof r.rings === 'string' ? JSON.parse(r.rings) : r.rings)}}))}}; }}
  const kx = Math.cos(23 * Math.PI / 180), W = el.clientWidth;
  const shown = SH.m.filter((f) => S.has(f.id) && (!mstate || S.get(f.id).state === mstate));
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; shown.forEach((f) => f.rings.forEach((r) => r.forEach(([x, y]) => {{ if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }})));
  const H = Math.min(760, Math.max(380, W * 1.06)), k = Math.min((W - 12) / ((x1 - x0) * kx), (H - 12) / (y1 - y0)), ox = (W - (x1 - x0) * kx * k) / 2, oy = (H - (y1 - y0) * k) / 2;
  const path = (f) => f.rings.map((r) => 'M' + r.map(([x, y]) => ((x - x0) * kx * k + ox).toFixed(1) + ',' + ((y1 - y) * k + oy).toFixed(1)).join('L') + 'Z').join('');
  el.replaceChildren();
  const svg = d3.select(el).append('svg').attr('height', H).attr('viewBox', `0 0 ${{W}} ${{H}}`).attr('role', 'img').attr('aria-label', 'Map of Lok Sabha 2024 seats'), tip = tipFor(el), picked = P().mapseat;
  const layer = svg.append('g');
  layer.selectAll('path').data(shown).join('path').attr('class', (f) => 's' + (f.id === picked ? ' on' : '')).attr('d', path).style('fill', (f) => fillOf(S.get(f.id), A))
    .on('pointermove', (ev, f) => {{ const s = S.get(f.id); tip.show(ev, `${{s.name}}, ${{s.state}}\\n${{s.winner}} (${{s.party}})\\nMargin ${{s.margin_pct === null ? 'unopposed' : s.margin_pct.toFixed(2) + '%'}}\\nTurnout ${{s.turnout === null ? '—' : s.turnout.toFixed(1) + '%'}}\\nAssets ${{inr(A.get(f.id))}}\\nPending cases ${{CM.has(f.id) ? CM.get(f.id) : 'not read'}}`); }})
    .on('pointerleave', () => tip.hide()).on('click', (ev, f) => dash.setParams({{mapseat: f.id}}));
  // zoom and pan: wheel or pinch to zoom, drag to move; kept while the same state and width are shown
  const zkey = mstate + '|' + W;
  if (ZOOM.key !== zkey) ZOOM = {{key: zkey, t: d3.zoomIdentity}};
  ZOOM.b = d3.zoom().scaleExtent([1, 40]).translateExtent([[-W * 0.1, -H * 0.1], [W * 1.1, H * 1.1]])
    .on('zoom', (ev) => {{ layer.attr('transform', ev.transform); ZOOM.t = ev.transform; tip.hide(); }});
  ZOOM.svg = svg;
  svg.call(ZOOM.b).on('dblclick.zoom', null);
  svg.call(ZOOM.b.transform, ZOOM.t);
}});
$$('#seat-open').forEach((b) => b.addEventListener('click', () => {{ const d = dash.data('mapseat'), id = d.data && d.data[0] ? d.data[0].id : ''; dash.setParams({{election: 'LS2024', state: '', seat: id}}); go('results'); setTimeout(() => $$('#seat-detail').forEach((e) => e.scrollIntoView({{block: 'start'}})), 60); }}));

const link = (td, u, l) => {{ if (u && /^https:\/\//.test(u)) {{ const a = document.createElement('a'); a.href = u; a.target = '_blank'; a.rel = 'noopener'; a.textContent = l; td.append(' ', a); }} }};
let pq = '', pr = '', ps = '', plim = 50, pk = 'candidate', pasc = true;
const people = () => {{ const d = dash.data('people'); return (d.status === 'ok' ? d.data : []).filter((x) => (!pr || x.result === pr) && (!ps || x.state === ps) && (!pq || [x.candidate, x.constituency, x.party].some((v) => String(v || '').toLowerCase().includes(pq)))); }};
const pre = () => {{ dash.draw('pbody'); dash.draw('pshown'); dash.draw('parrow'); }};
$$('#psearch').forEach((i) => i.addEventListener('input', () => {{ pq = i.value.trim().toLowerCase(); plim = 50; pre(); }}));
$$('#presult').forEach((i) => i.addEventListener('change', () => {{ pr = i.value; plim = 50; pre(); }}));
$$('#pmore').forEach((b) => b.addEventListener('click', () => {{ plim += 50; pre(); }}));
$$('.ei-psort').forEach((b) => {{ b.classList.add('ei-sort'); b.addEventListener('click', () => {{ pasc = pk === b.dataset.sort ? !pasc : true; pk = b.dataset.sort; pre(); }}); }});
dash.draw('pstate', (sel) => {{ const d = dash.data('people'), st = [...new Set((d.status === 'ok' ? d.data : []).map((s) => s.state))].sort(); sel.replaceChildren(new Option('All states', ''), ...st.map((s) => new Option(s))); sel.value = ps; sel.onchange = () => {{ ps = sel.value; plim = 50; pre(); }}; }});
dash.draw('pshown', (el) => {{ el.textContent = c0(people().length); }});
dash.draw('parrow', (el) => {{ const on = el.dataset.col === pk; el.textContent = on ? (pasc ? '▲' : '▼') : '↕'; el.style.opacity = on ? 1 : 0.4; const th = el.closest('th'); if (th) th.setAttribute('aria-sort', on ? (pasc ? 'ascending' : 'descending') : 'none'); }});
dash.draw('pbody', (tb) => {{
  const NK = ['age', 'vote_share', 'assets', 'liabilities', 'spouse_assets', 'posts_now', 'cases_pending', 'cases_convicted'], val = (x) => x[pk] === null || x[pk] === '' ? null : NK.includes(pk) ? Number(x[pk]) : x[pk];
  const rows = people().sort((a, b) => {{ const x = val(a), y = val(b); if (x === null) return y === null ? 0 : 1; if (y === null) return -1; return (typeof x === 'number' ? x - y : String(x).localeCompare(String(y))) * (pasc ? 1 : -1); }}).slice(0, plim);
  const m = (v) => v === null || v === '' || v === undefined ? null : inr(Number(v));
  tb.replaceChildren(...rows.map((x) => {{ const tr = document.createElement('tr'); tr.dataset.key = x.id; cell(tr, x.candidate); cell(tr, x.constituency); cell(tr, x.party); cell(tr, x.result); cell(tr, x.age, 1); cell(tr, x.vote_share, 1); cell(tr, m(x.assets), 1); cell(tr, m(x.liabilities), 1); cell(tr, m(x.spouse_assets), 1); cell(tr, x.cases_pending, 1); cell(tr, x.cases_convicted, 1); cell(tr, x.profession); cell(tr, x.posts_now, 1); cell(tr, x.posts_list); tr.lastChild.className = 'ei-wrap ei-wide'; cell(tr, x.activities); tr.lastChild.className = 'ei-wrap ei-wide'; cell(tr, x.contracts); tr.lastChild.className = 'ei-wrap'; cell(tr, x.reports); tr.lastChild.className = 'ei-wrap ei-wide'; link(tr.lastChild, x.report_url, 'Source'); cell(tr, x.web_search); link(tr.firstChild, x.profile_url, 'Profile'); cell(tr, x.affidavit); return tr; }}));
}});

const NM = (p) => p === 'AAAP' ? 'AAP' : p;
const COL = {{BJP: '#d95926', AAAP: '#9085e9', INC: '#3987e5'}}, col = (p) => COL[p] || '#7386a8';
dash.calc('boothgaps', {{inputs: ['boothview', 'boothseats'], title: 'Booth leads and near misses', description: 'For each booth in the chosen seat: the gap between the seat winner and runner-up, and whether it is within the near-miss threshold.', fn: (boothview, boothseats) => {{
  const p = dash.params(), seat = boothseats.find((s) => s.no === String(p.boothseat || '50')); if (!seat) return [];
  const Wp = seat.winner, Up = seat.runner_up, T = Number(p.near || 5);
  const votes = (b, q) => q === b.lead ? b.lead_votes : q === b.second ? b.second_votes : (b[q] === undefined || b[q] === null ? 0 : Number(b[q]));
  return (boothview || []).filter((b) => b.valid).map((b) => {{
    const w = votes(b, Wp), u = votes(b, Up), gv = w - u, gap = 100 * gv / b.valid, other = b.lead !== Wp && b.lead !== Up;
    return {{id: b.id, booth: b.booth, winner: Wp, runner_up: Up, lead: b.lead, lead_share: b.lead_share, w_votes: w, u_votes: u, valid: b.valid,
      gap_votes: gv, gap, ahead: gv >= 0 ? NM(Wp) : NM(Up), margin_votes: Math.abs(gv), margin_pts: Math.round(Math.abs(gap) * 10) / 10,
      order: Number(b.order), flip: Math.floor(Math.abs(gv) / 2) + 1, other: other ? 1 : 0, near: !other && Math.abs(gap) < T ? 1 : 0}};
  }}).sort((a, b) => b.gap - a.gap);
}}}});
$$('[data-near]').forEach((b) => b.addEventListener('click', () => {{ $$('[data-near]').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); dash.setParams({{near: Number(b.dataset.near)}}); }}));
dash.draw('bnear', (tb) => {{
  const d = dash.data('boothgaps'), R = (d.status === 'ok' ? d.data || [] : []).filter((b) => b.near === 1).sort((a, b) => a.margin_votes - b.margin_votes);
  tb.replaceChildren(...R.map((b) => {{ const tr = document.createElement('tr'); tr.dataset.key = b.id; cell(tr, b.booth); const td = document.createElement('td'); const s = document.createElement('b'); s.style.color = col(b.gap >= 0 ? b.winner : b.runner_up); s.textContent = b.ahead; td.append(s); tr.append(td); cell(tr, c0(b.w_votes), 1); cell(tr, c0(b.u_votes), 1); cell(tr, c0(b.margin_votes), 1); cell(tr, b.margin_pts.toFixed(1), 1); cell(tr, c0(b.flip), 1); cell(tr, c0(b.valid), 1); return tr; }}));
  if (!R.length) {{ const tr = document.createElement('tr'), td = document.createElement('td'); td.colSpan = 8; td.textContent = 'No near-miss booths at this threshold.'; tr.append(td); tb.append(tr); }}
}});
dash.draw('bnearhead', (el) => {{ const d = dash.data('boothgaps'), R = d.status === 'ok' ? d.data || [] : []; el.textContent = R.length ? `${{NM(R[0].winner)}} votes` : 'Winner votes'; }});
dash.draw('bnearhead2', (el) => {{ const d = dash.data('boothgaps'), R = d.status === 'ok' ? d.data || [] : []; el.textContent = R.length ? `${{NM(R[0].runner_up)}} votes` : 'Runner-up votes'; }});
dash.draw('bgrid', (el) => {{
  const g = dash.data('boothgaps'); if (problem(el, g)) return; el.replaceChildren();
  const rows = [...(g.data || [])].sort((a, b) => a.order - b.order);
  if (!rows.length) {{ el.textContent = 'No booths were read for this seat.'; return; }}
  const Wp = rows[0].winner, Up = rows[0].runner_up, NT = Number(P().near || 5), W = el.clientWidth, tip = tipFor(el);
  const cs = Math.max(14, Math.min(30, Math.floor(Math.sqrt((W * 260) / rows.length)))), per = Math.max(1, Math.floor(W / cs)), H = Math.ceil(rows.length / per) * cs + 2;
  const strength = (b) => 0.3 + 0.7 * Math.min(1, Math.abs(b.gap) / 30);
  const svg = d3.select(el).insert('svg', '.ei-tip').attr('height', H).attr('viewBox', `0 0 ${{W}} ${{H}}`).attr('role', 'img').attr('aria-label', `Grid of ${{rows.length}} booths in booth order, coloured by who led`);
  const sq = svg.selectAll('g').data(rows).join('g').attr('transform', (b, i) => `translate(${{(i % per) * cs + 1}},${{Math.floor(i / per) * cs + 1}})`);
  sq.append('rect').attr('width', cs - 3).attr('height', cs - 3).attr('rx', 3)
    .style('fill', (b) => b.other ? col(b.lead) : col(b.gap >= 0 ? Wp : Up)).style('fill-opacity', (b) => b.other ? 0.6 : strength(b))
    .style('stroke', (b) => b.near ? '#ffd27a' : 'none').style('stroke-width', 2);
  sq.append('rect').attr('width', cs).attr('height', cs).style('fill', 'transparent')
    .on('pointermove', (ev, b) => tip.show(ev, `Booth ${{b.booth}}${{b.near ? ' · CLOSE' : ''}}\\nLed by ${{NM(b.lead)}} (${{b.lead_share.toFixed(1)}}%)\\n${{NM(Wp)}} ${{b.w_votes}} · ${{NM(Up)}} ${{b.u_votes}}\\nGap ${{b.margin_votes}} votes · ${{b.flip}} would flip it`)).on('pointerleave', () => tip.hide());
  const key = document.createElement('div'); key.className = 'ei-key';
  const chip = (c, op, border, label) => {{ const s = document.createElement('span'), i = document.createElement('i'); i.style.background = c; i.style.opacity = op; if (border) i.style.outline = '2px solid #ffd27a'; s.append(i, label); return s; }};
  key.append(chip(col(Wp), 1, false, `${{NM(Wp)}} big lead`), chip(col(Wp), 0.35, false, `${{NM(Wp)}} small lead`), chip(col(Up), 1, false, `${{NM(Up)}} big lead`), chip(col(Up), 0.35, false, `${{NM(Up)}} small lead`), chip('transparent', 1, true, `Close (within ${{NT}} points)`));
  el.insertBefore(key, el.querySelector('.ei-tip'));
}});
let blim = 50;
$$('#bmore').forEach((b) => b.addEventListener('click', () => {{ blim += 50; dash.draw('bbody'); }}));
dash.draw('bseat', (sel) => {{ const d = dash.data('boothseats'); sel.replaceChildren(...(d.status === 'ok' ? d.data : []).filter((s) => s.included === 'yes').map((s) => new Option(s.seat, s.no))); sel.value = String(P().boothseat || '50'); sel.onchange = () => {{ blim = 50; dash.setParams({{boothseat: sel.value}}); }}; }});
dash.draw('bsum', (tb) => {{ const d = dash.data('boothseats'); tb.replaceChildren(...(d.status === 'ok' ? d.data : []).map((s) => {{ const tr = document.createElement('tr'); tr.dataset.key = s.no; cell(tr, s.seat); cell(tr, s.winner); cell(tr, s.included === 'yes' ? s.booths_read : null, 1); cell(tr, s.booths_won, 1); cell(tr, s.coverage, 1); return tr; }})); }});
dash.draw('bbody', (tb) => {{ const d = dash.data('boothview'); tb.replaceChildren(...(d.status === 'ok' ? d.data || [] : []).slice(0, blim).map((b) => {{ const tr = document.createElement('tr'); tr.dataset.key = b.id; cell(tr, b.booth); cell(tr, b.lead); cell(tr, c0(b.lead_votes), 1); cell(tr, b.lead_share.toFixed(1), 1); cell(tr, b.second); cell(tr, c0(b.second_votes), 1); cell(tr, c0(b.valid), 1); cell(tr, b.source); return tr; }})); }});
dash.draw('bdots', (el) => {{
  const g = dash.data('boothgaps'); if (problem(el, g)) return; el.replaceChildren();
  const rows = (g.data || []).filter((b) => !b.other);
  if (!rows.length) {{ el.textContent = 'No booths were read for this seat.'; return; }}
  const Wp = rows[0].winner, Up = rows[0].runner_up, NT = Number(P().near || 5), f0 = d3.format(',');
  const wins = rows.filter((b) => b.gap_votes > 0), loss = rows.filter((b) => b.gap_votes < 0);
  const nearW = wins.filter((b) => b.near), nearU = loss.filter((b) => b.near), near = [...nearW, ...nearU];
  const flipW = d3.sum(nearW, (b) => b.flip), flipU = d3.sum(nearU, (b) => b.flip);
  const W = el.clientWidth, tip = tipFor(el);
  const add = (tag, cls, txt) => {{ const e = document.createElement(tag); if (cls) e.className = cls; if (txt !== undefined) e.textContent = txt; el.insertBefore(e, el.querySelector('.ei-tip')); return e; }};
  const tag = (p, t) => {{ const s = document.createElement('b'); s.style.color = col(p); s.textContent = t; return s; }};

  // 1. who led the booths: one split bar, the close ones marked inside each side
  add('h4', 'ei-k', '1. Booths led by each party').style.margin = '0 0 6px';
  const H1 = 64, sx = d3.scaleLinear([0, rows.length], [0, W]);
  const s1 = d3.select(el).insert('svg', '.ei-tip').attr('height', H1).attr('viewBox', `0 0 ${{W}} ${{H1}}`).attr('role', 'img').attr('aria-label', `${{NM(Wp)}} led ${{wins.length}} booths, ${{NM(Up)}} led ${{loss.length}}`);
  const segs = [[Wp, wins.length - nearW.length, 1, 'clear lead'], [Wp, nearW.length, 0.45, 'close'], [Up, nearU.length, 0.45, 'close'], [Up, loss.length - nearU.length, 1, 'clear lead']];
  let acc = 0;
  segs.forEach(([p, n, op, kind]) => {{
    if (!n) return;
    const x0 = sx(acc), w = sx(acc + n) - x0; acc += n;
    s1.append('rect').attr('x', x0).attr('y', 4).attr('width', Math.max(1, w - 2)).attr('height', 34).attr('rx', 4).style('fill', col(p)).style('opacity', op)
      .on('pointermove', (ev) => tip.show(ev, `${{NM(p)}}: ${{n}} booths with a ${{kind}}`)).on('pointerleave', () => tip.hide());
    if (op < 1) s1.append('rect').attr('x', x0).attr('y', 4).attr('width', Math.max(1, w - 2)).attr('height', 34).attr('rx', 4).style('fill', 'none').style('stroke', '#ffd27a').style('stroke-width', 2).style('stroke-dasharray', '4 3').style('pointer-events', 'none');
    if (w > 18) s1.append('text').attr('class', 'ei-strong').attr('x', x0 + w / 2).attr('y', 26).attr('text-anchor', 'middle').style('fill', '#fff').style('font-weight', 600).text(n);
  }});
  s1.append('text').attr('x', 0).attr('y', 56).text(`${{NM(Wp)}} (won the seat): ${{wins.length}} booths`);
  s1.append('text').attr('x', W).attr('y', 56).attr('text-anchor', 'end').text(`${{NM(Up)}}: ${{loss.length}} booths`);
  const key = add('p', 'ei-note');
  key.append('Solid = clear lead · faded with a dashed yellow edge = close (within ' + NT + ' points). Booths read: ' + rows.length + '.');

  // 2. how few votes would have switched them
  const big = add('p', 'ei-lead'); big.style.margin = '14px 0 4px';
  if (!near.length) {{ big.textContent = `No booth was within ${{NT}} points. Try a wider gap above the table.`; return; }}
  big.append(document.createTextNode('Just '), tag(Wp, f0(flipW) + ' voters'), document.createTextNode(` switching would have handed ${{nearW.length}} of ${{NM(Wp)}}’s booths to ${{NM(Up)}}, and `), tag(Up, f0(flipU) + ' voters'), document.createTextNode(` the other way would have handed ${{nearU.length}} of ${{NM(Up)}}’s booths to ${{NM(Wp)}}.`));
  add('h4', 'ei-k', '2. Votes needed to flip each close booth (smallest first)').style.margin = '10px 0 6px';
  const list = [...near].sort((a, b) => a.flip - b.flip || a.margin_votes - b.margin_votes), show = list.slice(0, 15);
  const RH = 24, LW = Math.min(150, W * 0.32), H2 = show.length * RH + 4, mx = d3.max(show, (b) => b.flip);
  const s2 = d3.select(el).insert('svg', '.ei-tip').attr('height', H2).attr('viewBox', `0 0 ${{W}} ${{H2}}`).attr('role', 'img').attr('aria-label', 'Votes needed to flip each close booth');
  const bx = d3.scaleLinear([0, mx], [0, Math.max(40, W - LW - 150)]);
  const r = s2.selectAll('g').data(show).join('g').attr('transform', (b, i) => `translate(0,${{i * RH}})`);
  r.append('text').attr('x', LW - 8).attr('y', RH / 2).attr('dy', '.35em').attr('text-anchor', 'end').text((b) => `Booth ${{String(b.booth).replace(/^row /, '#')}} · ${{b.ahead}} ahead`);
  r.append('rect').attr('x', LW).attr('y', 5).attr('height', RH - 10).attr('rx', 3).attr('width', (b) => Math.max(3, bx(b.flip))).style('fill', (b) => col(b.gap_votes >= 0 ? Wp : Up));
  r.append('text').attr('class', 'ei-strong').attr('x', (b) => LW + Math.max(3, bx(b.flip)) + 6).attr('y', RH / 2).attr('dy', '.35em').text((b) => `${{f0(b.flip)}} vote${{b.flip === 1 ? '' : 's'}} would flip it`);
  r.append('rect').attr('width', W).attr('height', RH).style('fill', 'transparent')
    .on('pointermove', (ev, b) => tip.show(ev, `Booth ${{b.booth}}\\n${{NM(Wp)}} ${{f0(b.w_votes)}} · ${{NM(Up)}} ${{f0(b.u_votes)}}\\nGap ${{f0(b.margin_votes)}} votes (${{b.margin_pts.toFixed(1)}} points)\\n${{f0(b.flip)}} voters switching sides would reverse it`)).on('pointerleave', () => tip.hide());
  if (list.length > show.length) add('p', 'ei-note', `Showing the ${{show.length}} closest of ${{list.length}} close booths; all are in the table below.`);
}});
</script>
'''
(O / 'site.html').write_text(HTML, encoding='utf8')
json.dump({'text': HTML}, open(O / 'site.doc.json', 'w', encoding='utf8'))
(O / '_s.js').write_text(re.search(r'<script>(.*)</script>', HTML, re.S)[1], encoding='utf8')
print(len(HTML))
