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
# Results, seats by party: each party in its own colour, as on the home page (it was one blue, which read as Congress)
_o = "style('fill', (r) => r[label] === 'Others' ? 'var(--cds-chart-muted)' : dash.colors[0])"
assert js.count(_o) == 1
js = js.replace(_o, "style('fill', (r) => r[label] === 'Others' ? 'var(--cds-chart-muted)' : (PCOL[r[label]] || '#a39d93'))")
# single-series charts in a neutral brown on paper (the framework default blue reads as Congress)
js = js.replace('dash.colors[0]', "'#8f6b3c'")

CSS2 = '''
#dash-root { --dash-gutter: 0; }
/* a quiet grey bar where a number will appear, until the data arrives */
.ei-skel { color: transparent; background: #ece3d3; border-radius: 3px; animation: ei-skel 1.6s ease-in-out infinite; }
@keyframes ei-skel { 50% { background: #e4dac8; } }
@media (prefers-reduced-motion: reduce) { .ei-skel { animation: none; } }
/* dark sandstone: text on red-sandstone buttons is light; focus rings are buff so they show on every surface */
.ei-nav button[aria-current="page"], .ei-seg button[aria-pressed="true"] { color: #fbf3e8 !important; }
.ei :focus-visible { outline-color: #8f3b26 !important; }
.ei-qmark, .ei-qlab { color: #b9563d !important; }
.ei a:hover { color: #8f3b26; }
.ei { --ei-gut: clamp(16px, 3vw, 48px); --color-fg: #221d17; --color-fg-muted: #5f574c; --color-bg: #fbf6ec; --color-panel: #fffcf6; --color-border-line: #ddd2c0; --cds-text-secondary: #4f483f; --cds-chart-grid: #ece3d3; --cds-chart-axis: #b9ad99; --cds-chart-reference: #a39884; --cds-chart-muted: #6e665a; --cds-surface-popover: #f1e8d8; --cds-border: #8f846f;
  color-scheme: light; background: #fbf6ec; min-height: 100%; padding: 0 max(var(--ei-gut), env(safe-area-inset-right, 0px)) 48px max(var(--ei-gut), env(safe-area-inset-left, 0px)); gap: 20px; align-content: start; }
.ei a { color: #1c5fb8; }
.ei-mast { display: flex; flex-wrap: wrap; gap: 8px 24px; align-items: center; margin: 0 calc(-1 * max(var(--ei-gut), env(safe-area-inset-right, 0px))) 0 calc(-1 * max(var(--ei-gut), env(safe-area-inset-left, 0px))); padding: 14px max(var(--ei-gut), env(safe-area-inset-right, 0px)) 14px max(var(--ei-gut), env(safe-area-inset-left, 0px)); background: #f3ead9; border-bottom: 2px solid #b9563d; }
.ei-brand { font-family: var(--font-anthropic-serif); font-size: 20px; font-weight: 400; margin: 0; color: #1f1a14; display: flex; gap: 12px; align-items: center; }
.ei-lamp { width: 10px; height: 10px; border-radius: 50%; background: #b9563d; box-shadow: 0 0 12px #b9563d; }
.ei-nav { display: flex; flex-wrap: wrap; gap: 4px; }
.ei-nav button { all: unset; cursor: pointer; padding: 8px 14px; border-radius: 6px; color: #4f483f; font-size: 14px; }
.ei-nav button:hover { color: #1f1a14; background: #f1e8d8; }
.ei-nav button[aria-current="page"] { color: #fbf3e8; background: #9f452f; font-weight: 600; }
/* phones: the page tabs sit in one row that scrolls sideways, fading at the edge to show there are more */
@media (max-width: 640px) {
  .ei-nav { flex-wrap: nowrap; overflow-x: auto; width: 100%; scrollbar-width: none; scroll-snap-type: x proximity; -webkit-mask-image: linear-gradient(90deg, #000 85%, transparent); mask-image: linear-gradient(90deg, #000 85%, transparent); }
  .ei-nav::-webkit-scrollbar { display: none; }
  .ei-nav button { flex: 0 0 auto; scroll-snap-align: start; padding: 8px 12px; }
  .ei-nav button:last-child { margin-right: 32px; }
}
.ei button:focus-visible, .ei select:focus-visible, .ei input:focus-visible { outline: 2px solid #b9563d; outline-offset: 2px; }
/* on wide screens the top bar stays in view while the page scrolls */
.ei-mast { position: sticky; top: 0; z-index: 5; }
.ei-page { display: grid; gap: 20px; }
.ei-page > * { min-width: 0; }
.ei-v { color: #8f3b26; font-size: 30px; }
.ei .ei-card, .ei .ei-btn, .ei .ei-input, .ei .dash-select { background-color: #fffcf6; color: #221d17; border-color: #c9bca6; }
.ei .ei-btn, .ei .ei-input, .ei .dash-select { border-color: #8f846f; }
.ei-hero { display: grid; gap: 12px; padding-top: 18px; }
.ei-hero .ei-lead { font-size: 20px; max-width: 60ch; }
.ei-big { font-family: var(--font-anthropic-serif); font-weight: 400; font-size: clamp(30px, 5vw, 52px); line-height: 1.08; margin: 0; color: #1f1a14; text-wrap: balance; }
.ei-doors { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr)); gap: 12px; }
.ei-doors button { all: unset; cursor: pointer; background: #fffcf6; border: 1px solid #8f846f; border-radius: 10px; padding: 16px; display: grid; gap: 6px; }
.ei-doors button:hover { border-color: #b9563d; }
.ei-doors b { color: #8f3b26; font-weight: 600; }
.ei-link { all: unset; cursor: pointer; color: #8f3b26; text-decoration: underline; text-underline-offset: 2px; }
.ei-link:focus-visible { outline: 2px solid #b9563d; outline-offset: 2px; }
.ei-doors span { color: #4f483f; font-size: 13px; }
.ei-famframe { display: block; width: 100%; height: 1400px; border: 1px solid #ddd2c0; border-radius: 12px; background: #fbf6ec; color-scheme: light; }
.ei-mapgrid { display: grid; grid-template-columns: minmax(0, 1.7fr) minmax(0, 1fr); gap: 16px; align-items: start; }
@media (max-width: 820px) { .ei-mapgrid { grid-template-columns: minmax(0, 1fr); } }
.ei-seg { display: flex; flex-wrap: wrap; gap: 6px; }
.ei-seg button { all: unset; cursor: pointer; padding: 7px 12px; border: 1px solid #8f846f; border-radius: 999px; font-size: 13px; color: #3d362e; }
.ei-seg button[aria-pressed="true"] { background: #9f452f; color: #fbf3e8; border-color: #9f452f; font-weight: 600; }
#bands button[style] { background: var(--c); color: var(--t); border-color: transparent; font-weight: 600; }
#bands button[style][aria-pressed="true"] { box-shadow: 0 0 0 2px #fbf6ec, 0 0 0 4px #b9563d; }
.ei-map { position: relative; min-height: 520px; }
.ei-map svg { display: block; width: 100%; touch-action: none; cursor: grab; }
.ei-map svg:active { cursor: grabbing; }
.ei-zoom { display: flex; gap: 6px; justify-content: flex-end; margin-bottom: 8px; }
.ei-zoom button { all: unset; cursor: pointer; min-width: 34px; height: 34px; padding: 0 10px; box-sizing: border-box; text-align: center; line-height: 34px; border: 1px solid #8f846f; border-radius: 6px; color: #221d17; background: #f1e8d8; font-size: 16px; }
.ei-zoom button:hover { border-color: #b9563d; }
.ei-map path.s { stroke: #fbf6ec; stroke-width: .6; vector-effect: non-scaling-stroke; cursor: pointer; }
.ei-map path.s:hover { stroke: #1f1a14; stroke-width: 1.5; }
.ei-map path.on { stroke: #8f3b26; stroke-width: 2.4; }
.ei-key { display: flex; flex-wrap: wrap; gap: 8px 16px; font-size: 12px; color: #4f483f; margin-top: 8px; }
.ei-key i { display: inline-block; width: 14px; height: 14px; border-radius: 3px; margin-right: 6px; vertical-align: -2px; }
.ei-dl { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 6px 14px; font-size: 14px; margin: 10px 0 0; }
.ei-dl dt { color: #5f574c; }
.ei-dl dd { margin: 0; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.ei-table td.ei-wrap { white-space: normal; min-width: 180px; }
.ei-table td.ei-wide { min-width: 300px; vertical-align: top; }
.ei-src { display: grid; gap: 10px; line-height: 1.55; max-width: 80ch; }
.ei-src p { margin: 0; }
@media (prefers-reduced-motion: no-preference) { .ei-lamp { animation: eilamp 2.4s ease-in-out infinite; } @keyframes eilamp { 50% { opacity: .35; } } }
@media print { .ei-page[hidden] { display: grid !important; } }

.ei-h3 { font-family: var(--font-anthropic-serif); font-weight: 400; font-size: 20px; color: #8f3b26; margin: 26px 0 6px; }
#dev-local .ei-lead { font-size: 16px; max-width: 72ch; }
.ei-lsub { margin: -4px 0 10px; color: #5f574c; font-size: 14px; }
.ei-lfind { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; margin: 0 0 10px; }
.ei-lfact { background: #f6efe2; border-radius: 8px; padding: 8px 10px; display: flex; gap: 8px; align-items: baseline; }
.ei-lfact b { font-family: var(--font-anthropic-serif); font-weight: 400; font-size: 26px; line-height: 1; color: #8f3b26; flex: none; }
.ei-lfact span { font-size: 12.5px; line-height: 1.3; color: #3d362e; }
.ei-luse { font-size: 13.5px; color: #3d362e; margin: 0 0 12px; padding-left: 10px; border-left: 3px solid #9f452f; }
.ei-lctl { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; margin-bottom: 8px; }
.ei-lctl select { font-size: 13px; padding: 5px 6px; }
.ei-lcard { background: #f6efe2; border-radius: 8px; padding: 6px 12px; margin-bottom: 6px; font-size: 13.5px; }
.ei-lcard p { margin: 3px 0; }
.ei-lcard:empty { display: none; }
.ei-lsay { font-size: 15px; font-weight: 600; margin: 4px 0 0; max-width: 80ch; color: #221d17; }
.ei-lstack { display: grid; gap: 2px; margin-top: 6px; }
.ei-lrow { display: grid; grid-template-columns: 150px minmax(0, 1fr) 46px; align-items: center; gap: 8px; font-size: 13px; border-radius: 4px; }
.ei-lrow.india { font-weight: 700; }
.ei-lrow.on { background: #f1e8d8; }
.ei-lgap { display: block; text-align: center; color: #8a8174; font-size: 12px; line-height: 1; padding-left: 150px; }
.ei-lname { all: unset; cursor: pointer; text-align: right; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ei-lname:hover { text-decoration: underline; } .ei-lname:focus-visible { outline: 2px solid #b9563d; }
.ei-lbar { display: flex; height: 13px; border-radius: 3px; overflow: hidden; background: #ece3d3; }
.ei-lbar i { display: block; height: 100%; box-shadow: inset -2px 0 0 #fffcf6; }
.ei-ldots { position: relative; height: 13px; background: linear-gradient(#e4dac8, #e4dac8) center / 100% 1px no-repeat; }
.ei-ldots i { position: absolute; top: 50%; }
.ei-ldots .ln { height: 2px; margin-top: -1px; }
.ei-ldots .d0, .ei-ldots .d1 { width: 9px; height: 9px; border-radius: 50%; margin: -4.5px 0 0 -4.5px; box-sizing: border-box; }
.ei-ldots .d0 { border: 2px solid; background: #fffcf6; }
.ei-lval { font-variant-numeric: tabular-nums; color: #3d362e; }
.ei-lmorebtn { all: unset; cursor: pointer; font-size: 13px; color: #1c5fb8; margin: 6px 0 0 158px; }
.ei-lmorebtn:hover { text-decoration: underline; }
.ei-lmore { margin-top: 14px; }
@media (max-width: 760px) { .ei-lfind { grid-template-columns: 1fr 1fr; } }
@media (max-width: 640px) { .ei-lrow { grid-template-columns: 92px minmax(0, 1fr) 38px; font-size: 12px; } .ei-lgap { padding-left: 92px; } .ei-lmorebtn { margin-left: 100px; } .ei-lfact b { font-size: 22px; } }
.ei-lheatpick { margin: 10px 0 6px; flex-wrap: wrap; }
.ei-lheat { max-width: 640px; margin: 4px 0 12px; }
.ei-lheat svg { display: block; max-width: 100%; height: auto; }
/* contrast on paper: a dark ink top bar and a red-sandstone quote ribbon */
.ei-mast { background: #1f1a14; border-bottom: 3px solid #b9563d; box-shadow: 0 2px 10px rgba(31, 26, 20, .18); }
.ei-brand { color: #fbf3e8; }
.ei-lamp { background: #e8703f; box-shadow: 0 0 12px #e8703f; }
.ei-nav button { color: #d9cdb8; }
.ei-nav button:hover { color: #ffffff; background: rgba(251, 243, 232, .1); }
.ei-nav button[aria-current="page"] { color: #fbf3e8; background: #b9563d; }
.ei-mast button:focus-visible { outline: 2px solid #e4cba2; outline-offset: 2px; }
/* TEST: magnetic button in the top bar (button#ei-magnet + its script); remove both to undo */
.ei-magnet { all: unset; margin-left: auto; cursor: pointer; width: 38px; height: 38px; display: grid; place-items: center; flex: 0 0 auto; border-radius: 50%; font-size: 18px; font-weight: 700; color: #1f1a14; background: #f2c28a;
  box-shadow: 0 2px 10px rgba(242, 194, 138, .25); transition: transform .35s cubic-bezier(.2, .8, .2, 1), box-shadow .2s, background .2s; will-change: transform; }
.ei-magnet span { display: inline-block; transition: transform .35s cubic-bezier(.2, .8, .2, 1); }
.ei-magnet.is-near { background: #f6d2a6; box-shadow: 0 6px 20px rgba(242, 194, 138, .45); transition-duration: .12s; }
.ei-magnet.is-near span { transition-duration: .12s; }
/* pinned to the bar's top-right corner, with room kept clear for it, so the page links never wrap round it */
.ei-magnet { position: absolute; top: 13px; right: max(var(--ei-gut), env(safe-area-inset-right, 0px)); margin: 0; z-index: 1; }
.ei-mast { padding-right: calc(max(var(--ei-gut), env(safe-area-inset-right, 0px)) + 52px); }
@media (hover: none), (max-width: 820px) { .ei-magnet { display: none; } .ei-mast { padding-right: max(var(--ei-gut), env(safe-area-inset-right, 0px)); } }
.ei-mast + .ei-qcard, .ei-qcard.ei-qcard { background: radial-gradient(120% 180% at 0% 0%, #a84a30 0%, transparent 55%), linear-gradient(110deg, #8f3b26 0%, #6b2817 100%) !important; border-bottom: 0; }
.ei-qcard .ei-qmark, .ei-qcard .ei-qlab { color: #f2c28a !important; }
.ei-qcard .ei-qmark { text-shadow: 0 0 24px rgba(242, 194, 138, .35); opacity: 1; }
.ei-qcard .ei-qnum { color: #e9c9b6; }
.ei-qcard .ei-qlist q { color: #fbf3e8; }
.ei-qcard .ei-qby cite { color: #f2c28a; }
.ei-qcard .ei-qby small { color: #e9c9b6; }
.ei-qcard .ei-qbtn { border-color: rgba(251, 243, 232, .55); color: #fbf3e8; background: rgba(31, 26, 20, .22); }
.ei-qcard .ei-qbtn:hover { border-color: #fbf3e8; background: rgba(251, 243, 232, .14); }
.ei-qcard .ei-qbtn:focus-visible, .ei-qcard:focus-visible { outline-color: #fbf3e8; }
'''

CSS2 += '''
.ei-qcard { position: relative; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 4px 18px; align-items: center; margin: 0 calc(-1 * max(var(--ei-gut), env(safe-area-inset-right, 0px))) 0 calc(-1 * max(var(--ei-gut), env(safe-area-inset-left, 0px))); padding: 16px max(var(--ei-gut), env(safe-area-inset-right, 0px)) 18px max(var(--ei-gut), env(safe-area-inset-left, 0px)); background: radial-gradient(120% 160% at 0% 0%, rgba(185, 86, 61, .22), transparent 45%), radial-gradient(120% 160% at 100% 100%, rgba(46, 160, 90, .16), transparent 45%), #f6efe2; border-bottom: 1px solid #c9bca6; overflow: hidden; }
.ei-qcard:focus-visible { outline: 2px solid #b9563d; outline-offset: -2px; }
.ei-qmark { font-family: var(--font-anthropic-serif); font-size: 88px; line-height: .6; height: 44px; color: #b9563d; opacity: .9; align-self: start; padding-top: 8px; text-shadow: 0 0 24px rgba(185, 86, 61, .4); }
.ei-qbody { min-width: 0; display: grid; gap: 6px; }
.ei-qhead { display: flex; gap: 12px; align-items: baseline; }
.ei-qlab { font-size: 12px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: #b9563d; }
.ei-qnum { font-size: 12px; color: #6e665a; font-variant-numeric: tabular-nums; }
.ei-qlist { margin: 0; padding: 0; list-style: none; min-height: 3.6em; display: grid; }
.ei-qlist li { display: none; gap: 6px; align-content: center; }
.ei-qlist li.on { display: grid; }
.ei-qlist q { font-family: var(--font-anthropic-serif); font-size: clamp(17px, 2.1vw, 22px); line-height: 1.35; color: #1f1a14; quotes: none; text-wrap: balance; }
.ei-qby { display: flex; flex-wrap: wrap; gap: 4px 10px; align-items: baseline; }
.ei-qby cite { font-style: normal; font-weight: 600; color: #8f3b26; font-size: 13px; }
.ei-qby cite::before { content: "— "; }
.ei-qby small { color: #5f574c; font-size: 12px; }
.ei-qctl { display: flex; gap: 6px; align-self: center; }
.ei-qbtn { all: unset; cursor: pointer; width: 34px; height: 34px; box-sizing: border-box; display: grid; place-items: center; border: 1px solid #8f846f; border-radius: 50%; color: #8f3b26; background: rgba(255, 252, 246, .85); font-size: 15px; }
.ei-qbtn:hover { border-color: #b9563d; background: #f1e8d8; }
.ei-qbtn:focus-visible { outline: 2px solid #b9563d; outline-offset: 2px; }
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
ECON_JS = (Path(__file__).parent / 'econ.js').read_text(encoding='utf8')
# Governments page: each legislature's latest assembly result (this site's ECI data) beside who formed the government
# (dashboard/state_government.csv, made by 25_state_government.py). Put straight into the page script: no separate download.
import csv as _csv
from collections import Counter as _Counter
_R = Path(__file__).resolve().parent.parent
_NEL = sum(1 for _ in _csv.DictReader(open(_R / 'data' / 'elections.csv', encoding='utf-8-sig')))
_el = [r for r in _csv.DictReader(open(_R / 'data' / 'elections.csv', encoding='utf-8-sig')) if r['type'] == 'State Assembly']
_seats = list(_csv.DictReader(open(_R / 'data' / 'constituencies.csv', encoding='utf-8-sig')))
_GOV = []
for g in _csv.DictReader(open(_R / 'dashboard' / 'state_government.csv', encoding='utf-8')):
    e = max((x for x in _el if x['state'] == g['state']), key=lambda x: int(x['year']))
    won = _Counter(s['winner_party'] for s in _seats if s['election_id'] == e['election_id']).most_common()
    n = sum(v for _, v in won)
    assert len(won) < 2 or won[0][1] > won[1][1], ('tie for most seats', g['state'])
    _GOV.append(dict(state=g['state'], year=int(e['year']), seats=n, majority=n // 2 + 1, top=won[0][0], top_seats=won[0][1],
                     second=won[1][0] if len(won) > 1 else '', second_seats=won[1][1] if len(won) > 1 else 0,
                     formed_party=g['after_election_party'], formed_cm=g['after_election_cm'], formed_seats=dict(won).get(g['after_election_party'], 0),
                     cm=g['chief_minister'], cm_party=g['cm_party'], cm_label=g['cm_party_label'], cm_since=g['cm_since'], alliance=g['alliance'],
                     change_note=g['change_note'], note=g['note']))
assert len(_GOV) == 31
GOV_JS = (Path(__file__).parent / 'gov.js').read_text(encoding='utf8')
assert GOV_JS.count('const GOV = [];') == 1
GOV_JS = GOV_JS.replace('const GOV = [];', 'const GOV = ' + json.dumps(_GOV, ensure_ascii=False) + ';')
# Development page: power and roads by state (dashboard/state_infra.csv, made by 27_state_infra.py). Inlined like GOV.
_INF = {}
for r in _csv.DictReader(open(_R / 'dashboard' / 'state_infra.csv', encoding='utf-8')):
    _INF.setdefault(r['measure'], {}).setdefault(r['state'], []).append([r['year'], round(float(r['value']), 1)])
# local bodies (data/local_bodies.csv, made by 31_local_bodies.py from two RBI reports)
for r in _csv.DictReader(open(_R / 'data' / 'local_bodies.csv', encoding='utf-8')):
    _INF.setdefault(r['measure'], {}).setdefault(r['state'], []).append([r['year'], round(float(r['value']), 2)])
for _m in _INF.values():
    for _v in _m.values():
        _v.sort()
INFRA_JS = (Path(__file__).parent / 'infra.js').read_text(encoding='utf8')
assert INFRA_JS.count('const INFRA = {};') == 1
INFRA_JS = INFRA_JS.replace('const INFRA = {};', 'const INFRA = ' + json.dumps(_INF, ensure_ascii=False, separators=(',', ':')) + ';')
# report-card summaries written by Gemini and checked by 32_state_summaries.py; the page shows one only if its headline figures still match
_SUM = _R / 'data' / 'state_summaries.json'
_DSUM = {k: {'t': v['text'], **v['check']} for k, v in json.loads(_SUM.read_text(encoding='utf-8')).items()} if _SUM.exists() else {}
assert INFRA_JS.count('const DSUM = {};') == 1
INFRA_JS = INFRA_JS.replace('const DSUM = {};', 'const DSUM = ' + json.dumps(_DSUM, ensure_ascii=False, separators=(',', ':')) + ';')
# Results: election summaries from 34_election_summaries.py; one is used only while the figures it was written from
# are unchanged (elect_facts.py works them out the way the page does)
import sys as _sys
_sys.path.insert(0, str(Path(__file__).parent))
from elect_facts import facts as _efacts, fingerprint as _efp
_ES, _EF = _R / 'data' / 'election_summaries.json', _efacts()
_ESUM = {k: v['text'] for k, v in (json.loads(_ES.read_text(encoding='utf-8')) if _ES.exists() else {}).items() if k in _EF and v['facts'] == _efp(_EF[k])}
print('election summaries in use', len(_ESUM), 'of', len(_EF))
ESUM_JS = (Path(__file__).parent / 'esum.js').read_text(encoding='utf8')
# TEST (design): dark-mode wipe, number odometer and depth carousel on the Development tab; remove these two lines and {DEVFX_JS} to undo
DEVFX_JS = (Path(__file__).parent / 'devfx.js').read_text(encoding='utf8')
# staggered list rows on every page (stagger.js); remove this line and {STAGGER_JS} to undo
STAGGER_JS = (Path(__file__).parent / 'stagger.js').read_text(encoding='utf8')
CSS2 += (Path(__file__).parent / 'devfx.css').read_text(encoding='utf8')
assert ESUM_JS.count('const ELSUM = {};') == 1
ESUM_JS = ESUM_JS.replace('const ELSUM = {};', 'const ELSUM = ' + json.dumps(_ESUM, ensure_ascii=False, separators=(',', ':')) + ';')
CSS2 += '''
.ei-parl { display: grid; gap: 12px; }
.ei-parlbar { display: flex; flex-wrap: wrap; gap: 10px; align-items: end; }
.ei-parlbar label { display: grid; gap: 4px; font-size: 12px; color: #5f574c; min-width: min(100%, 420px); }
.ei-parlbar select { width: 100%; }
.ei-chips button { display: inline-flex; align-items: center; gap: 6px; }
.ei-chips i { width: 10px; height: 10px; border-radius: 50%; }
.ei-chips select { width: auto; }
.ei-houses { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: 20px; align-items: end; width: 100%; max-width: 1600px; margin: 0 auto; }
@media (max-width: 760px) { .ei-houses { grid-template-columns: minmax(0, 1fr); } }
.ei-house { margin: 0; display: grid; gap: 6px; }
.ei-house figcaption { font-family: var(--font-anthropic-serif); font-size: 20px; color: #1f1a14; text-align: center; }
.ei-house figcaption span { display: block; font-family: var(--font-anthropic-sans); font-size: 12px; color: #6e665a; }
.ei-hemi { position: relative; min-height: 120px; }
.ei-econ { position: relative; min-height: 80px; }
.ei-econ svg { display: block; width: 100%; height: auto; }
.ei-econ .ei-key { margin-bottom: 8px; }
.ei-elab { font-size: 12px; fill: #3d362e; }
.ei-elab.on { fill: #8f3b26; font-weight: 600; }
.ei-eseg { font-size: 12px; fill: #fbf6ec; font-weight: 600; pointer-events: none; }
.ei-eaxis text { fill: #6e665a; font-size: 12px; }
.ei-eaxis line { stroke: #ddd2c0; }
.ei-egrid { stroke: #f1e8d8; }
.ei-eindia { stroke: #8f3b26; stroke-width: 1.5; stroke-dasharray: 4 3; }
.ei-etother { fill: none; stroke: #c9bca6; stroke-width: 1; cursor: pointer; }
.ei-etother:hover { stroke: #8a8174; stroke-width: 2; }
.ei-ethover { fill: none; stroke: #1c5fb8; stroke-width: 2.5; }
.ei-etindia { fill: none; stroke: #8f3b26; stroke-width: 2; stroke-dasharray: 5 3; }
.ei-etme { fill: none; stroke: #1f1a14; stroke-width: 2.5; }
.ei-etmelab { fill: #1f1a14; font-size: 12px; font-weight: 600; }
.ei-etmedot { fill: #1f1a14; stroke: #fbf6ec; stroke-width: 2; }
.ei-etindiadot { fill: #8f3b26; stroke: #fbf6ec; stroke-width: 2; }
.ei-etyear { stroke: #6e665a; stroke-width: 1; stroke-dasharray: 2 3; }
.ei-etguide { stroke: #8a8174; stroke-width: 1; }
.ei-sortbtn { all: unset; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; font-weight: 600; }
.ei-sortbtn:focus-visible { outline: 2px solid #b9563d; outline-offset: 2px; }
.ei-rsw { display: inline-block; width: 10px; height: 10px; border-radius: 3px; }
.ei-sortrow { align-items: center; gap: 6px; }
.ei-ssort { all: unset; cursor: pointer; display: inline-flex; align-items: center; gap: 7px; padding: 6px 12px; border: 1px solid #8f846f; border-radius: 999px; font-size: 13px; color: #3d362e; }
.ei-ssort i { width: 10px; height: 10px; border-radius: 50%; background: var(--c); }
.ei-ssort[aria-pressed="true"] { background: var(--c, #9f452f); border-color: var(--c, #9f452f); color: var(--t, #fbf3e8); font-weight: 600; }
.ei-ssort[aria-pressed="true"] i { box-shadow: 0 0 0 2px #fbf6ec; }
.ei-ssort:focus-visible { outline: 2px solid #b9563d; outline-offset: 2px; }
.ei-sbar { display: flex; height: 22px; min-width: 260px; border-radius: 6px; overflow: hidden; gap: 2px; background: #fbf6ec; }
.ei-sbar span { display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600; color: #161616; white-space: nowrap; overflow: hidden; }
.ei-sbar span.on { box-shadow: inset 0 0 0 2px #1f1a14; }
.ei-srank { color: #3d362e; white-space: nowrap; }
.ei-erank tr.on td { background: #f1e8d8; }
.ei-egrow th { white-space: normal; vertical-align: bottom; max-width: 140px; }
.ei-egrow th .ei-sortbtn { display: inline; }
.ei-egrow td { vertical-align: middle; }
.ei-infra td, .ei-infra th { padding-left: 8px; padding-right: 8px; }
.ei-infra .ei-gsize { min-width: 120px; }
.ei-gkey { display: flex; flex-wrap: wrap; gap: 6px 16px; }
.ei-dscore td, .ei-dscore th { padding-left: 7px; padding-right: 7px; }
.ei-dheat { display: inline-block; min-width: 34px; text-align: center; padding: 2px 6px; border-radius: 6px; font-weight: 600; color: #221d17; font-variant-numeric: tabular-nums; }
.ei-dna { color: #6e665a; font-size: 13px; }
.ei-dov { min-width: 150px; } .ei-dov b { font-size: 17px; margin-right: 6px; } .ei-dov small { color: #5f574c; } .ei-dov i { display: block; height: 3px; border-radius: 3px; margin-top: 4px; }
.ei-dsc { text-align: center; }
.ei-dbadge { font-weight: 500; white-space: nowrap; font-size: 13px; opacity: .9; }
td small, .ei-dswbox small { display: block; color: #5f574c; font-size: 12px; }
.ei-dsum { margin: 2px 0 12px; padding: 10px 14px; border-left: 3px solid #8f3b26; background: #f6efe1; border-radius: 0 6px 6px 0; max-width: 72ch; }
.ei-dsum p { margin: 0 0 4px; font-size: 1.02rem; line-height: 1.55; color: #221d17; }
.ei-dsum small { color: #6b6255; font-size: .8rem; }
.ei-esum { margin-top: 10px; }
.ei-dtiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; margin: 4px 0 10px; }
.ei-dtile { background: #fffcf6; border: 1px solid #ddd2c0; border-radius: 10px; padding: 10px 12px; }
.ei-dtile .ei-dtl { display: block; color: #5f574c; font-size: 13px; } .ei-dtile b { display: block; font-size: 20px; margin: 2px 0; } .ei-dtile small { color: #5f574c; font-size: 13px; }
.ei-dsecbars { display: grid; gap: 6px; margin: 10px 0; }
.ei-dsecbar { display: grid; grid-template-columns: 190px 1fr 210px; align-items: center; gap: 10px; font-size: 14px; }
.ei-dtrack { height: 10px; background: #ece3d3; border-radius: 6px; overflow: hidden; } .ei-dtrack i { display: block; height: 100%; border-radius: 6px; }
.ei-dsw { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 10px 0; } .ei-dswbox p { margin: 4px 0; }
.ei-dcardtable td { vertical-align: top; } .ei-dgrp { font-weight: 700; color: #221d17; background: #f1e8d8; }
.ei-dmuted { color: #5f574c; } .ei-dtrend .ei-dspark { vertical-align: middle; margin-right: 6px; }
.ei-dlab text { fill: #3d362e; font-size: 12px; } .ei-dlab text.on { fill: #1f1a14; font-weight: 700; font-size: 13px; }
.ei-dcardtable td, .ei-dptable td { white-space: normal; } .ei-dcardtable td:first-child { min-width: 200px; } .ei-dtrend { min-width: 230px; } .ei-dptable td:first-child { max-width: 300px; }
.ei-dpblock { margin: 8px 0 14px; } .ei-dptable td, .ei-dptable th { padding: 4px 8px; }
.ei-devgh { font-size: 13px; letter-spacing: .08em; text-transform: uppercase; color: #5f574c; margin: 22px 0 10px; font-weight: 700; }
.ei-devgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 16px; }
.ei-devtile { display: flex; flex-direction: column; text-align: left; padding: 0 0 14px; background: #fffcf6; border: 1px solid #ddd2c0; border-radius: 12px; overflow: hidden; color: #221d17; cursor: pointer; font: inherit; transition: transform .15s, border-color .15s, box-shadow .15s; }
.ei-devtile:hover { transform: translateY(-3px); border-color: #a39884; box-shadow: 0 10px 24px #0007; }
.ei-devtile:focus-visible { outline: 3px solid #8f3b26; outline-offset: 2px; }
.ei-devpic { height: 128px; display: grid; place-items: center; background-size: cover; background-position: center; margin-bottom: 12px; }
.ei-devpic svg:not(.ei-toon) { width: 54px; height: 54px; fill: none; stroke: #1f1a14; stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; opacity: .92; filter: drop-shadow(0 2px 6px #0006); }
.ei-devpic { position: relative; overflow: hidden; }
.ei-curtoon { position: fixed; left: 0; top: 0; width: 72px; height: 73px; pointer-events: none; z-index: 9999; filter: drop-shadow(0 4px 8px #0008); will-change: transform; }
.ei-toonon .ei-devtile, .ei-toonon .ei-devtile * { cursor: none !important; }
.ei-curtoon svg { width: 100%; height: 100%; overflow: visible; animation: eipop .22s ease-out; }
.ei-curtoon .ei-sway { transform-box: view-box; animation: eisway 1.8s ease-in-out infinite; }
.ei-curtoon .ei-drop { transform-box: view-box; animation: eidrop 1.6s ease-in infinite; }
@keyframes eisway { 0%, 100% { transform: rotate(-4deg); } 50% { transform: rotate(4deg); } }
@keyframes eipop { from { transform: scale(.4); opacity: 0; } to { transform: none; opacity: 1; } }
@keyframes eiwave { 0%, 100% { transform: rotate(0); } 25% { transform: rotate(-16deg); } 50% { transform: rotate(6deg); } 75% { transform: rotate(-12deg); } }
@keyframes eibob { 50% { transform: translateY(-7px); } }
@keyframes eidrop { 0% { transform: translateY(-14px); opacity: 0; } 30% { opacity: 1; } 80% { transform: translateY(26px); opacity: 1; } 100% { transform: translateY(30px); opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .ei-curtoon *, .ei-curtoon svg { animation: none !important; } }
.ei-devtile b { font-size: 17px; padding: 0 14px; } .ei-devtile span { font-size: 13px; color: #5f574c; padding: 4px 14px 0; line-height: 1.4; }
.ei-devbar { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 16px; margin: 8px 0 14px; } .ei-devbar h2 { margin: 0; flex: 1; font-size: 30px; }
.ei-devsteps { display: flex; gap: 8px; }
.ei-devfilter { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; margin: 0 0 14px; padding: 10px 12px; background: #fffcf6; border: 1px solid #ddd2c0; border-radius: 12px; position: sticky; top: var(--ei-masth, 64px); z-index: 4; }
.ei-dfq { min-width: 180px; } .ei-dfcount { color: #5f574c; font-size: 13px; margin-left: auto; }
#dev > section.ei-card > h3.ei-h2 { display: none; }
@media (prefers-reduced-motion: reduce) { .ei-devtile { transition: none; } .ei-devtile:hover { transform: none; } }
@media (max-width: 640px) { .ei-devgrid { grid-template-columns: 1fr 1fr; gap: 10px; } .ei-devpic { height: 92px; } .ei-devsteps { display: none; } }
.ei-dhow summary { cursor: pointer; color: #1c5fb8; margin: 6px 0; }
@media (max-width: 640px) { .ei-dsecbar { grid-template-columns: 1fr; gap: 2px; } .ei-dsw { grid-template-columns: 1fr; } }
.ei-gsum { margin: 4px 0 10px; padding-left: 18px; color: #3d362e; font-size: 14px; line-height: 1.6; }
.ei-gsize { position: relative; min-width: 140px; padding-bottom: 12px !important; }
.ei-gsize span { font-weight: 600; color: #1f1a14; }
.ei-gsize small, .ei-grk { display: block; color: #6e665a; font-size: 12px; }
.ei-gsize i { position: absolute; left: 8px; bottom: 5px; height: 5px; border-radius: 3px; background: #5b9fd6; max-width: calc(100% - 16px); }
.ei-gchip { display: inline-block; padding: 2px 9px; border-radius: 999px; font-weight: 600; font-size: 13px; white-space: nowrap; }
.ei-gok { color: #2f9e8f; font-size: 13px; }
.ei-gfell { display: block; color: #e0705f; font-size: 13px; white-space: nowrap; }
.ei-gel span { display: block; font-weight: 600; }
.ei-gel small { color: #5f574c; font-size: 12px; display: inline-flex; align-items: center; gap: 5px; }
.ei-gdot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; }
.ei-eindialab { fill: #8f3b26; font-size: 12px; }
.ei-emap svg { overflow: visible; }
.ei-etop { stroke: #fbf6ec; stroke-width: 0.6; stroke-linejoin: round; }
.ei-etop:hover { stroke: #221d17; stroke-width: 1.2; }
.ei-etop.on { stroke: #8f3b26; stroke-width: 2; }
.ei-itop { stroke: #fbf6ec; stroke-width: 0.6; stroke-linejoin: round; vector-effect: non-scaling-stroke; cursor: pointer; transition: opacity .4s; }
.ei-itop:hover { stroke: #221d17; stroke-width: 1.2; }
.ei-itop.on { stroke: #8f3b26; stroke-width: 2.2; }
.ei-ilab { font-size: 14px; font-weight: 600; fill: #1f1a14; paint-order: stroke; stroke: #fbf6ec; stroke-width: 4px; stroke-linejoin: round; }
.ei-ilab2 { fill: #8f3b26; font-size: 13px; }
.ei-ihead { font-family: var(--font-anthropic-serif); font-size: 20px; font-weight: 400; color: #8f3b26; margin: 0; }
.ei-igrp { font-size: 12px; letter-spacing: .08em; text-transform: uppercase; color: #6e665a; margin: 12px 0 2px; }
.ei-irow { all: unset; box-sizing: border-box; width: 100%; cursor: pointer; display: grid; grid-template-columns: 12px minmax(0, 1fr) auto; gap: 2px 8px; align-items: center; padding: 6px; border-radius: 6px; font-size: 13px; color: #221d17; }
.ei-irow:hover, .ei-irow[aria-pressed="true"] { background: #f1e8d8; }
.ei-irow:focus-visible { outline: 2px solid #b9563d; outline-offset: 1px; }
.ei-irow i { width: 12px; height: 12px; border-radius: 3px; }
.ei-irow b { font-weight: 600; font-variant-numeric: tabular-nums; text-align: right; }
.ei-irow small { grid-column: 2 / 4; color: #5f574c; font-size: 12px; }
.ei-emap .ei-iback { position: absolute; top: 8px; left: 8px; }
.ei-eside .ei-iback { margin-top: 12px; }
.ei-emaplab text { font-size: 12px; font-weight: 600; fill: #1f1a14; paint-order: stroke; stroke: #fbf6ec; stroke-width: 3px; stroke-linejoin: round; pointer-events: none; }
.ei-emaplab text.on { fill: #8f3b26; font-size: 12px; }
.ei-eaxlab { fill: #5f574c; font-size: 12px; }
.ei-edot { stroke: #fffcf6; stroke-width: 2; fill-opacity: 0.92; }
.ei-edot.on { stroke: #8f3b26; stroke-width: 2.5; }
.ei-evote tbody tr { cursor: pointer; }
.ei-evote tbody tr:hover { background: #fffcf6; }
.ei-evote tbody tr.on { background: #e7ddcb; }
.ei-evote tbody tr.on td:first-child { color: #8f3b26; font-weight: 600; }
.ei-evbar { min-width: 220px; }
.ei-evb { display: flex; align-items: center; gap: 8px; }
.ei-evb span { flex: 0 0 120px; text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.ei-evb i { height: 10px; min-width: 2px; background: #b9563d; border-radius: 0 3px 3px 0; }
.ei-eseats { min-width: 180px; }
.ei-esq { display: flex; flex-wrap: wrap; gap: 2px; max-width: 260px; margin-bottom: 3px; }
.ei-esq i { width: 8px; height: 8px; border-radius: 1px; }
.ei-eseats span { font-size: 12px; color: #4f483f; }
/* Economy: the chosen state beside the map, controls the same height as the chips, the table as cards on phones */
.ei-emapgrid { grid-template-columns: minmax(0, 2fr) minmax(240px, 1fr); }
@media (max-width: 820px) { .ei-emapgrid { grid-template-columns: minmax(0, 1fr); } }
.ei-emapgrid { margin-top: 12px; }
@media (min-width: 821px) { .ei-eside { position: sticky; top: calc(var(--ei-masth, 76px) + 8px); } }
.ei-emapgrid .ei-key { margin: 0 0 10px; }
.ei-evote tr.ei-egap td { text-align: center; font-size: 12px; color: #6e665a; padding: 4px; cursor: default; }
.ei-evote tbody tr.ei-egap:hover { background: none; }
.ei-eside { background: #fbf6ec; border: 1px solid #ddd2c0; border-radius: 10px; padding: 16px; display: grid; gap: 4px; align-content: start; }
.ei-eside h4 { margin: 0; font-family: var(--font-anthropic-serif); font-weight: 400; font-size: 24px; color: #8f3b26; }
.ei-eside .ei-dl { grid-template-columns: minmax(0, 1fr); gap: 2px; }
.ei-eside .ei-dl dt { font-size: 12px; margin-top: 10px; }
.ei-eside .ei-dl dd { font-size: 17px; color: #1f1a14; }
.ei-esub { display: block; font-size: 12px; color: #4f483f; margin-top: 2px; }
.ei-eside .ei-esq { margin-top: 4px; }
.ei-etake { margin: 4px 0 0; font-size: 15px; line-height: 1.45; color: #221d17; max-width: 70ch; }
.ei-efoot { margin-top: 12px; }
#economy .dash-select, #states .dash-select { height: 34px; box-sizing: border-box; padding: 0 10px; border: 1px solid #8f846f; border-radius: 6px; font-size: 13px; margin-top: 4px; }
#govts .ei-filters { display: flex; flex-wrap: wrap; gap: 10px 16px; align-items: end; justify-content: space-between; }
#govts .ei-filters label { display: inline-grid; gap: 2px; font-size: 12px; color: #5f574c; }
.ei-gdot { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }
.ei-glist { list-style: none; margin: 12px 0 0; padding: 0; display: grid; }
.ei-grow { display: grid; grid-template-columns: minmax(130px, 0.8fr) minmax(180px, 1.4fr) minmax(170px, 1fr) minmax(190px, 1.1fr); gap: 8px 20px; align-items: start; padding: 14px 4px; border-top: 1px solid #ddd2c0; }
.ei-grow p { margin: 0; }
.ei-gst { display: grid; gap: 2px; } .ei-gst b { font-size: 15px; color: #1f1a14; }
.ei-gsub { font-size: 12px; color: #5f574c; }
.ei-gk { font-size: 12px; text-transform: uppercase; letter-spacing: .04em; color: #6e665a; }
.ei-gline { font-size: 14px; color: #221d17; }
.ei-gnote { font-size: 12px; color: #3d362e; margin-top: 4px !important; }
.ei-dstorylead { font-family: var(--font-anthropic-serif); font-size: 20px; line-height: 1.45; color: #221d17; margin: 6px 0 18px; max-width: 58ch; text-wrap: pretty; }
.ei-dstories { columns: 2 340px; column-gap: 44px; margin-bottom: 6px; }
.ei-dstory { break-inside: avoid; margin: 0 0 16px; padding-top: 12px; border-top: 1px solid rgba(60, 40, 20, .12); font-size: 15px; line-height: 1.65; color: #4f483f; max-width: 62ch; }
.ei-dstory b { color: #1f1a14; font-weight: 600; }
.ei-dmore { all: unset; cursor: pointer; color: #8f3b26; font-size: 13px; white-space: nowrap; }
.ei-dmore::after { content: ' →'; } .ei-dmore:hover { text-decoration: underline; text-underline-offset: 3px; }
.ei-dmore:focus-visible { outline: 2px solid #b9563d; outline-offset: 2px; border-radius: 3px; }
#dev-score .ei-gkey i { opacity: .55; } #dev-score > h4.ei-igrp { margin-top: 26px; }
.ei-dline { display: block; color: #5f574c; font-size: 12px; margin-top: 2px; white-space: normal; max-width: 220px; }
.ei-gchip { display: inline-flex; align-items: center; gap: 5px; font-weight: 600; } .ei-gchip i { width: 10px; height: 10px; border-radius: 3px; display: inline-block; }
.ei-gseat { display: grid; gap: 6px; } .ei-gbar { width: 100%; height: 14px; display: block; }
.ei-ggov, .ei-gnow { display: grid; gap: 3px; }
@media (max-width: 760px) { .ei-grow { grid-template-columns: minmax(0, 1fr); gap: 8px; padding: 14px 0; } }
#economy .ei-filters label, #states .ei-filters label { display: inline-grid; gap: 2px; font-size: 12px; color: #5f574c; }
.ei-erow { all: unset; cursor: pointer; color: inherit; }
.ei-erow:focus-visible { outline: 2px solid #b9563d; outline-offset: 2px; border-radius: 3px; }
.ei-evote tbody tr.on .ei-erow { color: #8f3b26; font-weight: 600; }
@media (max-width: 640px) {
  .ei-evote thead { display: none; }
  .ei-evote, .ei-evote tbody { display: block; width: 100%; }
  .ei-evote tbody tr { display: grid; grid-template-columns: minmax(0, 1fr) auto; grid-template-areas: "n t" "i i" "s s"; gap: 6px 12px; padding: 12px 8px; border-bottom: 1px solid #ddd2c0; }
  .ei-evote td { display: block; padding: 0; border: 0; min-width: 0; white-space: normal; }
  .ei-evote td:nth-child(1) { grid-area: n; font-size: 15px; }
  .ei-evote td:nth-child(2) { grid-area: i; }
  .ei-evote td:nth-child(3) { grid-area: s; }
  .ei-evote td.ei-eturn { grid-area: t; font-size: 13px; color: #3d362e; }
  .ei-evote td.ei-eturn::before { content: "Turnout "; color: #6e665a; }
  .ei-evbar, .ei-eseats { min-width: 0; }
  .ei-evb span { flex: 0 0 auto; text-align: left; }
  .ei-esq { max-width: none; }
}
.ei-hemi svg { display: block; width: 100%; height: auto; cursor: pointer; }
.ei-hemibig { font-family: var(--font-anthropic-serif); font-size: 30px; fill: #8f3b26; }
.ei-hemismall { font-size: 12px; fill: #4f483f; }
.ei-pvsum:empty { display: none; }
.ei-pvsum .ei-key i { width: 12px; height: 12px; }
.ei-hemi rect { transition: transform .9s cubic-bezier(.2, .7, .2, 1), fill .5s ease, opacity .3s ease; }
.ei-cut line { stroke: #8f3b26; stroke-width: 1.5; stroke-dasharray: 4 3; transition: transform .9s cubic-bezier(.2, .7, .2, 1); }
.ei-cutlab { font-size: 12px; fill: #8f3b26; transition: transform .9s cubic-bezier(.2, .7, .2, 1); }
.ei-ring { fill: none; stroke: #1f1a14; stroke-width: 1.5; pointer-events: none; }
@media (prefers-reduced-motion: reduce) { .ei-hemi rect, .ei-cut line, .ei-cutlab { transition: none !important; } }
.ei-rules { font-size: 13px; color: #3d362e; }
.ei-rules summary { cursor: pointer; color: #5f574c; }
.ei-rules dl { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; margin: 10px 0 0; }
.ei-rules dt { color: #1f1a14; font-weight: 600; }
.ei-rules dd { margin: 2px 0 0; }
.ei-srow { display: grid; grid-template-columns: 190px minmax(0, 1fr); gap: 6px 28px; padding: 18px 0; border-top: 1px solid #ddd2c0; }
.ei-srow:first-child { border-top: 0; padding-top: 4px; }
.ei-card.ei-src { max-width: 1040px; gap: 0; }
.ei-srow h3 { margin: 0; font-family: var(--font-anthropic-serif); font-weight: 400; font-size: 20px; color: #8f3b26; }
.ei-srow p { margin: 0 0 10px; max-width: 78ch; line-height: 1.55; }
.ei-srow p:last-child { margin-bottom: 0; }
@media (max-width: 640px) { .ei-srow { grid-template-columns: minmax(0, 1fr); } }
.ei-pnotes { margin-top: 12px; max-width: 72ch; }
'''

NAV = [('home', 'Home'), ('map', 'Map'), ('results', 'Results'), ('people', 'People'), ('families', 'Families'), ('booths', 'Booths'), ('economy', 'Economy'), ('states', 'States'), ('dev', 'Development'), ('govts', 'Governments'), ('sources', 'Sources')]
nav = ''.join(f'<button type="button" data-go="{i}" id="nav-{i}">{n}</button>' for i, n in NAV)

HTML = f'''<meta name="dash-one-writer">
<meta name="dash-form" content="freeform">
<style>{css}{CSS2}</style>
<div class="ei">
  <div class="ei-mast"><h1 class="ei-brand" id="title"><span class="ei-lamp" aria-hidden="true"></span>India Elections 2014–2026</h1><nav class="ei-nav" aria-label="Pages">{nav}</nav><button type="button" class="ei-magnet" id="ei-magnet" aria-label="Back to top" title="Back to top"><span aria-hidden="true">↑</span></button></div>
  {RIBBON}

{filters.replace('class="ei-filters" id="filters"', 'class="ei-filters" id="filters" data-for="results"')}
  <section class="ei-page" id="home">
    <div class="ei-hero"><h2 class="ei-big" id="parl-h">Parliament today</h2>
    <p class="ei-lead" id="parl-lead">The Lok Sabha has <b data-draw="parlstat" data-source="parlstats" data-field="ls_seats" data-row="0" class="ei-skel">&#8199;&#8199;&#8199;</b> seats and the Rajya Sabha <b data-draw="parlstat" data-source="parlstats" data-field="rs_seats" data-row="0" class="ei-skel">&#8199;&#8199;&#8199;</b>. The largest party is <b data-draw="parlstat" data-source="parlstats" data-field="ls_top" data-row="0" class="ei-skel">&#8199;&#8199;&#8199;</b> in the Lok Sabha, with <b data-draw="parlstat" data-source="parlstats" data-field="ls_top_n" data-row="0" class="ei-skel">&#8199;&#8199;&#8199;</b> seats, and <b data-draw="parlstat" data-source="parlstats" data-field="rs_top" data-row="0" class="ei-skel">&#8199;&#8199;&#8199;</b> in the Rajya Sabha, with <b data-draw="parlstat" data-source="parlstats" data-field="rs_top_n" data-row="0" class="ei-skel">&#8199;&#8199;&#8199;</b>.</p></div>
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
      <button type="button" data-go="results" id="door-results"><b>Results</b><span>{_NEL} sets of elections, every seat and every candidate</span></button>
      <button type="button" data-go="people" id="door-people"><b>People</b><span>Lok Sabha 2024 winners and runners-up, with what they declared</span></button>
      <button type="button" data-go="families" id="door-families"><b>Families</b><span>MPs whose parent or spouse also sat in Parliament, since 1952</span></button>
      <button type="button" data-go="booths" id="door-booths"><b>Booths</b><span>Delhi 2025, vote by polling station</span></button>
      <button type="button" data-go="economy" id="door-economy"><b>Economy</b><span>Income per state, beside the 2024 vote</span></button>
      <button type="button" data-go="states" id="door-states"><b>States</b><span>Every state on one map, measure by measure; choose one to zoom in</span></button>
      <button type="button" data-go="dev" id="door-dev"><b>Development</b><span>Electricity and roads in every state, ranked, beside its last election</span></button>
      <button type="button" data-go="govts" id="door-govts"><b>Governments</b><span>Who won the most seats in each state, and who formed the government</span></button>
    </div>
  </section>

  <section class="ei-page" id="map" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="map-h">Lok Sabha 2024, constituency map</h2></div>
    <div class="ei-filters">
      <div class="ei-seg" role="group" aria-label="Colour seats by"><button type="button" data-metric="party" aria-pressed="true" id="m-party">Winning party</button><button type="button" data-metric="margin" aria-pressed="false" id="m-margin">Winning margin</button><button type="button" data-metric="turnout" aria-pressed="false" id="m-turnout">Turnout</button><button type="button" data-metric="assets" aria-pressed="false" id="m-assets">Winner’s declared assets</button><button type="button" data-metric="cases" aria-pressed="false" id="m-cases">Winner’s pending criminal cases</button></div>
      <label>State or UT <select class="dash-select" data-draw="mapstate" aria-label="State or UT on the map" data-source="mapseats"></select></label>
      <label>Spotlight a party <select class="dash-select" data-draw="mapparty" aria-label="Spotlight a party" data-source="mapseats"></select></label>
    </div>
    <div class="ei-seg" role="group" aria-label="Highlight seats by winning margin" id="bands" hidden><span class="ei-k" style="align-self:center">Highlight:</span><button type="button" data-band="all" aria-pressed="true" id="b-all">All seats</button><button type="button" data-band="u2" aria-pressed="false" style="--c:#ff6b5e;--t:#161616" id="b-u2">Under 2%</button><button type="button" data-band="u5" aria-pressed="false" style="--c:linear-gradient(90deg,#ff6b5e 50%,#c4544f 50%);--t:#161616" id="b-u5">Under 5%</button><button type="button" data-band="b510" aria-pressed="false" style="--c:#6d788c;--t:#f4f4f2" id="b-510">5–10%</button><button type="button" data-band="b1020" aria-pressed="false" style="--c:#3566a8;--t:#f4f4f2" id="b-1020">10–20%</button><button type="button" data-band="o20" aria-pressed="false" style="--c:#1f3d6b;--t:#f4f4f2" id="b-o20">20% and over</button></div>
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
    <p class="ei-lead">Assets and criminal cases as each candidate declared them in their sworn affidavit to ECI. <b data-draw="pstat" data-source="pstats" data-field="read" data-row="0">—</b> of <b data-draw="pstat" data-source="pstats" data-field="total" data-row="0">—</b> people have a confirmed asset figure; <b data-draw="pstat" data-source="pstats" data-field="cases" data-row="0">—</b> have a case count, and <b data-draw="pstat" data-source="pstats" data-field="with_cases" data-row="0">—</b> of them declare at least one pending criminal case.</p>
    <details class="ei-rules ei-pnotes"><summary>How to read these figures</summary><dl>
      <dt>Assets</dt><dd>An amount is shown only when the same figure was read in two places in the affidavit.</dd>
      <dt>Pending cases</dt><dd>Charges or complaints not yet decided, not findings of guilt.</dd>
      <dt>Convictions</dt><dd>As the candidate declared them; they can include small fines or cases under appeal.</dd>
      <dt>Blanks</dt><dd>A blank means the figure could not be read, never that it is zero. About half the affidavits are handwritten or in a regional language.</dd>
      <dt>Posts and activities</dt><dd>From winners’ own profiles on Parliament’s site.</dd>
      <dt>Web search</dt><dd>It has covered mainly winners whose profile lists a business, and only outlets open to the search tool. A blank report is not a finding of no links.</dd>
    </dl></details></div>
    <div class="ei-filters"><label>State or UT <select class="dash-select" data-draw="pstate" aria-label="State or UT for people" data-source="people"></select></label>
      <label>Result <select class="dash-select" id="presult" aria-label="Result"><option value="">Both</option><option>Won</option><option>Runner-up</option></select></label>
      <label>Search <input class="ei-input" id="psearch" type="search" placeholder="Name, seat or party"></label>
      <span class="ei-k"><span data-draw="pshown">—</span> people match</span></div>
    <section class="ei-card" id="people-table"><div class="ei-scroll"><table class="ei-table" data-source="people" data-row-key="id"><thead><tr>
      <th data-field="candidate"><button class="ei-psort" type="button" data-sort="candidate">Name <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="candidate">—</span></button></th><th data-field="constituency"><button class="ei-psort" type="button" data-sort="constituency">Seat <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="constituency">—</span></button></th><th data-field="party"><button class="ei-psort" type="button" data-sort="party">Party <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="party">—</span></button></th><th data-field="result">Result</th><th class="ei-n" data-field="age"><button class="ei-psort" type="button" data-sort="age">Age <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="age">—</span></button></th><th class="ei-n" data-field="vote_share"><button class="ei-psort" type="button" data-sort="vote_share">Vote share % <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="vote_share">—</span></button></th><th class="ei-n" data-field="assets"><button class="ei-psort" type="button" data-sort="assets">Own assets, ₹ <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="assets">—</span></button></th><th class="ei-n" data-field="liabilities"><button class="ei-psort" type="button" data-sort="liabilities">Own liabilities, ₹ <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="liabilities">—</span></button></th><th class="ei-n" data-field="spouse_assets"><button class="ei-psort" type="button" data-sort="spouse_assets">Spouse’s assets, ₹ <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="spouse_assets">—</span></button></th><th class="ei-n" data-field="cases_pending"><button class="ei-psort" type="button" data-sort="cases_pending">Pending criminal cases <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="cases_pending">—</span></button></th><th class="ei-n" data-field="cases_convicted"><button class="ei-psort" type="button" data-sort="cases_convicted">Convictions <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="cases_convicted">—</span></button></th><th data-field="profession">Profession (Parliament)</th><th class="ei-n" data-field="posts_now"><button class="ei-psort" type="button" data-sort="posts_now">Current posts <span class="ei-arrow" aria-hidden="true" data-draw="parrow" data-col="posts_now">—</span></button></th><th data-field="posts_list">Which posts</th><th data-field="activities">Organisations and social activity (own words)</th><th data-field="contracts">Declared government contracts</th><th data-field="reports">Cited reports</th><th data-field="web_search">Web search</th><th data-field="affidavit">Affidavit</th>
    </tr></thead><tbody data-draw="pbody"></tbody></table></div><p><button class="ei-btn" type="button" id="pmore">Show 50 more</button></p></section>
    <p class="ei-foot">Relatives are not named. Tenders are not matched by name, because a shared name can attach a contract to the wrong person.</p>
  </section>

  <section class="ei-page" id="families" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="families-h">Families in Parliament</h2>
    <p class="ei-lead">Sitting MPs whose father, mother or spouse was also a member of the Lok Sabha or the Rajya Sabha, since 1952. Every link is checked against a published source, named in the page.</p></div>
    <p class="ei-note" id="families-wait">Loading the family network…</p>
    <iframe id="families-frame" class="ei-famframe" title="Network of MPs by party, with their parents and spouses who also sat in Parliament" hidden></iframe>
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

  <section class="ei-page" id="economy" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="econ-h">How rich each state is, and how it voted</h2>
    <p class="ei-lead">Income per person (net state domestic product per head) from the Reserve Bank of India’s Handbook of Statistics on Indian Economy, 2025-26, set beside the 2024 Lok Sabha result in each state.</p></div>
    <div class="ei-filters"><label>Year, for every chart below <select class="dash-select" data-draw="eyear" aria-label="Year, for every chart below" data-source="state_economy"></select></label>
      <div class="ei-seg" role="group" aria-label="Prices"><button type="button" data-eprice="current" aria-pressed="true" id="e-cur">Current prices</button><button type="button" data-eprice="constant" aria-pressed="false" id="e-con">Constant 2011-12 prices</button></div></div>
    <p class="ei-note">To colour the states by one measure at a time and zoom in on any state, see <button type="button" class="ei-link" data-go="states">States</button>.</p>
    <section class="ei-card" id="econ-map"><h3 class="ei-h2">States by party, income and turnout</h3><p class="ei-note" data-draw="econnote" data-source="state_economy">—</p>
      <div class="ei-filters"><div class="ei-seg" role="group" aria-label="Colour the states by"><button type="button" data-ecolor="party" aria-pressed="true" id="ec-party">Party with most seats, 2024</button><button type="button" data-ecolor="income" aria-pressed="false" id="ec-income">Income heat</button><button type="button" data-ecolor="turnout" aria-pressed="false" id="ec-turnout">Turnout, 2024</button></div>
        </div>
      <div class="ei-mapgrid ei-emapgrid" data-source="state_economy seats shapes"><div><div class="ei-key" data-draw="emapkey"></div><div class="ei-econ ei-emap" data-draw="emap"></div></div><aside class="ei-eside" data-draw="eside" aria-live="polite" aria-label="The chosen state"></aside></div>
      <p class="ei-note ei-efoot" data-draw="econfoot" data-source="state_economy">—</p></section>
    <section class="ei-card" id="econ-vote"><h3 class="ei-h2">Richer states, and who they voted for</h3><p class="ei-etake" data-draw="escatnote" data-source="state_economy seats">—</p><p class="ei-note">One dot per state. Across: income per person. Up: 2024 turnout. Colour: party with most seats (grey for others or a tie). Size: seats.</p>
      <div class="ei-econ" data-draw="escatter" data-source="state_economy seats"></div></section>
    <section class="ei-card" id="econ-trend"><h3 class="ei-h2">How income per person has grown since 2011-12</h3><div data-draw="etrendnote" data-source="state_economy">—</div>
      <div class="ei-filters"><label>State <select class="dash-select" data-draw="etrendpick" aria-label="State to follow" data-source="state_economy"></select></label><button type="button" class="ei-btn" data-draw="etrendall" data-source="state_economy"></button></div>
      <div class="ei-key"><span><i style="background:#1f1a14"></i>Dark line: the state you chose</span><span><i style="background:#8f3b26"></i>Red dashed line: India average</span><span><i style="background:#6e665a"></i>Dotted line: the year chosen at the top</span></div>
      <div class="ei-econ" data-draw="etrend" data-source="state_economy"></div>
      <p class="ei-note">2011-12 base year only: RBI’s older series are on other base years and are not comparable, so they are not joined on. The latest years are early estimates.</p></section>
    <section class="ei-card" id="econ-grow"><h3 class="ei-h2">Which states have the biggest economies, and which are growing fastest</h3>
      <div data-draw="egrownote" data-source="state_economy">—</div>
      <div class="ei-key"><span><i style="background:#2f9e8f"></i>Fast: 7% a year or more</span><span><i style="background:#b07f00"></i>Steady: 5% to 7%</span><span><i style="background:#c8452f"></i>Slow: under 5%</span><span><i style="background:#5b9fd6"></i>Bar: size of the economy, against the biggest</span></div>
      <div class="ei-scroll"><table class="ei-table ei-egrow"><thead><tr data-draw="egrowhead" data-source="state_economy"></tr></thead><tbody data-draw="egrow" data-source="state_economy"></tbody></table></div>
      <p class="ei-note">The economy here is the state’s income (net state domestic product) from the Reserve Bank of India, with inflation taken out (constant 2011-12 prices), so growth is real growth. Click a column heading to sort, or a state to follow it on this page. Last state election: the year of the latest assembly election on this site and who formed the government after it. Every state also voted in the 2024 Lok Sabha election.</p></section>
    <section class="ei-card" id="econ-rank"><h3 class="ei-h2">Where each state’s income comes from</h3>
      <div data-draw="eranknote" data-source="state_economy">—</div>
      <div class="ei-key"><span><i style="background:#33a862"></i>Farming: crops, livestock, forests, fishing</span><span><i style="background:#3a86d6"></i>Industry: mining, factories, electricity, gas, water</span><span><i style="background:#d97a2c"></i>Construction</span><span><i style="background:#9b70e6"></i>Services: trade, hotels, transport, banking, property, government</span></div>
      <div class="ei-filters ei-sortrow" data-draw="erankhead" data-source="state_economy"></div>
      <div class="ei-scroll"><table class="ei-table ei-erank"><thead><tr><th>State</th><th>How its income splits (each bar adds up to 100%)</th><th>Biggest source</th><th class="ei-srank">Rank</th></tr></thead><tbody data-draw="erank" data-source="state_economy"></tbody></table></div>
      <p class="ei-note">Shares of net state value added, from the Reserve Bank of India. A share is shown on the bar when it is 9% or more; hover over any part for its exact figure. Click a state to follow it on this page.</p></section>
    <section class="ei-card" id="econ-table"><h3 class="ei-h2">State by state</h3><p class="ei-note">Richest first. Each square is one Lok Sabha seat won in 2024, in party colours. Choose a state to follow it on this page.</p>
      <div class="ei-scroll"><table class="ei-table ei-evote"><thead><tr><th>State or UT</th><th>Income per person (× India)</th><th>Lok Sabha seats won, 2024</th><th class="ei-n">Turnout</th></tr></thead><tbody data-draw="evote" data-source="state_economy seats"></tbody></table></div>
      <p><button class="ei-btn" type="button" id="evmore" data-draw="evmore" data-source="state_economy seats"></button></p></section>
  </section>

  <section class="ei-page" id="states" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="states-h">States, measure by measure</h2>
    <p class="ei-lead">Every state and union territory on one map, coloured by the measure you choose. Choose a state to zoom in and see all its figures together.</p></div>
    <div class="ei-filters"><label>Year, for income figures <select class="dash-select" data-draw="eyear2" aria-label="Year, for income figures" data-source="state_economy"></select></label>
      <div class="ei-seg" role="group" aria-label="Prices"><button type="button" data-eprice="current" aria-pressed="true">Current prices</button><button type="button" data-eprice="constant" aria-pressed="false">Constant 2011-12 prices</button></div></div>
    <section class="ei-card" id="econ-mix"><h3 class="ei-h2">Colour the map</h3>
      <p class="ei-note">Choose what to colour the states by. Choose a state to zoom in and see all its figures, colour-coded.</p>
      <div class="ei-filters"><label>Colour the map by <select class="dash-select" data-draw="eindpick" aria-label="Colour the map by" data-source="state_economy seats"></select></label></div>
      <div class="ei-econ" data-draw="eindmap" data-source="state_economy seats shapes"></div>
      <p class="ei-note">Shares of income are of net value added, in the year and at the prices chosen above. Farming is agriculture, livestock, forestry and fishing; Industry is mining, manufacturing, and electricity, gas and water; Services is trade, hotels, transport, communication, finance, real estate, public administration and other services. The latest years are early estimates; where a state has not reported the chosen year, its latest year is used and marked. State borders are approximate.</p></section>
  </section>

  <section class="ei-page" id="dev" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="dev-h">How developed is each state?</h2>
    <p class="ei-lead">Official figures on how each state is doing, from electricity and factories to health, budgets and crime, compared with India and with each state’s last election. Choose a topic.</p></div>
    <div id="dev-bar" class="ei-devbar" hidden><button type="button" class="ei-btn ei-devback">← All topics</button><h2 class="ei-big"></h2>
      <div class="ei-devsteps"><button type="button" class="ei-btn ei-devstep"></button><button type="button" class="ei-btn ei-devstep"></button></div></div>
    <div id="dev-filter" class="ei-filters ei-devfilter" hidden></div>
    <div id="dev-home"></div>
    <section class="ei-card" id="dev-score"><h3 class="ei-h2">Scorecard: how each state does, section by section</h3>
      <div data-draw="dstory">—</div>
      <h4 class="ei-igrp">Every state, area by area</h4>
      <div class="ei-key ei-gkey"><span><i style="background:#2f9e8f"></i>Strong: 67–100</span><span><i style="background:#b07f00"></i>Middling: 34–66</span><span><i style="background:#c8452f"></i>Weak: 0–33</span><span><b style="color:#2f9e8f">▲</b> better / <b style="color:#c8452f">▼</b> worse since the last assembly election</span></div>
      <div class="ei-filters"><label>Sort by <select class="dash-select" data-draw="dscoresort" aria-label="Sort the scorecard by"></select></label><button type="button" class="ei-btn" id="dscoredir"></button></div>
      <p class="ei-note">Each score is a position out of 100 among all states: 100 is the best, 0 the worst. Click a state for its full story in figures; click a heading to sort.</p>
      <div class="ei-scroll"><table class="ei-table ei-egrow ei-dscore"><thead><tr data-draw="dscorehead"></tr></thead><tbody data-draw="dscore"></tbody></table></div>
      <p><button class="ei-btn" type="button" data-draw="dscoremore"></button></p>
      <details class="ei-dhow"><summary>How the scores are worked out</summary>
      <p class="ei-note">This is this site’s own index, not an official one. For each of the 19 measures, every state gets a position from 100 (best of all states) to 0 (worst); for measures where lower is better, such as infant deaths, debt or crime, the lowest figure counts as best. A section score is the average position on that section’s measures, given only when the state has at least half of them. The overall score is the average of the section scores, given only when the state has at least four of the six; every section counts the same. Positions show how a state compares with the others, not whether it has met any target, so a score can fall even when the state improved, if others improved faster.</p>
      <p class="ei-note">“Since its last election” compares the last figure from before each state’s most recent assembly election with the latest figure, measure by measure; a change of less than 2% either way counts as no change. Many things other than the state government shape these figures, and the latest figures often trail the election by a year or more, so read this as what has happened during the term, not as proof of who caused it. Where a state voted in 2025 or 2026 there are not yet figures from after the election.</p></details></section>
    <section class="ei-card" id="dev-card"><h3 class="ei-h2">State report card</h3>
      <div class="ei-filters"><label>State <select class="dash-select" data-draw="dcardpick" aria-label="State for the report card"></select></label></div>
      <div data-draw="dcard" aria-live="polite"></div>
      <p class="ei-note">Last 5 years: the average yearly change over about five years, for measures with figures for at least two years in that span: Improving or Worsening if it moved by more than 1% a year the good or bad way, otherwise Flat. The small line shows those years.</p></section>
    <section class="ei-card" id="dev-scat"><h3 class="ei-h2">Compare two measures</h3>
      <div class="ei-filters"><label>Across <select class="dash-select" data-draw="dscatx" aria-label="Measure across the chart"></select></label><label>Up <select class="dash-select" data-draw="dscaty" aria-label="Measure up the chart"></select></label></div>
      <p class="ei-etake" data-draw="dscatnote">—</p>
      <div class="ei-key" data-draw="dscatkey"></div>
      <div class="ei-econ" data-draw="dscat"></div>
      <p class="ei-note">Each dot is a state, coloured by the party that formed its government after the last assembly election. Hover for the figures; click for the report card. Dashed lines mark India.</p></section>
    <section class="ei-card" id="dev-map"><h3 class="ei-h2">Colour the map</h3>
      <p class="ei-note">Choose a score or a measure to colour the states by. Choose a state to zoom in and see all its figures. The same map is on the States page.</p>
      <div class="ei-filters"><label>Colour the map by <select class="dash-select" data-draw="eindpick" aria-label="Colour the map by" data-source="state_economy seats"></select></label></div>
      <div class="ei-econ" data-draw="eindmap" data-source="state_economy seats shapes"></div>
      <p class="ei-note">State borders are approximate.</p></section>
    <section class="ei-card" id="dev-party"><h3 class="ei-h2">Average scores by ruling party and alliance</h3>
      <p class="ei-note">The average overall and section scores of the states each party or alliance governs. Hover over the number of states to see which. States differ in size, history and starting point, and many have changed hands over the years these figures cover, so these averages describe where each party governs now; they do not measure how well it governs.</p>
      <div data-draw="dparty"></div></section>
    <section class="ei-card" id="dev-infra"><h3 class="ei-h2">Electricity and roads</h3>
      <div data-draw="infranote">—</div>
      <div class="ei-key ei-gkey"><span><i style="background:#2f9e8f"></i>Above India: 1.25 times India’s figure or more</span><span><i style="background:#b07f00"></i>Near India</span><span><i style="background:#c8452f"></i>Below India: under 0.75 times</span></div>
      <p class="ei-note">“2.8×” means 2.8 times the India figure. Growth groups: Fast is 6% a year or more, Steady 3–6%, Slow under 3%. Click a heading to sort; click a state to follow it on the Economy pages too.</p>
      <div class="ei-scroll"><table class="ei-table ei-egrow ei-infra"><thead><tr data-draw="infrahead"></tr></thead><tbody data-draw="infra"></tbody></table></div>
      <p class="ei-note">Electricity per person is the power a state actually got in the year (kWh, also called units), divided by its people; “did supply meet demand” compares what it got with what it needed. Roads are all roads (national and state highways, district, rural, urban and project roads) at the end of March. Road density is km of road per 100 sq km of the state’s area (Census 2011). Telangana and Andhra Pradesh are split by their 2011 districts, so the 2014 move of seven mandals from Khammam to Andhra Pradesh is not reflected; Jammu &amp; Kashmir uses the area India administers. “Per lakh people” uses the population behind RBI’s own income figures for that year. Big jumps in a state’s road length can come from roads being counted differently, not only from new building.</p>
      <p class="ei-note">Source: RBI, Handbook of Statistics on Indian States 2025-26, Tables 134–137 (from the Central Electricity Authority) and Table 142 (from the Ministry of Road Transport and Highways); people from Tables 19 and 23. Area: Census of India 2011, Table A-01 (Office of the Registrar General &amp; Census Commissioner). Election years: this site’s ECI data.</p></section>
    <section class="ei-card" id="dev-industry"><h3 class="ei-h2">Factories and manufacturing</h3>
      <div data-draw="indnote">—</div>
      <div class="ei-key ei-gkey"><span><i style="background:#2f9e8f"></i>Above India: 1.25 times India’s figure or more</span><span><i style="background:#b07f00"></i>Near India</span><span><i style="background:#c8452f"></i>Below India: under 0.75 times</span></div>
      <p class="ei-note">Growth in factory jobs: Fast is 5% a year or more, Steady 2–5%, Slow under 2% (or falling). Click a heading to sort.</p>
      <div class="ei-scroll"><table class="ei-table ei-egrow ei-infra"><thead><tr data-draw="indhead"></tr></thead><tbody data-draw="ind"></tbody></table></div>
      <p class="ei-note">Factories, workers: registered factories covered by the Annual Survey of Industries, which counts units with 10 or more workers using power (20 or more without); small and household units are not included. Workers per lakh people uses the population behind RBI’s own income figures for the same year. Manufacturing’s share is manufacturing’s gross value added as a share of the state’s total, at current prices; the India figure adds up the states with figures.</p>
      <p class="ei-note">Source: RBI, Handbook of Statistics on Indian States 2025-26, Tables 116 and 122 (from the Annual Survey of Industries, MoSPI) and Tables 25 and 33 (state accounts); people from Tables 19 and 23. Election years: this site’s ECI data.</p></section>
    <section class="ei-card" id="dev-health"><h3 class="ei-h2">Health</h3>
      <div data-draw="healthnote">—</div>
      <div class="ei-key ei-gkey"><span><i style="background:#2f9e8f"></i>Better: better than India</span><span><i style="background:#b07f00"></i>Near: close to India</span><span><i style="background:#c8452f"></i>Worse: worse than India</span></div>
      <p class="ei-note">“0.5×” means half the India figure; for deaths, lower is better. Life expectancy: within 2 years of India counts as near. Click a heading to sort (first click puts the best first). “1st of 35” is the best place.</p>
      <div class="ei-scroll"><table class="ei-table ei-egrow ei-infra"><thead><tr data-draw="healthhead"></tr></thead><tbody data-draw="health"></tbody></table></div>
      <p class="ei-note">Source: RBI, Handbook of Statistics on Indian States 2025-26, Tables 4, 5 and 7, from the Registrar General’s Sample Registration System (infant deaths 2024; maternal deaths 2022-24; life expectancy 2020-24, both sexes). The survey reports maternal deaths and life expectancy only for the larger states, and the small states’ and UTs’ infant-death figures come from small samples, so they can swing from year to year. Election years: this site’s ECI data.</p></section>
    <section class="ei-card" id="dev-jobs"><h3 class="ei-h2">Jobs, poverty and school</h3>
      <div data-draw="jobsnote">—</div>
      <div class="ei-key ei-gkey"><span><i style="background:#2f9e8f"></i>Better: better than India</span><span><i style="background:#b07f00"></i>Near: close to India</span><span><i style="background:#c8452f"></i>Worse: worse than India</span></div>
      <p class="ei-note">For unemployment and poverty, lower is better; for enrolment, higher is better. Click a heading to sort (first click puts the best first).</p>
      <div class="ei-scroll"><table class="ei-table ei-egrow ei-infra"><thead><tr data-draw="jobshead"></tr></thead><tbody data-draw="jobs"></tbody></table></div>
      <p class="ei-note">Unemployment: people aged 15 and over who want work and have none, per 1,000 in the labour force, usual status (Periodic Labour Force Survey, MoSPI, 2025). Multidimensional poverty: share of people deprived in a third or more of 12 measures of health, education and living standards (NITI Aayog, from NFHS-5, 2019-21). Enrolment: gross enrolment ratio for classes 9–12, which can pass 100% when older or younger pupils are enrolled (UDISE+, Ministry of Education, 2025-26).</p>
      <p class="ei-note">Source: RBI, Handbook of Statistics on Indian States 2025-26, Tables 8, 9, 10 and 1. Election years: this site’s ECI data.</p></section>
    <section class="ei-card" id="dev-budget"><h3 class="ei-h2">State budgets: borrowing, debt and spending</h3>
      <div data-draw="budgetnote">—</div>
      <div class="ei-key ei-gkey"><span><i style="background:#2f9e8f"></i>Better</span><span><i style="background:#b07f00"></i>Near</span><span><i style="background:#c8452f"></i>Worse</span></div>
      <p class="ei-note">Fiscal deficit: Better is within the 3% of GSDP limit most states set in their fiscal responsibility laws, Near is 3–4%, Worse is above 4%. Debt: Better is 25% of GSDP or less, Near 25–35%, Worse above 35% (this site’s grouping; the 2017 FRBM review committee suggested 20% for states). Spending columns are compared with all states together. Click a heading to sort (first click puts the best first).</p>
      <div class="ei-scroll"><table class="ei-table ei-egrow ei-infra"><thead><tr data-draw="budgethead"></tr></thead><tbody data-draw="budget"></tbody></table></div>
      <p class="ei-note">All figures are 2023-24 accounts, the latest audited year; GSDP is at current prices. Fiscal deficit is what a state borrowed to cover the gap between its spending and its income in the year. Debt is total outstanding liabilities at the end of March 2024. “Building assets” is capital outlay (roads, buildings, irrigation, power and so on), not loans or debt repayment. Social spending covers education, health, water and sanitation, housing, welfare of weaker sections, nutrition and other social services; per person uses the population behind RBI’s income figures. Union territories without their own legislature are not in RBI’s state budget tables.</p>
      <p class="ei-note">Source: RBI, Handbook of Statistics on Indian States 2025-26, Tables 160, 170, 171 and 172 (from RBI’s State Finances: A Study of Budgets) and Table 21 (GSDP). Election years: this site’s ECI data.</p></section>
    <section class="ei-card" id="dev-crime"><h3 class="ei-h2">Crime</h3>
      <div data-draw="crimenote">—</div>
      <div class="ei-key ei-gkey"><span><i style="background:#2f9e8f"></i>Better: under 0.75 times India’s rate</span><span><i style="background:#b07f00"></i>Near India</span><span><i style="background:#c8452f"></i>Worse: 1.25 times or more</span></div>
      <p class="ei-note">Lower is better. Click a heading to sort (first click puts the lowest first).</p>
      <div class="ei-scroll"><table class="ei-table ei-egrow ei-infra"><thead><tr data-draw="crimehead"></tr></thead><tbody data-draw="crime"></tbody></table></div>
      <p class="ei-note">Rates are cases registered in 2024 per lakh people, using NCRB’s mid-year population projections; crimes against women are per lakh women, and crimes against Scheduled Castes per lakh SC people as counted in the 2011 Census, which is out of date. Where a state had fewer than 20 cases against Scheduled Castes the rate is not shown. NCRB itself cautions that states with online or easier registration of complaints can show higher figures, so rates are not a straight measure of how safe a state is.</p>
      <p class="ei-note">Source: National Crime Records Bureau, Crime in India 2024, Tables 1A.1, 1A.2 and 3A.1 (Volume I) and 7A.1 (Volume II). Election years: this site’s ECI data.</p></section>
    <section class="ei-card" id="dev-local"><h3 class="ei-h2">Gram Panchayats and Municipal Corporations</h3>
      <p class="ei-lsub">Where village councils and city governments get their money, and what they spend it on. Figures from the Reserve Bank of India.</p>
      <div class="ei-lfind" data-draw="lfind"></div>
      <p class="ei-luse"><b>Use it to</b> see how much your local bodies depend on grants, compare your state with its neighbours, and ask your Gram Sabha or city council about local taxes and fees.</p>
      <div class="ei-lctl" data-draw="lctl"></div>
      <div class="ei-lcard" data-draw="lcard"></div>
      <p class="ei-lsay" data-draw="lsay"></p>
      <div data-draw="lchart"></div>
      <details class="ei-rules ei-lmore"><summary>Maps and full tables</summary>
      <div class="ei-key ei-gkey"><span><i style="background:#2f9e8f"></i>Better</span><span><i style="background:#b07f00"></i>Near</span><span><i style="background:#c8452f"></i>Worse</span></div>
      <p class="ei-note">Only the own-revenue columns are compared with India: Better is 1.2 times India’s share or more, Worse is 0.8 times or less. Click a heading to sort.</p>
      <h3 class="ei-h3">Gram Panchayats, 2024-25</h3>
      <div data-draw="gpannote">—</div>
      <div data-draw="gpanmap"></div>
      <div class="ei-scroll"><table class="ei-table ei-egrow ei-infra"><thead><tr data-draw="gpanhead"></tr></thead><tbody data-draw="gpan"></tbody></table></div>
      <h3 class="ei-h3">Municipal Corporations, 2021-22 (Accounts)</h3>
      <div data-draw="muninote">—</div>
      <div data-draw="munimap"></div>
      <div class="ei-scroll"><table class="ei-table ei-egrow ei-infra"><thead><tr data-draw="munihead"></tr></thead><tbody data-draw="muni"></tbody></table></div>
      </details>
      <details class="ei-rules"><summary>About these figures</summary>
      <p class="ei-note">Gram Panchayats: averages per Gram Panchayat for 2024-25, provisional, from a fixed panel of 2.25 lakh Gram Panchayats (RBI’s note); not state totals, and not per villager, since Gram Panchayats differ in size. Own money is Own Source Revenue: own tax revenue (such as property tax) and own non-tax revenue (fees and charges). Where RBI gives no Grants from State, that part is shown in grey. 25 states have figures.</p>
      <p class="ei-note">Municipal Corporations: large cities only, not municipal councils or nagar panchayats. 2021-22 is the latest year of audited Accounts; later years are estimates. Own money is Own Revenue (Own Tax plus Own Non-Tax Revenue). Salaries and pensions are Establishment Expenditure, as a share of Revenue Expenditure.</p>
      <p class="ei-note">Sources: Reserve Bank of India, Panchayati Raj Institutions, Appendix I (Total Receipts of Gram Panchayats) and Appendix II (Total Expenditure of Gram Panchayats), from Ministry of Panchayati Raj data and RBI staff estimates; Reserve Bank of India, Report on Municipal Finances, November 2024, Statements 1, 3, 4, 5, 7 and 8.</p></details></section>
  </section>

  <section class="ei-page" id="govts" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="govts-h">Most seats, and who governs</h2>
    <p class="ei-lead">For each of the 31 states and union territories with an elected assembly: the party that won the most seats at the latest election, the party that formed the government after it, and the Chief Minister now.</p></div>
    <section class="ei-card" id="govts-sum"><div data-draw="govhead"></div></section>
    <section class="ei-card" id="govts-list"><h3 class="ei-h2">State by state</h3>
      <div class="ei-filters"><div data-draw="govally"></div><label>Order <select class="dash-select" data-draw="govsort" aria-label="Order the states"></select></label></div>
      <p class="ei-note">Each bar is every seat in the assembly: the largest party first, then the governing party where that is a different one. The red line is the majority mark, more than half of the elected seats.</p>
      <ol class="ei-glist" data-draw="govlist"></ol>
      <p class="ei-note">Seats: this site’s ECI results. Governments and Chief Ministers: Anantam IAS, “Chief Ministers of India”, as of July 2026 (page updated 3 Sep 2026). The date is the start of the Chief Minister’s continuous time in office, so a re-swearing after a new election does not reset it. A Chief Minister’s party is shown, not the whole coalition. Alliances follow the same page.</p></section>
  </section>

  <section class="ei-page" id="sources" hidden>
    <div class="ei-hero"><h2 class="ei-big" id="sources-h">Where the numbers come from</h2>
    <p class="ei-lead">Each block names the official source behind a page, with a link, and what to keep in mind when reading its figures.</p></div>
    <section class="ei-card ei-src" id="method">
      <div class="ei-srow"><h3>Results</h3><div><p><a href="https://www.eci.gov.in/statistical-reports">ECI statistical reports</a>, prepared by ECI for academic and research purposes from Index Card data. The statutory forms held by Returning Officers are final. For the 16 assembly elections of 2022 and 2023 only ECI’s “Detailed Results” report is used: turnout there is valid votes plus NOTA over electors, with no split by gender, and five of those files (Goa, Manipur, Punjab, Uttar Pradesh, Uttarakhand) do not mark SC and ST seats, so reservation is left blank. Meghalaya 2023 lists NOTA votes for one seat only; its state total is 14,680 votes higher than its seats add up to. The Lok Sabha elections of 2019 and 2014 come from ECI’s statistical reports for those years, saved by hand because ECI’s archive site does not allow automated download. ECI’s 2014 spreadsheet of detailed results leaves out Odisha and Chhattisgarh, so those 32 seats were read from the PDF of the same report, and each seat adds up to its printed total. For 2014, electors are taken from ECI’s seat summaries, which add up to its national total; its turnout table differs by 13,039 electors across 77 seats. ECI’s 2019 count of deposits lost includes NOTA votes in the one-sixth test, so it shows one more lost deposit (Congress, Fatehpur Sikri) than this site.</p><p>Vote share excludes NOTA. Seats won unopposed (Surat in 2024 and ten in Arunachal Pradesh in 2024) count as seats, but not in turnout, margins, NOTA or deposits. A deposit is lost at one-sixth of valid votes or less, unless the candidate won. Parties are counted singly, not as alliances. Two Maharashtra parties share the abbreviation BTJSP. West Bengal 2026 includes AC 144 (Falta). Bye-elections are grouped by year.</p></div></div>
      <div class="ei-srow"><h3>Booths</h3><div><p>Form 20 result sheets for the Delhi Assembly election of 2025, from the <a href="https://www.ceodelhi.gov.in/PSWiseVotersAss2025.aspx">Chief Electoral Officer, Delhi</a>. Most sheets are scans and were read by software. A row is kept only if its votes fit its printed total, and a seat only if its party shares agree with ECI’s within 1.5 points. Booths where a main party had fewer than ten votes are often missing from scanned seats. Independents are not shown separately.</p></div></div>
      <div class="ei-srow"><h3>People</h3><div><p>Affidavits on <a href="https://affidavit.eci.gov.in/">ECI’s affidavit portal</a>. Figures are self-declared and have not been audited. Net worth is the candidate’s own movable plus immovable assets, shown only when the same amount appears twice in the affidavit; liabilities are shown separately. Criminal case counts are read from the affidavit’s summary (items 5 and 6 of Part B). Handwritten and regional-language affidavits often cannot be read by software and are left blank. Home addresses, PAN numbers and relatives’ names are not kept.</p></div></div>
      <div class="ei-srow"><h3>Posts and organisations</h3><div><p>Member profiles on <a href="https://sansad.in/ls/members">Digital Sansad</a>. Current posts are those Parliament lists with no end date. Wayanad is blank because Parliament now lists the by-election winner.</p></div></div>
      <div class="ei-srow"><h3>Parliament</h3><div><p>Current members of both Houses from the member lists on <a href="https://sansad.in/ls/members">Digital Sansad (Lok Sabha)</a> and <a href="https://sansad.in/rs/members">Digital Sansad (Rajya Sabha)</a>, with vacancies counted against 543 and 245 seats. Party names follow Parliament’s lists, with one spelling per party across both Houses. Recorded votes are divisions only: most bills pass by voice vote, which records no names. Each division is read from the House’s own printed debate, linked beside it, and its names are shown only when they add up to the printed Ayes and Noes (or to the count printed at the head of each list, where the Chair’s count was later corrected or was read out in Hindi). Where they do not, the vote is shown with the Chair’s totals only, marked “totals only”, and no names. So far these are Rajya Sabha divisions from 2000 to 2025 and 159 Lok Sabha divisions on 34 bills from 2009 to 2025, mostly Constitution (Amendment) Bills, which always go to a division, along with the Lok Sabha’s votes on other bills that the Rajya Sabha also divided on. For the Lok Sabha, a member’s party comes from the member list of that Lok Sabha. The chart shows the members who voted that day, former members included; seats left over did not vote. Party is each member’s party now, as listed on Digital Sansad, which keeps no party history: a member who has since changed party appears under the new party. A few printed names are not yet matched to a member and are shown as Unknown. The ruling party is drawn on the right, from a short list of party sides kept with the data. The line on each chart is the votes needed: a simple majority of members present and voting, or for a Constitution amendment the larger of a majority of the full House and two-thirds of those present and voting.</p></div></div>
      <div class="ei-srow"><h3>Economy</h3><div><p>State figures from the Reserve Bank of India’s <a href="https://rbi.org.in/Scripts/AnnualPublications.aspx?head=Handbook%20of%20Statistics%20on%20Indian%20Economy">Handbook of Statistics on Indian Economy</a>, 2025-26 edition (Tables 6 to 10), which takes them from the National Statistics Office. Income per person is net state domestic product per person; India’s figure is net national income per person. Only the 2011-12 base year is shown: figures on older base years are measured differently and are not comparable. Blank cells in RBI’s tables are left blank, never counted as zero. Jammu &amp; Kashmir from 2019-20 is the Union Territory only, without Ladakh.</p></div></div>
      <div class="ei-srow"><h3>Gram Panchayats and Municipal Corporations</h3><div><p>Reserve Bank of India, Panchayati Raj Institutions: Appendix I (Total Receipts of Gram Panchayats) and Appendix II (Total Expenditure of Gram Panchayats), 2022-23 to 2024-25, from Ministry of Panchayati Raj data and RBI staff estimates. Reserve Bank of India, Report on Municipal Finances, November 2024: Statements 1, 3 and 8, Municipal Corporations, 2019-20 to 2023-24. Both downloaded from RBI’s website by hand.</p></div></div>
      <div class="ei-srow"><h3>Governments</h3><div><p>Who is Chief Minister, their party, the date they took office, the mid-term changes in Bihar, Karnataka and Manipur, and the alliance grouping (NDA 22, Congress-led bloc 6, neither 3) come from <a href="https://anantamias.com/chief-ministers-of-india-list/">Anantam IAS, “Chief Ministers of India”</a>, which lists them as they stood in July 2026 (updated 3 September 2026; read 9 December 2026). This is a secondary source, not an official record. The party that formed each government was checked against this site’s ECI results: in 30 of 31 it is the party with the most seats; in Bihar 2025 it is the JD(U), with the second most. Majorities are counted on elected seats only.</p></div></div>
      <div class="ei-srow"><h3>Map</h3><div><p><a href="https://github.com/shijithpk/2024_maps_supplement">2024 maps supplement</a> (public domain), based on <a href="https://github.com/datameet/maps">DataMeet</a>, simplified.</p></div></div>
    </section>
  </section>
</div>
<script>
{js}
const $$ = (q) => document.querySelectorAll(q);
const PAGES = ['home', 'map', 'results', 'people', 'families', 'booths', 'economy', 'states', 'dev', 'govts', 'sources'];
function go(p, quiet) {{
  if (!PAGES.includes(p)) p = 'home';
  $$('.ei-page').forEach((s) => {{ s.hidden = s.id !== p; }});
  $$('#filters').forEach((f) => {{ f.hidden = !(f.dataset.for || '').split(' ').includes(p); }});
  $$('.ei-nav button').forEach((b) => {{ if (b.dataset.go === p) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current'); }});
  {{ const n = document.querySelector('.ei-nav'), cur = n && n.querySelector('[aria-current]');   // on phones, bring the current tab into view in the sideways row
     if (cur && n.scrollWidth > n.clientWidth) n.scrollLeft = cur.offsetLeft - n.offsetLeft - (n.clientWidth - cur.offsetWidth) / 2; }}
  if (p === 'economy') {{ dash.draw('emap'); dash.draw('escatter'); }}
  if (p === 'families') {{   // about 4 MB with photographs: fetched only the first time the page is opened
    const f = document.getElementById('families-frame');
    if (f && !f.src) {{ f.onload = () => {{ f.hidden = false; document.getElementById('families-wait').hidden = true; }}; f.src = 'families.html'; }}
  }}
  if (p === 'states') dash.draw('eindmap');   // drawn while hidden they have no width
  if (p === 'dev') {{ if (!quiet) devShow(''); dash.draw('eindmap'); dash.draw('dscat'); }}
  if (!quiet) dash.setLink(p);
  if (p !== window.EI_PAGE) window.scrollTo(0, 0);   // a new page starts at its title, not where the last one was scrolled to
  window.EI_PAGE = p;
}}
$$('[data-go]').forEach((b) => b.addEventListener('click', () => go(b.dataset.go)));
// the family page reports its height so the frame shows all of it without a second scroll bar
window.addEventListener('message', (e) => {{ const f = document.getElementById('families-frame');
  if (f && e.source === f.contentWindow && e.data && e.data.familiesHeight) f.style.height = Math.ceil(e.data.familiesHeight) + 'px'; }});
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
{ECON_JS}
{GOV_JS}
{INFRA_JS}
{ESUM_JS}
{DEVFX_JS}
{STAGGER_JS}
if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
go((location.hash || '').slice(1), true);
// TEST: magnetic button: within 80px of it, the button leans towards the pointer and its label a little further
{{ const b = document.getElementById('ei-magnet');
  if (b) {{
    b.addEventListener('click', () => window.scrollTo({{top: 0, behavior: 'smooth'}}));
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches, lab = b.firstElementChild, R = 80;
    let raf = 0;
    if (!still) window.addEventListener('pointermove', (e) => {{
      if (e.pointerType !== 'mouse' || raf) return;
      raf = requestAnimationFrame(() => {{
        raf = 0;
        const r = b.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2, dx = e.clientX - cx, dy = e.clientY - cy;
        const near = Math.abs(dx) < r.width / 2 + R && Math.abs(dy) < r.height / 2 + R;
        b.classList.toggle('is-near', near);
        b.style.transform = near ? `translate(${{dx * 0.3}}px, ${{dy * 0.4}}px)` : '';
        lab.style.transform = near ? `translate(${{dx * 0.12}}px, ${{dy * 0.15}}px)` : '';
      }});
    }}, {{passive: true}});
  }}
}}
{{ let touched = false; ['wheel', 'touchmove', 'keydown', 'pointerdown'].forEach((t) => window.addEventListener(t, () => {{ touched = true; }}, {{once: true, passive: true}}));
   window.addEventListener('load', () => {{ if (!touched) window.scrollTo(0, 0); }}); }}
window.addEventListener('hashchange', () => {{ const h = location.hash.slice(1); if (PAGES.includes(h)) go(h, true); }});

// ECI writes candidate names in capitals; show them in normal case ("AJAY RAI" -> "Ajay Rai", "N. CHANDRABABU NAIDU" -> "N. Chandrababu Naidu")
const PNAME = (n) => !n || n !== n.toUpperCase() ? n : n.toLowerCase().replace(/(^|[\s.\-'(])([a-z])/g, (m, a, b) => a + b.toUpperCase());
dash.calc('mapseats', {{inputs: ['seats'], title: 'Lok Sabha seats for the map', description: 'One row per Lok Sabha 2024 seat.', fn: (seats) => seats.filter((s) => s.election === 'LS2024').map((s) => ({{id: s.id, name: s.constituency, state: s.state, party: s.party, winner: s.winner, runner_up: s.runner_up, runner_up_party: s.runner_up_party,
  margin: s.margin ? Number(s.margin) : null, margin_pct: s.margin_pct ? Number(s.margin_pct) : null, turnout: s.turnout_pct ? Number(s.turnout_pct) : null, electors: Number(s.electors)}}))}});
dash.calc('mapseat', {{inputs: ['mapseats', 'people'], title: 'Chosen seat', description: 'The seat chosen on the map.', fn: (mapseats, people) => {{
  const p = dash.params(), M = mapseats || [], s = M.find((x) => x.id === p.mapseat) || M.find((x) => x.name === 'Varanasi') || M[0]; if (!s) return [];
  const a = people.find((x) => x.seat === s.id && x.result === 'Won');
  return [{{id: s.id, name: s.name + ', ' + s.state, winner: PNAME(s.winner) + ' (' + s.party + ')', runner: s.runner_up ? PNAME(s.runner_up) + ' (' + s.runner_up_party + ')' : 'Unopposed', margin: s.margin, margin_pct: s.margin_pct, turnout: s.turnout, electors: s.electors, assets: a && a.assets ? Number(a.assets) : null, cases: a && a.cases_pending !== null && a.cases_pending !== '' ? Number(a.cases_pending) : null}}];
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
const PC = {{BJP: '#e8590c', INC: '#1c6dd0', SP: '#0f8a5f'}}, GREY = '#a39d93', NODATA = '#ddd2c0';
const RAMP = ['#d8e6f5', '#a9c8ea', '#6fa3d9', '#3a78c2', '#1d4f8f'], AMB = ['#f3e6c8', '#e0c27f', '#c99a2e', '#9a6f12', '#634507'];
const MARG = ['#d0473a', '#e8998a', '#d6cdbd', '#86a9d6', '#2a5f9e'];
const BINS = {{margin: [2, 5, 10, 20], turnout: [55, 62, 70, 78], assets: [1e7, 5e7, 1e8, 5e8], cases: [1, 2, 5, 10]}};
const LAB = {{margin: ['Under 2% (very close)', '2–5% (close)', '5–10%', '10–20%', '20% and over (safe)'], turnout: ['Under 55%', '55–62%', '62–70%', '70–78%', '78% and over'], assets: ['Under ₹1 crore', '₹1–5 crore', '₹5–10 crore', '₹10–50 crore', '₹50 crore and over'], cases: ['None', '1', '2–4', '5–9', '10 or more']}};
const RED = ['#f1e4dc', '#e9b3a3', '#d9725c', '#b6402c', '#7a2416'];
const ramp = (m) => m === 'assets' ? AMB : m === 'cases' ? RED : m === 'margin' ? MARG : RAMP;
const BANDS = {{all: [-1, 1e9], u2: [0, 2], u5: [0, 5], b510: [5, 10], b1020: [10, 20], o20: [20, 1e9]}};
let band = 'all';
const inBand = (s) => s.margin_pct !== null && s.margin_pct >= BANDS[band][0] && s.margin_pct < BANDS[band][1];
function assetsMap() {{ const d = dash.data('people'); return new Map((d.status === 'ok' ? d.data : []).filter((p) => p.result === 'Won' && p.assets).map((p) => [p.seat, Number(p.assets)])); }}
function casesMap() {{ const d = dash.data('people'); return new Map((d.status === 'ok' ? d.data : []).filter((p) => p.result === 'Won' && p.cases_pending !== null && p.cases_pending !== '').map((p) => [p.seat, Number(p.cases_pending)])); }}
let CM = new Map();
function fillOf(s, A) {{
  if (spot) return s.party === spot ? '#8f3b26' : NODATA;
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
  const items = spot ? [['#8f3b26', spot], [NODATA, 'Other parties']] : metric === 'party' ? [...Object.entries(PC).map(([k, v]) => [v, k]), [GREY, 'Other parties']] : [...LAB[metric].map((l, i) => [ramp(metric)[i], l]), [NODATA, metric === 'assets' || metric === 'cases' ? 'Not read' : 'Unopposed']];
  el.replaceChildren(...items.map(([c, l]) => {{ const s = document.createElement('span'), i = document.createElement('i'); i.style.background = c; s.append(i, l); return s; }}));
  if (metric === 'margin' && band !== 'all') {{
    const d = dash.data('mapseats'), n = (d.status === 'ok' ? d.data || [] : []).filter((s) => (!mstate || s.state === mstate) && inBand(s)).length;
    const b = document.createElement('b'); b.style.color = '#8f3b26'; b.textContent = n + ' seats highlighted' + (mstate ? ' in ' + mstate : ''); el.append(b);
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
const COL = {{BJP: '#e8590c', AAAP: '#9085e9', INC: '#1c6dd0'}}, col = (p) => COL[p] || '#6e665a';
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
    .style('stroke', (b) => b.near ? '#8f3b26' : 'none').style('stroke-width', 2);
  sq.append('rect').attr('width', cs).attr('height', cs).style('fill', 'transparent')
    .on('pointermove', (ev, b) => tip.show(ev, `Booth ${{b.booth}}${{b.near ? ' · CLOSE' : ''}}\\nLed by ${{NM(b.lead)}} (${{b.lead_share.toFixed(1)}}%)\\n${{NM(Wp)}} ${{b.w_votes}} · ${{NM(Up)}} ${{b.u_votes}}\\nGap ${{b.margin_votes}} votes · ${{b.flip}} would flip it`)).on('pointerleave', () => tip.hide());
  const key = document.createElement('div'); key.className = 'ei-key';
  const chip = (c, op, border, label) => {{ const s = document.createElement('span'), i = document.createElement('i'); i.style.background = c; i.style.opacity = op; if (border) i.style.outline = '2px solid #8f3b26'; s.append(i, label); return s; }};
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
    if (op < 1) s1.append('rect').attr('x', x0).attr('y', 4).attr('width', Math.max(1, w - 2)).attr('height', 34).attr('rx', 4).style('fill', 'none').style('stroke', '#8f3b26').style('stroke-width', 2).style('stroke-dasharray', '4 3').style('pointer-events', 'none');
    if (w > 18) s1.append('text').attr('class', 'ei-strong').attr('x', x0 + w / 2).attr('y', 26).attr('text-anchor', 'middle').style('fill', '#1f1a14').style('font-weight', 600).text(n);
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
