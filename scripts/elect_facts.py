"""Headline figures for each election on the Results page, as short text.
Used by 34_election_summaries.py (what Gemini sees, and what its numbers are checked against)
and by 11_build_site.py (a summary is shown only if these figures have not changed since it was written)."""
import hashlib
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parent.parent / 'data'


def ind(n):
    """Indian digit grouping: 12,34,567."""
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ','.join(([head] if head else []) + parts + [tail])


def pct(x):
    """One decimal, halves rounded up, as the page's toFixed(1) does."""
    from decimal import Decimal, ROUND_HALF_UP
    return f"{Decimal(float(x)).quantize(Decimal('0.1'), ROUND_HALF_UP)}%"


def facts():
    el = pd.read_csv(D / 'elections.csv', encoding='utf-8-sig')
    con = pd.read_csv(D / 'constituencies.csv', encoding='utf-8-sig', low_memory=False)
    ca = pd.read_csv(D / 'candidates.csv', encoding='utf-8-sig', low_memory=False)
    pa = pd.read_csv(D / 'party_summary.csv', encoding='utf-8-sig')
    out = {}
    for e in el.itertuples():
        i = e.election_id
        c, k, p = con[con.election_id == i], ca[(ca.election_id == i) & (ca.party != 'NOTA')], pa[pa.election_id == i]
        cc = c[c.uncontested.fillna(0) == 0]
        seats = len(c)
        bye = e.type == 'Bye-election'
        L = [f'Election: {e.name}' + (' (by-elections: polls held in single seats across states, not a general election)' if bye else '')]
        L.append(f'Seats: {seats}' + (f', of which {int(c.uncontested.sum())} won unopposed' if c.uncontested.sum() else ''))
        if bye:
            L.append(f'States and union territories with a by-election: {c.state.nunique()}')
        won = p[p.won > 0].sort_values(['won', 'votes'], ascending=False)
        full = dict(zip(p.party, p.party_name))
        pn = lambda a: 'an independent' if a == 'IND' else a if full.get(a, a) == a else f'{full[a]} ({a})'   # no full name on file: the code alone
        pl = lambda n, w: f'{ind(n)} {w}' + ('' if n == 1 else 's')
        L.append(f'Parties winning at least one seat: {len(won)}' + ('' if bye else f'; majority mark {seats // 2 + 1} seats'))
        for r in won.head(4).itertuples():
            name = 'Independents' if r.party == 'IND' else pn(r.party)
            L.append(f'{name}: {pl(r.won, "seat")}, {pct(100 * r.votes / k.votes.sum())} of valid votes, {r.contested} candidates')
        prev = None
        if e.type == 'Lok Sabha':
            ls = el[(el.type == 'Lok Sabha') & (el.year < e.year)].sort_values('year')
            prev = ls.iloc[-1] if len(ls) else None
        if prev is not None:
            pp = pa[pa.election_id == prev.election_id].set_index('party')
            for r in won.head(3).itertuples():
                if r.party in pp.index and r.party != 'IND':
                    L.append(f'{r.party} in the previous Lok Sabha election ({prev.year}): {pl(int(pp.loc[r.party, "won"]), "seat")}, {pct(100 * pp.loc[r.party, "votes"] / pp.votes.sum())} of valid votes')
        if cc.electors.notna().any() and cc.voters.notna().any():
            L.append(f'Turnout: {pct(100 * cc.voters.sum() / cc.electors.sum())}')
        L.append(f'Candidates: {ind(len(k))}; women candidates: {int((k.gender == "Female").sum())}; women elected: {int(((k.gender == "Female") & (k.won == 1)).sum())}')
        kp = k[k.votes.notna()]
        L.append(f'Candidates who lost their deposit: {pct(100 * kp.deposit_lost.sum() / len(kp))}')
        if cc.nota_votes.notna().mean() > 0.9:   # Meghalaya 2023's file has NOTA for one seat only
            L.append(f'NOTA: {pct(100 * cc.nota_votes.sum() / (cc.valid_votes.sum() + cc.nota_votes.sum()))} of valid votes plus NOTA')
        if len(cc) >= 3:
            L.append(f'Median winning margin: {pct(cc.margin_pct.median())} of valid votes')
            lo = cc.sort_values('margin').iloc[0]
            hi = cc.sort_values('margin_pct').iloc[-1]
            loc = lambda r: r.constituency + (f' ({r.state})' if e.type != 'State Assembly' else '')
            L.append(f'Closest seat: {loc(lo)}, won by {pn(lo.winner_party)} by {pl(lo.margin, "vote")}')
            L.append(f'Widest margin: {loc(hi)}, won by {pn(hi.winner_party)} by {pct(hi.margin_pct)} of valid votes')
        out[i] = '\n'.join(L).replace(' by nan', '')
    return out


def fingerprint(text):
    return hashlib.sha1(text.encode('utf-8')).hexdigest()[:12]


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    F = facts()
    for i in (sys.argv[1:] or list(F)[:3]):
        print(F[i], end='\n\n')
