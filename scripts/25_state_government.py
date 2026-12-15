"""Who heads each state government, and who formed it after the latest assembly election.

Source: Anantam IAS, "Chief Ministers of India" (https://anantamias.com/chief-ministers-of-india-list/),
updated 3 Sep 2026, "as they stand in July 2026". A copy read on 9 Dec 2026 is kept in raw/government/.
The user chose this source (no Wikipedia; VoteAtlas was not used because its pages cite Wikipedia for this).
Every value below is read from that page; the few facts taken from its prose are checked to be in the page text.
Writes dashboard/state_government.csv (put into the page script by 11_build_site.py, not offered as a download).

Run with: python -I scripts/25_state_government.py
"""
import csv, html, re
from html.parser import HTMLParser
from pathlib import Path

R = Path(__file__).resolve().parent.parent
SRC = R / 'raw' / 'government' / 'anantamias_chief-ministers_read-2026-12-09.html'
URL = 'https://anantamias.com/chief-ministers-of-india-list/'
raw = SRC.read_text(encoding='utf8', errors='replace')
text = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<script.*?</script>|<style.*?</style>|<[^>]+>', ' ', raw, flags=re.S)))
text = text.replace('’', "'")


class T(HTMLParser):
    def __init__(self):
        super().__init__(); self.tables, self.row, self.cell = [], None, None
    def handle_starttag(self, t, a):
        if t == 'table': self.tables.append([])
        elif t == 'tr': self.row = []
        elif t in ('td', 'th') and self.row is not None: self.cell = []
    def handle_endtag(self, t):
        if t in ('td', 'th') and self.cell is not None:
            self.row.append(re.sub(r'\s+', ' ', ''.join(self.cell)).strip()); self.cell = None
        elif t == 'tr' and self.row is not None:
            self.tables[-1].append(self.row); self.row = None
    def handle_data(self, d):
        if self.cell is not None: self.cell.append(d)


p = T(); p.feed(raw)
tab = next(t for t in p.tables if t and t[0][:2] == ['State / UT', 'Current Chief Minister'])[1:]
assert len(tab) == 31, len(tab)
assert 'as they stand in July 2026' in text and 'Updated' in text and '3 Sep 2026' in text

NAME = {'Delhi (NCT)': 'NCT of Delhi', 'Jammu & Kashmir (UT)': 'Jammu and Kashmir', 'Puducherry (UT)': 'Puducherry'}
# the page's party labels -> the abbreviations ECI uses in this project's results
ECI = {'JKNC': 'JKN', 'AAP': 'AAAP', 'NPP': 'NPEP', 'NPF (formerly NDPP)': 'NPF'}

# Alliances, from the page's own paragraph (checked below): NDA 22, Congress-led opposition bloc 6, outside both 3.
for s in ["give the National Democratic Alliance 22 of the 31 governments",
          "the TDP in Andhra Pradesh, the NPP in Meghalaya, the NPF in Nagaland, the SKM in Sikkim and the AINRC in Puducherry",
          "The Congress's four, plus the JMM in Jharkhand and the National Conference in Jammu & Kashmir, give the Congress-led opposition bloc six",
          "the AAP in Punjab, the ZPM in Mizoram, and the TVK in Tamil Nadu, which governs with Congress and Left support at the state level without being part of a national alliance"]:
    assert s in text, s
ALLY = {**{k: 'NDA' for k in ('BJP', 'TDP', 'NPP', 'NPF (formerly NDPP)', 'SKM', 'AINRC')},
        **{k: 'Congress-led bloc' for k in ('INC', 'JMM', 'JKNC')}, **{k: 'Neither' for k in ('AAP', 'ZPM', 'TVK')}}

# Who was Chief Minister straight after the latest election, where it differs from today (the page's prose, checked).
AFTER = {
    'Bihar': ('Nitish Kumar', 'JD(U)', 'Nitish Kumar resigned on moving to the Rajya Sabha; Samrat Choudhary (BJP) took over on 15 Apr 2026',
              ['Samrat Choudhary became Bihar\'s first BJP Chief Minister on 15 April 2026 after Nitish Kumar resigned to move to the Rajya Sabha',
               'Nitish Kumar Bihar 2000; 2005-2014; 2015-2026']),
    'Karnataka': ('Siddaramaiah', 'INC', 'D. K. Shivakumar replaced Siddaramaiah mid-term in June 2026',
                  ['D. K. Shivakumar replaced Siddaramaiah mid-term in Karnataka in June 2026']),
    'Manipur': ('N. Biren Singh', 'BJP', 'Biren Singh resigned in Feb 2025; President\'s Rule until 4 Feb 2026, when Yumnam Khemchand Singh took the oath',
                ['President\'s Rule was imposed there in February 2025 after N. Biren Singh resigned and was revoked on 4 February 2026, when Yumnam Khemchand Singh took the oath']),
}
for st, (_, _, _, ev) in AFTER.items():
    for s in ev:
        assert s in text, (st, s)
NOTE = {'Nagaland': 'The page gives the party as NPF (formerly NDPP)',
        'Tamil Nadu': 'Governs with Congress and Left support at the state level, outside both national alliances'}

out = []
for st, cm, party, since in tab:
    st = NAME.get(st, st)
    d = re.fullmatch(r'(\d{1,2}) (\w+) (\d{4})', since)
    m = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'].index(d[2]) + 1
    a = AFTER.get(st)
    out.append(dict(state=st, chief_minister=cm, cm_party=ECI.get(party, party), cm_party_label=party.replace(' (formerly NDPP)', ''),
                    cm_since=f'{d[3]}-{m:02d}-{int(d[1]):02d}', alliance=ALLY[party],
                    after_election_cm=a[0] if a else cm, after_election_party=a[1] if a else 'NDPP' if party == 'NPF (formerly NDPP)' else ECI.get(party, party),
                    change_note=a[2] if a else '', note=NOTE.get(st, ''),
                    source=URL, source_updated='2026-09-03', read_on='2026-12-09'))
assert sum(r['alliance'] == 'NDA' for r in out) == 22 and sum(r['alliance'] == 'Congress-led bloc' for r in out) == 6
with open(R / 'dashboard' / 'state_government.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print('rows', len(out))
