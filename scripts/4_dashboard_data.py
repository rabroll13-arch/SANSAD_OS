import pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parent.parent
D = R / 'data'
O = R / 'dashboard'
con = pd.read_csv(D / 'constituencies.csv')
ca = pd.read_csv(D / 'candidates.csv')
el = pd.read_csv(D / 'elections.csv')
pa = pd.read_csv(D / 'party_summary.csv')
def sid(d):
    return d.election_id + '-' + d.state.str.replace(' ', '') + '-' + d.no.astype(str)
con['id'], ca['seat'] = sid(con), sid(ca)
assert con.id.is_unique
con = con.rename(columns={'election_id': 'election', 'winner_party': 'party'})
c = con[['id','election','state','no','constituency','reservation','electors','electors_m','electors_f','voters','voters_m','voters_f','candidates','winner','party','winner_gender','runner_up','runner_up_party','valid_votes','nota_votes','margin','margin_pct','turnout_pct','uncontested']].copy()
for k in ['electors','electors_m','electors_f','voters','voters_m','voters_f','candidates','valid_votes','nota_votes','margin']:
    c[k] = c[k].astype('Int64')
c.to_csv(O / 'seats.csv', index=False)
k = ca[ca.party != 'NOTA'].rename(columns={'election_id': 'election'})[['seat','election','state','candidate','gender','party','votes','vote_share','won','deposit_lost']].copy()
k['votes'] = k.votes.astype('Int64')
k.to_csv(O / 'candidates.csv', index=False)
el[['election_id','type','name','year']].rename(columns={'election_id': 'election'}).to_csv(O / 'elections.csv', index=False)
pa.drop_duplicates('party')[['party','party_name']].to_csv(O / 'parties.csv', index=False)
