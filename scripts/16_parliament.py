"""Current members of both Houses from sansad.in, for the Home seat chart.
Writes dashboard/members.csv (one row per seat; vacancies included) and makes sure the vote files exist:
dashboard/divisions.csv (one row per recorded division) and dashboard/votes.csv (one row per member per division).
Rerun any time: new members replace old ones; divisions and votes are only ever appended to by hand or by 17_votes.py.
No contact, address, phone or family fields are stored."""
import urllib.request, json, sys, time, re
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
R = Path(__file__).resolve().parent.parent
O = R / 'dashboard'
SEATS = {'LS': 543, 'RS': 245}   # sanctioned strength used to show vacancies


def get(u):
    for n in range(4):
        try:
            r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (research data download)', 'Accept': 'application/json'})
            j = json.load(urllib.request.urlopen(r, timeout=60))
            time.sleep(0.4)
            return j
        except Exception as e:
            err = e
            time.sleep(3 * (n + 1))
    raise err


tidy = lambda s: re.sub(r'\s+', ' ', s or '').strip()
rows = []
# Lok Sabha: sitting members of the 18th Lok Sabha
L = get('https://sansad.in/api_ls/member?loksabha=18&state=&party=&gender=&ageFrom=&ageTo=&noOfTerms=&page=1&size=800&searchText=&constituency=&sitting=1&locale=en&memberStatus=')['membersDtoList']
for x in L:
    if tidy(x.get('status')).lower() not in ('sitting', ''):
        continue
    rows.append(dict(house='LS', member_id=f"LS-{x['mpsno']}", name=tidy(x.get('mpFirstLastName')), party=tidy(x.get('partySname')), party_name=tidy(x.get('partyFname')) or None,
                     state=tidy(x.get('stateName')), seat=tidy(x.get('constName')), term=None, url=f"https://sansad.in/ls/members/biography/{x['mpsno']}"))
# Rajya Sabha: sitting members
S = get('https://sansad.in/api_rs/member/sitting-members?state=&party=&gender=&page=1&size=400&mpFlag=1&ageFrom=&ageTo=&terms=&search=&locale=en&month=&ministership=&membershipFrom=&membershipTo=&educationLevelCode=&degreeCode=&subjectCode=&profession1=&profession2=&profession3=&noOfChildren=&nominated=')['records']
for x in S:
    rows.append(dict(house='RS', member_id=f"RS-{x['mpsno']}", name=tidy(x.get('name')).rstrip(','), party=tidy(x.get('partyCode')), party_name=tidy(x.get('party')) or None,
                     state=tidy(x.get('state')), seat=None, term=tidy(x.get('term')) or None, url=f"https://sansad.in/rs/members/{x['mpsno']}"))
m = pd.DataFrame(rows).drop_duplicates('member_id')
# one code per party across both Houses (the two sites spell some differently); extend this map if a new spelling appears
SAME = {'Ind.': 'IND', 'IND.': 'IND', 'NOM.': 'NOM', 'YSR Congress Party': 'YSRCP', 'SHSUBT': 'SS(UBT)', 'SS-UBT': 'SS(UBT)', 'NCPSP': 'NCP(SP)', 'NCP-SCP': 'NCP(SP)', 'UPP(L)': 'UPPL', 'KEC': 'KC'}
m['party'] = m.party.replace(SAME)
m.loc[m.party == 'IND', 'party_name'] = 'Independent'
m.loc[m.party == 'NOM', 'party_name'] = 'Nominated'
m.loc[m.party == 'NCP(SP)', 'party_name'] = 'Nationalist Congress Party (Sharadchandra Pawar)'
m.loc[m.party == 'SS(UBT)', 'party_name'] = 'Shiv Sena (Uddhav Balasaheb Thackeray)'
m['party_name'] = m.party_name.str.replace(r'^([A-Z][A-Z \(\)]+)$', lambda g: g[1].title(), regex=True)
for h, n in SEATS.items():
    gap = n - (m.house == h).sum()
    if gap > 0:
        m = pd.concat([m, pd.DataFrame([dict(house=h, member_id=f'{h}-vacant-{i + 1}', name='Vacant', party='Vacant') for i in range(gap)])])
m.to_csv(O / 'members.csv', index=False)
print(m.groupby('house').size().to_dict(), 'vacant', m.party.eq('Vacant').groupby(m.house).sum().to_dict())
print(m[m.party != 'Vacant'].groupby(['house', 'party']).size().sort_values(ascending=False).head(25).to_string())
# vote files: created empty once, never overwritten here (an empty file with an older header is upgraded)
# bill_type: ordinary | money | financial | constitution  (sets the votes needed to pass)
# final: yes for the vote "that the Bill be passed"; amendment votes are no
DCOLS = ['division_id', 'bill_id', 'bill', 'bill_type', 'house', 'date', 'question', 'final', 'ayes', 'noes', 'abstain', 'result', 'source', 'source_url']
D = O / 'divisions.csv'
if not D.exists() or (pd.read_csv(D).empty and list(pd.read_csv(D).columns) != DCOLS):
    pd.DataFrame(columns=DCOLS).to_csv(D, index=False)
# which side each party sits on; the ruling side is drawn on the right. Edit this file when the government changes.
P = O / 'benches.csv'
if not P.exists():
    pd.DataFrame([dict(party='BJP', side='ruling', note='Party of the Prime Minister')], columns=['party', 'side', 'note']).to_csv(P, index=False)
V = O / 'votes.csv'
if not V.exists():
    pd.DataFrame(columns=['division_id', 'member_id', 'vote']).to_csv(V, index=False)
