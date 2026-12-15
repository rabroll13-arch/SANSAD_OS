"""Put the checked recorded votes from 17_votes.py into the dashboard's vote files.
Divisions whose name lists add up to the printed Ayes and Noes (check = ok or names unmatched) are used in full.
Divisions whose names do not add up (counts differ) are used for their totals only, when the totals are themselves
consistent (both printed, and equal to any count printed at the head of each list); their names are left out and
names_note says why. Other divisions are left out.
Writes dashboard/divisions.csv and dashboard/votes.csv (whole files; rerun after 17_votes.py)."""
import re
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parent.parent
P, O = R / 'parliament', R / 'dashboard'
D = pd.read_csv(P / 'rs_divisions.csv')
V = pd.read_csv(P / 'rs_votes.csv')
M = pd.read_csv(P / 'rs_members_all.csv')
links = pd.read_csv(P / 'debate_links.csv')
url = dict(zip(links[links.house == 'RS'].save_as, links[links.house == 'RS'].url))


def totals_only(D, heads):
    """counts-differ divisions whose Ayes and Noes are printed and agree with the list heads"""
    ok = (D.check == 'counts differ') & D.ayes.notna() & D.noes.notna()
    for a, b in heads:
        ok &= D[b].isna() | (D[b] == D[a])
    return ok


def note(D):
    f = lambda v: f'{int(v):,}'
    return [f"The name lists read from the debate ({f(a)} Ayes, {f(n)} Noes) do not add up to the counted {f(A)} Ayes and {f(N)} Noes, so who voted which way is not shown for this vote." if c == 'counts differ' else ''
            for c, a, n, A, N in zip(D.check, D.ayes_read, D.noes_read, D.ayes, D.noes)]


# bills the Rajya Sabha script names wrongly, checked against the question put in the debate:
# division -> (bill, or None for a vote not on a bill; question; final; bill type)
RS_FIX = {
    'RS-2002-03-21-1': ('The Prevention of Terrorism Bill, 2002', 'resolution', 'no', 'ordinary'),   # resolution disapproving the POTO ordinance
    'RS-2002-03-21-2': ('The Prevention of Terrorism Bill, 2002', 'consideration', 'no', 'ordinary'),
    'RS-2012-03-20-1': (None, 'amendment', 'no', None),   # amendments to the Motion of Thanks on the President's Address
    'RS-2012-03-20-2': (None, 'amendment', 'no', None),
    'RS-2006-07-27-1': ('The Parliament (Prevention of Disqualification) Amendment Bill, 2006', 'amendment', 'no', 'ordinary'),
    'RS-2006-07-27-2': ('The Parliament (Prevention of Disqualification) Amendment Bill, 2006', 'passing', 'yes', 'ordinary'),   # passed again after the President returned it
    'RS-2019-08-02-3': ('The Code on Wages Bill, 2019', 'passing', 'yes', 'ordinary'),
}
for k, (b, q, f, t) in RS_FIX.items():
    D.loc[D.division_id == k, ['bill', 'question', 'final', 'bill_type']] = [b, q, f, t]

D = D[D.check.isin(['ok', 'names unmatched']) | totals_only(D, [('ayes', 'list_ayes'), ('noes', 'list_noes')])].copy()

# one code per party, the same spellings as dashboard/members.csv (see 16_parliament.py)
SAME = {'Ind.': 'IND', 'IND.': 'IND', 'NOM.': 'NOM', 'YSR Congress Party': 'YSRCP', 'SHSUBT': 'SS(UBT)', 'SS-UBT': 'SS(UBT)', 'NCPSP': 'NCP(SP)', 'NCP-SCP': 'NCP(SP)', 'UPP(L)': 'UPPL', 'KEC': 'KC'}
M['party'] = M.partyCode.fillna('').str.strip().replace(SAME)
full = dict(zip('RS-' + M.mpsno.astype(str), pd.read_csv(P / 'rs_members_all.csv').party.fillna('').str.strip()))


def title(s):
    s = re.sub(r'\s+', ' ', str(s)).strip(' .')
    if s.isupper():
        s = s.title()
        s = re.sub(r'\b(Of|And|The|For|On|In|To)\b', lambda m: m[0].lower(), s)
        s = s[0].upper() + s[1:]
    s = re.sub(r'\(\s+', '(', re.sub(r'\s+\)', ')', re.sub(r'(?<=[a-z])\s+-\s+(?=[A-Za-z])', '-', s)))   # 'Constitution ( One Hundred', 'Eighty - Ninth'
    s = re.sub(r'(?<=[a-z])-\s+(?=[a-z])', '-', s)                    # 'Ninety- first'
    s = re.sub(r'^Constitution \(', 'The Constitution (', s)
    return re.sub(r'\s*,\s*(\d{4})', r', \1', s)


def bill_id(r):
    if isinstance(r.bill, str) and 'bill' in r.bill.lower():
        return re.sub(r'[^a-z0-9]+', '-', title(r.bill).lower()).strip('-')
    return f'vote-{r.date}'


Q = {'passing': 'Bill passed', 'amendment': 'Amendment', 'consideration': 'Motion to consider the Bill', 'clause': 'Clause', 'introduction': 'Leave to introduce a Bill', 'resolution': 'Resolution', 'motion': 'Motion', 'other': 'Vote'}
out = pd.DataFrame(dict(
    division_id=D.division_id, bill_id=D.apply(bill_id, axis=1),
    bill=[title(b) if isinstance(b, str) and 'bill' in b.lower() else f'Other vote, Rajya Sabha {d}' for b, d in zip(D.bill, D.date)],
    bill_type=D.bill_type, house=D.house, date=D.date, question=D.question.map(Q), final=D.final,
    ayes=D.ayes.astype('Int64'), noes=D.noes.fillna(0).astype('Int64'), abstain=D.abstain.astype('Int64'), result=None,
    source='Rajya Sabha debate, ' + D.date, source_url=D.source.map(url), names_note=note(D)))
V = V[V.division_id.isin(D.division_id[D.check != 'counts differ'])].copy()
V['party_name'] = V.member_id.map(full)

# ---- Lok Sabha (22_ls_votes.py), if any
LD = pd.read_csv(P / 'ls_divisions.csv') if (P / 'ls_divisions.csv').exists() and (P / 'ls_divisions.csv').stat().st_size > 5 else pd.DataFrame()
if len(LD):
    # the question is printed only in Hindi, which the text layer lost: the day's last vote, after the motion 'that the Bill, as amended, be passed', its count the reported 370-70
    LD.loc[LD.division_id == 'LS-2019-08-06-3', ['question', 'final']] = ['passing', 'yes']
    LD = LD[LD.check.isin(['ok', 'names unmatched']) | totals_only(LD, [])].copy()
    lurl = dict(zip(links.url.str.extract(r'fetch/([0-9a-f-]+)')[0], links.url))
    lurl.update(dict(zip(pd.read_csv(P / 'ls_shortlist.csv').url.str.extract(r'fetch/([0-9a-f-]+)')[0], pd.read_csv(P / 'ls_shortlist.csv').url)))
    out = pd.concat([out, pd.DataFrame(dict(
        division_id=LD.division_id, bill_id=LD.apply(bill_id, axis=1),
        bill=[title(b) if isinstance(b, str) and 'bill' in b.lower() else f'Other vote, Lok Sabha {d}' for b, d in zip(LD.bill, LD.date)],
        bill_type=LD.bill_type, house='LS', date=LD.date, question=LD.question.map(Q), final=LD.final,
        ayes=LD.ayes.astype('Int64'), noes=LD.noes.fillna(0).astype('Int64'), abstain=LD.abstain.astype('Int64'), result=None,
        source='Lok Sabha debate, ' + LD.date, source_url=LD.source.map(lurl), names_note=note(LD)))])
    LV = pd.read_csv(P / 'ls_votes.csv')
    LV = LV[LV.division_id.isin(LD.division_id[LD.check != 'counts differ'])].copy()
    # the 18th Lok Sabha directory gives 'SS' for both Shiv Senas: the current member list tells them apart
    cur = pd.read_csv(O / 'members.csv')
    cur = cur[cur.house == 'LS']
    LV['party'] = LV.member_id.map(dict(zip(cur.member_id, cur.party))).fillna(LV.party)
    LV['party_name'] = LV.member_id.map(dict(zip(cur.member_id, cur.party_name))).fillna(LV.party_name)
    V = pd.concat([V, LV])

# a bill counts as one item across its votes and both Houses; its final vote in each House is the 'Bill passed' one
out = out.sort_values(['date', 'division_id'])
out.to_csv(O / 'divisions.csv', index=False)

V['vote'] = V.vote.map({'aye': 'Aye', 'no': 'No', 'abstain': 'Abstain'})
miss = V.member_id.isna()
V.loc[miss, 'member_id'] = V[miss].division_id.str[:2] + '-unmatched-' + V[miss].division_id + '-' + V[miss].groupby('division_id').cumcount().astype(str)
V['name'] = V.name.fillna(V.name_printed)
V['party'] = V.party.fillna('').str.strip().replace(SAME)
V.loc[miss, 'party'] = 'Unknown'
V.loc[miss, 'party_name'] = 'Not matched to a member'
V[['division_id', 'member_id', 'vote', 'name', 'party', 'party_name']].to_csv(O / 'votes.csv', index=False)
print(int((out.names_note != '').sum()), 'divisions with totals only')
print(len(out), 'divisions,', out.bill_id.nunique(), 'bills/questions,', len(V), 'member votes,', int(miss.sum()), 'unmatched names')
print(out.bill_type.value_counts(dropna=False).to_string())
