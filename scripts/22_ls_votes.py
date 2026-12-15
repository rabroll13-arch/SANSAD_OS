"""Read recorded divisions (named votes) from Lok Sabha debate PDFs saved by hand.
Input : PDFs in D:\\Sansad, D:\\Sansad\\LS and parliament/debates. Its date comes from its sansad.in file id,
        looked up in parliament/debate_links.csv and parliament/ls_shortlist.csv.
        parliament/ls_members_all.csv  members of the 15th-18th Lok Sabha, with their party in that Lok Sabha
        parliament/bills.csv           bills, to name the bill and its type
Format: 'DIVISION No. 1  00:16 (03-04-2025)', then AYES / NOES (/ ABSTAIN) lists, one 'Surname, Title Given' per
        line, '*' = voted by slip; then 'Ayes: 226+ <slip voters> = 288' and 'Noes: ... = 232'.
Output: parliament/ls_divisions.csv and parliament/ls_votes.csv (same columns as the Rajya Sabha files).
A division is 'ok' when each list's name count equals its printed total and every name matched a member."""
import re, sys, subprocess, difflib
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
R = Path(__file__).resolve().parent.parent
P = R / 'parliament'
ROOT, TXT = Path(r'D:\Sansad'), Path(r'D:\Sansad\txt\LS')
TXT.mkdir(parents=True, exist_ok=True)
TERMS = [(15, '2009-06-01'), (16, '2014-06-01'), (17, '2019-06-01'), (18, '2024-06-06')]

# file id -> date
ids = {}
for f, col in [('debate_links.csv', 'date'), ('ls_shortlist.csv', 'date')]:
    t = pd.read_csv(P / f)
    t = t[t.url.notna() & t.url.str.contains('fetch/')]
    if 'house' in t:
        t = t[t.house == 'LS']
    ids.update(dict(zip(t.url.str.extract(r'fetch/([0-9a-f-]+)')[0], t[col])))

TITLES = r"(?:Shrimati|Shri|Smt\.?|Sushri|Kumari|Km\.?|Dr\.?|Prof\.?|Ms\.?|Adv\.?|Advocate|Sardar|Chh\.?|Kunwar|Rao|Raja|Rani|Thiru|Selvi|Capt\.?|Col\.?|Maj\.?|Gen\.?|Lt\.?|Mahant|Swami|Sadhvi|Pandit|Maulana|Mohd\.?|Haji|Begum|Mir|Er\.?|Smti\.?|Miss|Mr\.?|Mrs\.?|Choudhary|Chaudhary|Captain|Md\.?|Mohammed|Sk\.?|Sh\.?)"
ANCHOR = re.compile(r'(?:[,.]\s*' + TITLES + r'|(?<=[a-z])\s+(?:Shri|Shrimati|Smt\.|Sushri|Dr\.|Prof\.|Kumari)(?=\s+[A-Z]))(?=[\s.(,]|$)')   # 'Selvam, Shri,G.'
# 'DIVISION NO. 1  AYES  21.52 hrs', 'DIVISION NO.1', 'DIVISION No. -II  14.20 hrs.', 'DIVISION  14: 24 Hrs.' (no number), 'DIVISION No. 1  00:16 (03-04-2025)'
DIVH = re.compile(r'^\s*division\b(?:\s+no\.?\s*[-–]?\s*(\d+|[ivxl]+)\b)?(.*)$', re.I)
DIVTAIL = re.compile(r'[\s.:()\-\d]*(?:ayes|noes|abstain)?[\s.:()\-\d]*(?:hrs?\.?|hours)?[\s.:()\-\d]*', re.I)   # 'DIVISION   15.04 hours' (2017)   # 'Division No 2  NOES': the same division, its next list
HEAD = re.compile(r'^\s*(AYES|NOES|ABSTAIN|ABSTENTIONS?)\s*$')
# the Chair's count: 'Ayes: 287', 'Ayes - 319', 'Ayes: -- 336', 'Noes: Nil', 'Abstain : 001'; a later correction adds slip votes: 'Ayes: 287 + S/Shri ... = 293'
RES = re.compile(r'^\s*(Ayes|Noes|Abstain|Abstentions?)\b\s*[:\-–]*\s*[-–]*\s*(\d+|Nil)\b', re.I)
HINDI = re.compile(r'^\s*[+*]?\s*:\s*(\d+)\s*$')                  # the count read out in Hindi: the words are lost, ': 454' / ': 2' stay, in the order Ayes, Noes, Abstain
PLAIN = re.compile(r"^\s*\*{0,2}\s*[A-Z][A-Za-z .'()-]{1,40}?\s*,\s*[A-Z][A-Za-z. '()`-]{1,60}$")   # 'Islam, Sk. Nurul': a list line whose title the reader does not know
JUNK = re.compile(r'^\s*\d{2}\.\d{2}\.\d{4}\s+\d+\s*$|Voted through slip|^\s*\d+\s*$|^\s*\(?\d+\)?\s*$')

M = pd.read_csv(P / 'ls_members_all.csv')
norm = lambda s: re.sub(r'[^a-z]', '', str(s).lower().replace('shrimati', 'smt'))
words = lambda s: re.findall(r'[a-z]+', str(s).lower().replace('shrimati', 'smt'))
drop_title = lambda s: re.sub(r'^\s*' + TITLES + r'\.?\s+', '', re.sub(r'[,.]\s*' + TITLES + r'\.?\s*', ' ', str(s), count=1))
M['key'] = M.name.map(lambda s: norm(drop_title(s)))
M['skey'] = M.name.map(lambda s: ''.join(sorted(words(drop_title(s)))))
M['sur'] = M.lastName.map(norm)
M['given1'] = M.firstName.map(lambda s: (words(s) or [''])[0])


def term_of(date):
    return [t for t, a in TERMS if date >= a][-1]


# names printed differently from the member list (checked by hand: same seat and party). Key: the printed name, titles dropped.
akey = lambda s: norm(re.sub(r'\b' + TITLES + r'(?=[\s.,(]|$)', ' ', re.sub(r'\([^)]*\)', ' ', str(s))))
ALIAS = {akey(a): b for a, b in [
    ('Maharaj, Dr. Swami Sakshiji', 'Sakshi, Dr. Swami Sachidanand Hari'),
    ('Anandan, Shri M.', 'Anandan, Shri K. Murugesan'), ('Bapiraju, Shri K.', 'Kanumuri, Shri Bapi Raju'),
    ('Bhaiya, Shri Shivraj', 'Lodhi, Shri Shivraj Singh'), ('Bharti, Sushri Uma', 'Sushree, Uma  Bharati'),
    ('Chaudhary, Dr. Tushar', 'Chaudhary, Dr. Tushar Amarsinh'), ('Chaudhary, Shri Haribhai', 'Chaudhary, Shri Haribhai Parthibhai'),
    ('Choudhary, Shri Babulal', 'Chaudhary, Shri Babulal'), ('Choudhary, Shri Birendra Kumar', 'Chaudhary, Shri Birendra Kumar'),
    ('Chinnaiyan, Shri S. Selvakumara', 'Selvakumarachinnayan, Shri S.'), ('Choudhary, Col. Sonaram', 'Col. Choudhary, Sona Ram, VSM (Retd.)'),
    ('Chouhan, Shri Nand Kumar', 'Chauhan, Shri Nand Kumar Singh'), ('Delkar, Shri Mohanbhai Sanjibhai', 'Delkar, Shri Mohan S.,'),
    ('Dharambir, Shri', 'Singh, Shri Dharambir'), ('Faizal P.P, Shri Mohammed', 'Mohammed, Shri Faizal P.P.'),
    ('Gaddigoudar, Shri P.C.', 'Chandanagouda, Shri Gaddigoudar Parvatagouda'), ('Gawali, Shrimati Bhavana Pundalikrao', 'Bhavana Gawali (Patil), Ms.'),
    ('Gouda, Shri Shivarama', 'Shivaramagouda, Shri'), ('Gowda, Shri L.R. Shivarame', 'Shivaramegowda, Shri Lalanakere Ramegowda'),
    ('Gowda, Shri S.P. Muddahanume', 'Muddahanumegowda, Shri S.P.'), ('Haribabu, Dr. Kambhampati', 'Kambhampati, Dr. Hari Babu'),
    ('Kachhadia, Shri Naranbhai', 'Kachhadiya, Shri Naranbhai Bhikhabhai'), ('Khanduri, Maj. Gen. B.C.', 'Khanduri, Maj Gen Bhuwan Chandra AVSM (Retd.)'),
    ('Khanduri AVSM, Maj. Gen. B.C.', 'Khanduri, Maj Gen Bhuwan Chandra AVSM (Retd.)'),
    ('Khatgaonkar, Shri Bhaskarrao Bapurao Patil', 'Patil, Shri Bhaskarrao Bapurao'), ('Kinjarapu, Shri Ram Mohan Naidu', 'Naidu, Shri Kinjarapu Rammohan'),
    ('Kristappa, Shri N.', 'Nimmala, Shri Kristappa'), ('Kumar, Shri B. Vinod', 'Boianapalli, Shri Vinod Kumar'),
    ('Kumari, Shrimati Chandresh', 'Katoch, Smt. Chandresh Kumari'), ('Mohan, Shri M. Murli', 'Maganti, Shri Murali Mohan'),
    ('Munjapara, Dr. Mahendra', 'Munjpara, Dr. Mahendrabhai Kalubhai'), ('Naik, Prof. A.S.R.', 'Naik, Dr. Azmeera Seetaram'),
    ('Naik, Shri P. Balram', 'Porika, Shri Balram Naik'), ('Balram, Shri P.', 'Porika, Shri Balram Naik'),
    ('Premdas, Shri', 'Katheria, Shri Premdas'), ('Reddy, Shri Y. V. Subba', 'Subba Reddy, Shri Yerram Venkata'),
    ('Kumar, Shri P. Raveendranath', 'Ravindhranath, Shri P.'), ('Gopalakrishnan, Shri C.', 'Chinnaraj, Shri Gopalakrishnan'), ('Paatle, Shrimati Kamla', 'Patle, Smt. Kamla Devi'),
    ('Phule, Sadhvi Savitri Bai', 'Phoole, Sushree Sadhvi Savitri Bai'), ('Pratap, Shri Krishan', 'Singh, Dr. Krishna Pratap'),
    ('Rajagopal, Shri L.', 'Lagadapati, Shri Rajagopal'), ('Raju, Shri Raghu Rama Krishna', 'Kanumuru, Shri Raghu Ramakrishna Raju'),
    ('Ramshankar, Prof.', 'Katheria, Prof. (Dr.) Ram Shankar'), ('Ranjan, Dr. R. K.', 'Rajkumar, Dr. Ranjan Singh'),
    ('Rao, Shri K. Narayan', 'Rao, Shri Konakalla Narayana'), ('Rao, Shri M. Venkateswara', 'Magantti, Shri Venkateswara Rao (Babu)'),
    ('Ravikumar, Dr. D.', 'Kumar, Dr. D Ravi'), ('Reddeppa, Shri N.', 'Nallakonda Gari, Shri Reddeppa'),
    ('Roy, Prof. Saugata', 'Ray, Prof. Sougata'), ('Sahay, Shri Subodh Kant', 'Sahai, Shri Subodh Kant'),
    ('Sai Prathap, Shri A.', 'Annayyagari, Shri Sai Prathap'), ('Saini, Shri Nayab Singh', 'Singh, Shri Nayab'),
    ('Saruta, Shrimati Renuka Singh', 'Singh, Smt. Renuka'), ('Sharma, Shri Jugal Kishore', 'Kishore, Shri Jugal'),
    ('Shetty, Shri Raju', 'Shetti, Shri Raju alias Devappa Anna'), ('Shirole, Shri Anil', 'Anil (alias Padmakar) Gulabrao, Shirole, Shri'),
    ('Shivkumar, Shri K. alias J.K. Ritheesh', 'Shivakumar, Shri K. alias J.K. Ritheesh'), ('Shyal, Dr. Bharatiben D.', 'Shiyal, Dr. Bharatiben Dhirubhai'),
    ('Shyal, Dr. Bhartiben D.', 'Shiyal, Dr. Bharatiben Dhirubhai'), ('Siddeshwar, Shri G.M.', 'Siddeshwara, Shri Gowdar Mallikarjunappa'),
    ('Singh, Gen. Dr. V. K.', 'General (Retd.), Dr. Vijay Kumar Singh'), ('Tokheho, Shri', 'Yepthomi, Shri Tokheho'),
    ('Jayaprada, Shrimati', 'Nahata, Smt. P. Jaya Prada'), ('Patil, Shri Danve Raosaheb', 'Danve, Shri Raosaheb Dadarao'),
    ('Danve, Shri Raosaheb Patil', 'Danve, Shri Raosaheb Dadarao'), ('Divyaspandana, Kumari Ramya', 'Spandana, Km. Ramya Divya'),
    ('Kachhadia, Shri Narenbhai', 'Kachhadiya, Shri Naranbhai Bhikhabhai'), ('Shankarrao, Shri Mohite Patil Vijaysinh', 'Patil, Shri Vijaysinh Mohite'),
    ('Kanimozhi, Shrimati', 'Rajathi Karunanidhi, Smt. Kanimozhi'), ('Commando, Shri', 'Kishor, Commando Kamal'), ('Commando, Sh', 'Kishor, Commando Kamal'),
    ('Shankar, Shri Bhisma alias Kushal Tiwari', 'Tiwari, Shri Bhismshankar Alias Kushal'), ('Selvam, Shri Ganesan', 'G, Shri Selvam'),
    ('Selvaraj Shri M.', 'Selvaraj, Shri Muniyan'), ('Babu, Dr. Ravindra', 'Pandula, Dr. Ravindra Babu'),
    ('Hukkeri, Shri Prakash B.', 'Hukkeri, Shri Prakash Babanna'), ('Vaghela, Shri L. K.', 'Vaghela, Shri Liladharbhai Khodaji'),
    ('Shetty, Shri Gopal', 'Shetty, Shri Gopal Chinayya'),
    ('Chowdhury, Shri A. H. Khan', 'Choudhury, Shri Abu Hasem Khan'), ('Chowdhury, Shri Abu Hasem Khan', 'Choudhury, Shri Abu Hasem Khan'),
    ('Bind Shri Ramesh', 'Bind, Dr. Ramesh Chand,'), ('Bind, Shri Ramesh', 'Bind, Dr. Ramesh Chand,'),
    ('Vijaykumar alias Vijay Vasanth, Shri', 'Vasanth, Shri Vijayakumar Alias Vijay'), ('Viswanathan, Shri P.', 'Perumal, Shri Viswanathan'),
]}
# two members print alike and differ only by title; the seat tells them apart (when that Lok Sabha has the seat)
SAME = {norm(a): b for a, b in [('Singh, Shri Bhola', 'Begusarai'), ('Singh, Dr. Bhola', 'Bulandshahr'),
                                ('Singh, Dr. Satya Pal', 'Baghpat'), ('Singh, Shri Satya Pal', 'Sambhal'), ('Singh, Shri Satyapal', 'Sambhal')]}
# not in the member list at all (15th Lok Sabha gaps); they stay unmatched rather than go to a look-alike
NOT_LISTED = {norm(a) for a in ['Lalu Prasad, Shri', 'Hossain, Shri Abdul Mannan', 'Sharma, Shri Jagdish', 'Singh, Dr. Sanjay']}


def clean(name):
    """'@Choudhary, Shri Babulal', 'Sahay, Shri Subodh Kant Voted through Slip.', 'Munjapara , Dr.(Prof.) Mahendra'"""
    name = re.sub(r'\s*(?:Voted|Corrected) through slip\.?', '', name, flags=re.I).lstrip('@*').strip()
    name = re.sub(r'^e(?=[A-Z])', '', name.replace('`', ''))   # a printed mark read as 'e': 'eShetty, Shri Gopal'
    return re.sub(r'\s+,', ',', name)


def by_name(full, term):
    p = M[M.name == full]
    return (p[p.term == term] if (p.term == term).any() else p.iloc[(p.term - term).abs().argsort()[:1]]).index[0]


def match(name, term):
    name = clean(name)
    if re.fullmatch(r"[A-Za-z'-]+,", name):              # 'Joshi,': the given name was lost in print and the House has several
        return None, 'given name not printed'
    if norm(name) in NOT_LISTED:
        return None, 'not in the member list'
    if norm(name) in SAME:
        p = M[(M.term == term) & (M.key == norm(drop_title(name)))]
        if len(p) > 1 and (p.seat == SAME[norm(name)]).sum() == 1:
            p = p[p.seat == SAME[norm(name)]]
            return p.index[0], 'seat (two members share the name)'
    if akey(name) in ALIAS:
        mi = by_name(ALIAS[akey(name)], term)
        return mi, 'spelled differently' + ('' if M.term[mi] == term else f', {M.term[mi]}th Lok Sabha')
    mi, how = match_in(name, term)
    if mi is None:                                        # the member lists have gaps (by-elections, renamed profiles): try the nearest other Lok Sabha
        for t in sorted({x for x in M.term.unique() if x != term}, key=lambda x: abs(x - term)):
            m2, h2 = match_in(name, t)
            if m2 is not None and h2 in ('exact', 'surname + first name', 'surname + initials', 'all words found'):
                return m2, f'{h2}, {t}th Lok Sabha'
    return mi, how


def match_in(name, term):
    p = M[M.term == term]
    keys, skeys = dict(zip(p.key, p.index)), dict(zip(p.skey, p.index))
    # 'Patel (Bakabhai), Shri Mitesh', 'Singh, Shri Rajiv Ranjan Singh alias Lalan': drop nicknames and a repeated surname
    name = re.sub(r'\s+alias\s+\S+.*$', '', re.sub(r'\s*\([^)]*\)', '', name)).strip()
    sur0 = name.split(',')[0].strip()
    if ',' in name and name.rstrip(' .').endswith(' ' + sur0) and len(name.split()) > 3:
        name = name.rstrip(' .')[:-len(sur0)].strip()
    for nm in (drop_title(name), re.sub(r',\s*' + TITLES + r'\.?\s*', ' ', name, count=1)):   # the second keeps a surname that is also a title ('Raja, Shri A.')
        k, sk = norm(nm), ''.join(sorted(words(nm)))
        if k in keys:
            return keys[k], 'exact'
        if sk in skeys:
            return skeys[sk], 'exact'
    k, sk = norm(drop_title(name)), ''.join(sorted(words(drop_title(name))))
    sur = norm(re.split(r'[,]', name)[0])
    g = words(drop_title(name))[len(words(re.split(r'[,]', name)[0])):]
    c = p[p.sur == sur]
    if g and len(g[0]) > 1:
        c2 = c[c.given1.str[:3] == g[0][:3]]
        if len(c2) == 1:
            return c2.index[0], 'surname + first name'
    gf = [w for w in g if len(w) > 2]                     # 'Reddy, Shri S. Jaipal': an initial, then the given name
    if gf and len(g[0]) == 1:
        c5 = c[c.firstName.map(lambda s: any(w[:4] == gf[0][:4] for w in words(s)))]
        if len(c5) == 1:
            return c5.index[0], 'surname + given name'
    if g and len(g[0]) >= 4:                              # a short form of the first name: 'Mitesh' for 'Miteshbhai'
        c4 = c[c.given1.str.startswith(g[0])]
        if len(c4) == 1:
            return c4.index[0], 'surname + start of first name'
    if g and all(len(w) == 1 for w in g):                 # initials: 'Patil, Shri C. R.'
        c3 = c[c.firstName.map(lambda s: ''.join(w[0] for w in words(s))).str.startswith(''.join(g))]
        if len(c3) == 1:
            return c3.index[0], 'surname + initials'
    share = lambda r: not g or bool(set(g) & set(words(r.firstName))) or g[0][0] == (words(r.firstName) or ['?'])[0][0]
    if len(c) == 1 and share(c.iloc[0]):
        return c.index[0], 'surname only'
    pw = set(words(drop_title(name)))                    # every printed word is in one member's name: 'Pal, Shri Krishan'
    sub = p[p.name.map(lambda s: pw <= set(words(drop_title(s))))]
    if len(pw) >= 2 and len(sub) == 1:
        return sub.index[0], 'all words found'
    for cand, how in ((keys, k), (skeys, sk)):
        cm = difflib.get_close_matches(how, cand.keys(), n=2, cutoff=0.82)
        if len(cm) == 1 or (len(cm) == 2 and difflib.SequenceMatcher(None, how, cm[0]).ratio() - difflib.SequenceMatcher(None, how, cm[1]).ratio() > 0.05):
            return cand[cm[0]], 'close'
    return None, 'no match'


def ascii_share(s):
    s = s.strip()
    return sum(c.isascii() for c in s) / max(1, len(s))


def is_div(ln):
    d = DIVH.match(ln)
    return d if d and DIVTAIL.fullmatch(d.group(2) or '') and re.match(r'^\s*DIVISION|^\s*Division\s+No', ln) else None


def slip_names(blk):
    """'Ayes: 141(+) Dr. Ratan Singh Ajanala, S/Shri S. Pakkirappa, A.T. Nana Patil and Kalikesh Narayan Singh = 146': the names added by slip."""
    if '+' not in blk:
        return []
    t = re.split(r'\+', blk, maxsplit=1)[-1]
    t = re.split(r'=', t)[0]
    t = re.sub(r'\s*(?:recorded|corrected|voted)\s+(?:his|her|their\s+votes?\s+)?through\s+slips?\.?', ' ', t, flags=re.I)
    t = re.sub(r'\b(?:S/Shri|S/Shrimati|S/shri|Shri|Shrimati|Smt\.?|Dr\.?|Prof\.?|Kumari|Sushri|Adv\.?|Capt\.?|Col\.?|Sk\.?|Km\.?|Sadhvi|Yogi|Mohd\.?)\s+', ' ', t)
    out = []
    for nm in re.split(r',|;|\band\b', re.sub(r'\s+', ' ', re.sub(r'\s[-–]\s[^+=]*', ' ', t))):
        w = nm.strip(' .()+')
        if len(re.findall(r'[A-Za-z]{2,}', w)) >= 1 and not re.search(r'\d|wrongly|correct|instead', w, re.I):
            parts = w.split()
            out.append(f"{parts[-1]}, {' '.join(parts[:-1])}".strip(', ') if len(parts) > 1 else w)
    return out


def read_division(lines, i0, num):
    """From a 'DIVISION' line: the name lists, the Chair's count and the corrected count."""
    buckets, cur, said, fixed, hindi, j, end = {'AYES': [], 'NOES': [], 'ABSTAIN': []}, 'AYES', {}, {}, [], i0 + 1, None
    read_division.fixtext = {}
    while j < min(i0 + 3000, len(lines)):
        ln = lines[j]
        d = is_div(ln)
        if d and num and d.group(1) and d.group(1).lower() == num.lower() and end is None:
            t = re.search(r'\b(NOES|ABSTAIN)\b', ln, re.I)
            cur = t.group(1).upper() if t else cur
            j += 1
            continue
        if d or (end is not None and j > end):
            # the count can be printed mid-list (2016): the slip correction then comes after the list, before the next division
            for jj in range(j, min(j + 80, len(lines))):
                if is_div(lines[jj]):
                    break
                r = RES.match(lines[jj])
                if r and re.search(r'\d\s*[+\-–]', lines[jj]):
                    k = r.group(1).upper()
                    k = 'ABSTAIN' if k.startswith('ABST') else k
                    blk, j2 = lines[jj], jj
                    while not re.search(r'=\s*(\d+|Nil)', blk, re.I) and j2 - jj < 30 and j2 + 1 < len(lines) and not RES.match(lines[j2 + 1]):
                        j2 += 1
                        blk += ' ' + lines[j2]
                    eq = re.findall(r'=\s*(\d+|Nil)', blk, re.I)
                    if eq and k in said and k not in fixed:
                        fixed[k] = 0 if eq[-1].lower() == 'nil' else int(eq[-1])
                        read_division.fixtext[k] = blk
            break                                        # the next division, or well past this one's count
        h = HEAD.match(ln)
        if h and not said:
            k = h.group(1).upper()
            cur = 'ABSTAIN' if k.startswith('ABST') else k
            j += 1
            continue
        ab = re.match(r'^\s*(?:Abstain|Abstentions?)\s*:\s*[^\d=]*=\s*(\d+|Nil)', ln, re.I)
        if ab and said:                                    # 'Abstain: Dr. X wrongly voted to abstain ... =0', 'Abstain: = 01'
            fixed['ABSTAIN'] = 0 if ab.group(1).lower() == 'nil' else int(ab.group(1))
            said.setdefault('ABSTAIN', fixed['ABSTAIN'])
            read_division.fixtext['ABSTAIN'] = ln
            j += 1
            continue
        bare = re.match(r'^\s*(\d{1,3})\s*\+', ln)
        if bare and said and not RES.match(ln):            # '356+ S/Shri ...': the 'Ayes:' before it was lost in the Hindi text
            ks = [k for k, v in said.items() if v == int(bare.group(1)) and k not in fixed]
            if len(ks) == 1:
                ln = ks[0].capitalize() + ': ' + ln.strip()
        r = RES.match(ln)
        if r and (any(buckets.values()) or said):
            k = r.group(1).upper()
            k = 'ABSTAIN' if k.startswith('ABST') else k
            n = 0 if r.group(2).lower() == 'nil' else int(r.group(2))
            blk, jj = ln, j
            while (re.search(r'\d\s*[+\-–]', blk) or re.search(r'wrongly|corrected', blk, re.I)) and not re.search(r'=\s*(\d+|Nil)', blk, re.I) and jj + 1 < len(lines) and not RES.match(lines[jj + 1]) and jj - j < 30:
                jj += 1
                blk += ' ' + lines[jj]
            # '=029 - S/Shri ... wrongly voted for Noes ... =026': a chain, the last figure counts
            while re.search(r'=\s*\d+\s*[-–][^=]*$', blk) and jj + 1 < len(lines) and not RES.match(lines[jj + 1]) and jj - j < 36:
                jj += 1
                blk += ' ' + lines[jj]
            eq = re.findall(r'=\s*(\d+|Nil)', blk, re.I)
            if k not in said:
                said[k] = n
            if eq:
                fixed[k] = 0 if eq[-1].lower() == 'nil' else int(eq[-1])
                read_division.fixtext[k] = blk
            end = max(end or 0, jj + 40)
            j = jj + 1
            continue
        hm = HINDI.match(ln)
        if hm and any(buckets.values()) and not said:
            jj = j                                        # one block of ': n' lines; a blank count (':') is none
            while jj < len(lines) and (not lines[jj].strip() or re.match(r'^\s*[+*]?\s*:\s*(\d*)\s*$', lines[jj])) and len(hindi) < 3:
                v = re.match(r'^\s*[+*]?\s*:\s*(\d*)\s*$', lines[jj])
                if v:
                    hindi.append(int(v.group(1) or 0))
                jj += 1
            said = dict(zip(['AYES', 'NOES', 'ABSTAIN'], hindi))
            end = jj + 40
            j = jj
            continue
        rev = re.match(r'^\s*\*?\s*(' + TITLES + r')\.?\s+([A-Z][^,]{2,40}),\s*$', ln)     # 'Shri Prasun Banerjee,'
        if end is None and rev:
            parts = rev.group(2).split()
            buckets[cur].append(f"{parts[-1]}, {rev.group(1)} {' '.join(parts[:-1])}".strip())
        elif end is None and (ANCHOR.search(ln) or PLAIN.match(ln)) and ascii_share(ln) > 0.7 and not RES.match(ln) and not re.match(r'^\s*(HON|SHRI|SHRIMATI|DR|PROF)\b.*:', ln):
            buckets[cur].append(re.sub(r'[^ -~]', '', ln).strip().lstrip('*').strip())
        elif end is None and re.match(r"^\s*\*{0,2}\s*[A-Z][A-Za-z .'-]{2,30},\s*$", ln) and not re.search(r'\b(Sir|Madam|Speaker)\b', ln):
            buckets[cur].append(ln.strip().lstrip('*').strip())   # 'Joshi,': the given name was lost in print
        elif end is None and buckets[cur] and ln.strip() and not JUNK.search(ln) and ascii_share(ln) > 0.95 \
                and re.match(r'^[A-Za-z.\' -]+$', ln.strip()) and len(ln.split()) <= 4 and not HEAD.match(ln) and ln.strip() != 'Nil':
            buckets[cur][-1] += ' ' + ln.strip()         # a wrapped given name
        j += 1
    if hindi and not said:
        said = dict(zip(['AYES', 'NOES', 'ABSTAIN'], hindi[:3]))
    return buckets, said, fixed, j


B = pd.read_csv(P / 'bills.csv')
B['ls'] = pd.to_datetime(B.billPassedInLSDate, errors='coerce').dt.date.astype(str)
# the bill each division was on, where the bill list misleads (checked by hand against the question put and, for a
# Constitution Bill, the name the Rajya Sabha record uses, so both Houses show one name). Key: date, first and last division.
BILL_FIX = {
    ('2009-08-04', 1, 4): 'The Constitution (Ninety-fifth Amendment) Bill, 2009',              # 'further to amend the Constitution, as passed by Rajya Sabha'
    ('2011-12-27', 3, 9): 'The Constitution (One Hundred and Sixteenth Amendment) Bill, 2011',  # Lokpal as a constitutional body; 1-2 are the Lokpal Bill
    ('2016-08-08', 1, 7): 'The Constitution (One Hundred and Twenty-Second Amendment) Bill, 2014',  # GST: the Rajya Sabha amendments
    ('2017-04-10', 2, 10): 'The Constitution (One Hundred and Twenty-third Amendment) Bill, 2017',  # NCBC (bills.csv: 'One Hundred and Second ... 2018')
    ('2018-08-02', 1, 5): 'The Constitution (One Hundred and Twenty-third Amendment) Bill, 2017',   # NCBC, as returned by Rajya Sabha
}


def bill_fix(date, n):
    return next((b for (d, a, z), b in BILL_FIX.items() if d == date and a <= n <= z), None)


CAT = {'Constitutional Amendment Bill': 'constitution', 'Money Bill': 'money', 'Financial Bill': 'financial', 'Ordinary Bill': 'ordinary', 'Ordinance Replacing Bill': 'ordinary'}
STOPW = {'the', 'bill', 'amendment', 'and', 'of', 'for', 'second', 'third', 'no', 'a', 'an', 'to', 'in', 'on'}


def bill_on(date, lines, i):
    d = pd.Timestamp(date)
    c = B[B.ls.isin([str((d + pd.Timedelta(days=x)).date()) for x in (0, 1)])].drop_duplicates('billName')
    if c.empty:
        return None
    near = ' '.join(lines[max(0, i - 80):i]).lower()          # 'this being a Constitution (Amendment) Bill, voting has to be by Division'
    cab = c[c.billCategory.astype(str).str.strip() == 'Constitutional Amendment Bill']
    if len(cab) == 1 and re.search(r'constitution\s*\(amendment\)\s*bill|amend the constitution', near):
        return cab.iloc[0]
    text = [l.lower() for l in lines[max(0, i - 4000):i]]
    best = None
    for _, r in c.iterrows():
        core = [w for w in re.findall(r'[a-z]+', r.billName.lower()) if w not in STOPW and len(w) > 2][:3]
        hit = max((j for j, l in enumerate(text) if core and all(w in l for w in core)), default=-1)
        if hit >= 0 and (best is None or hit > best[0]):
            best = (hit, r)
    return best[1] if best else (c.iloc[0] if len(c) == 1 else None)


def question(lines, i):
    near = ' '.join(l.strip() for l in lines[max(0, i - 80):i] if ascii_share(l) > 0.8)
    tail = near[-1500:]
    q = re.split(r'question is\s*:?', tail, flags=re.I)[-1] if re.search(r'question is', tail, re.I) else tail   # the question last put
    if re.search(r'Bill(?:,? as amended,?)? be passed|Bill,? as amended by [^"]{0,160}?be passed', q, re.I):   # '... as amended by the amendments agreed to, be passed'
        return 'passing'
    if re.search(r'taken into consideration', q, re.I):
        return 'consideration'
    if re.search(r'amendment|\(\d+\)\s*$|move:', q, re.I) and not re.search(r'stands? part of the Bill', q, re.I):
        return 'amendment'
    if re.search(r'stands? part of the Bill|added to the Bill', q, re.I):
        return 'clause'
    return 'motion' if re.search(r'motion|resolution', q, re.I) else 'other'


div, votes, done = [], [], set()
for f in sorted(p for d in (ROOT, ROOT / 'LS', P / 'debates') if d.exists() for p in d.glob('*.pdf')):
    uid = re.sub(r'\s*\(\d+\)$', '', f.stem)              # a second download of the same file: 'id (1).pdf'
    if uid in done:
        continue
    done.add(uid)
    date = ids.get(uid)
    t = TXT / (uid + '.txt')
    if not t.exists():
        subprocess.run(['pdftotext', '-layout', '-q', str(f), str(t)])
    lines = t.read_text(encoding='utf8', errors='replace').splitlines()
    if not date:
        m = re.search(r'(\d{2})\.(\d{2})\.(\d{4})', '\n'.join(lines[:400]))
        date = f'{m[3]}-{m[2]}-{m[1]}' if m else None
    if not date:
        print(f.name, 'date unknown, skipped')
        continue
    term, n, seen, last, last_i = term_of(date), 0, set(), None, 0
    for i, ln in enumerate(lines):
        dh = is_div(ln)
        if not dh or (dh.group(1) and dh.group(1).lower() in seen):
            continue
        L, said, fixed, _ = read_division(lines, i, dh.group(1))
        if not any(L.values()):
            continue
        n += 1
        if dh.group(1):
            seen.add(dh.group(1).lower())
        did = f'LS-{date}-{n}'
        r = bill_on(date, lines, i)
        # a run of votes on one bill keeps that bill until another is taken up ('... be taken into consideration'); its name may be far above
        if last is not None and (r is None or (str(last.billCategory).strip() == 'Constitutional Amendment Bill'
                                               and not re.search(r'taken into consideration', ' '.join(lines[last_i:i]), re.I))):
            r = last
        last, last_i = r, i
        q = question(lines, i)
        unmatched = 0
        for kind, names in L.items():
            for nm in names:
                mi, how = match(nm, term)
                unmatched += mi is None
                mm = M.loc[mi] if mi is not None else None
                votes.append(dict(division_id=did, vote={'AYES': 'aye', 'NOES': 'no'}.get(kind, 'abstain'), name_printed=nm,
                                  member_id=f'LS-{mm.mpsno}' if mm is not None else None, name=mm['name'] if mm is not None else None,
                                  party=mm.party if mm is not None else None, party_name=mm.party_name if mm is not None else None, match=how))
        cnt = {k: len(v) for k, v in L.items()}
        # members who voted by slip are named in the Chair's correction; some are not in the printed list: add those
        ftx, here = dict(read_division.fixtext), {v['member_id'] for v in votes if v['division_id'] == did and v['member_id']}
        for kind, blk in ftx.items():
            if kind in fixed and cnt[kind] < fixed[kind] and not re.search(r'wrongly|instead', blk, re.I):
                for nm in slip_names(blk):
                    if cnt[kind] >= fixed[kind]:
                        break
                    mi, how = match(nm, term)
                    if mi is None or f'LS-{M.mpsno[mi]}' in here:
                        continue
                    mm = M.loc[mi]
                    here.add(f'LS-{mm.mpsno}')
                    cnt[kind] += 1
                    votes.append(dict(division_id=did, vote={'AYES': 'aye', 'NOES': 'no'}.get(kind, 'abstain'), name_printed=nm + ' (slip, in the correction)',
                                      member_id=f'LS-{mm.mpsno}', name=mm['name'], party=mm.party, party_name=mm.party_name, match=how))
        # the printed lists hold the votes recorded by machine (and, in some years, slips marked *): they add up to the Chair's count or to the corrected one
        ok = bool(said) and all(cnt[k] in (said.get(k, 0), fixed.get(k, said.get(k, 0))) for k in cnt)
        tot = {k: fixed.get(k, said.get(k)) for k in ('AYES', 'NOES', 'ABSTAIN')}
        bname = re.sub(r'\s+', ' ', r.billName.strip(' .')) if r is not None else None
        btype = CAT.get(str(r.billCategory).strip()) if r is not None else None
        if bill_fix(date, n):
            bname, btype = bill_fix(date, n), 'constitution'
        div.append(dict(division_id=did, house='LS', date=date, term=term, bill=bname,
                        bill_type=btype, question=q, final='yes' if q == 'passing' else 'no',
                        ayes=tot['AYES'], noes=tot['NOES'], abstain=tot['ABSTAIN'], ayes_said=said.get('AYES'), noes_said=said.get('NOES'), abstain_said=said.get('ABSTAIN'),
                        ayes_read=cnt['AYES'], noes_read=cnt['NOES'], abstain_read=cnt['ABSTAIN'], unmatched=unmatched,
                        check='ok' if ok and not unmatched else 'counts differ' if not ok else 'names unmatched', source=uid, page_line=i + 1))
    print(date, uid[:8], n, 'divisions', flush=True)

D, V = pd.DataFrame(div), pd.DataFrame(votes)
# a Constitution (Amendment) Bill is passed by division, always the last one on it that day; where the question is read out in Hindi it is not caught above
for _, g in D[D.bill_type == 'constitution'].groupby(['source', 'bill']):
    if not (g.question == 'passing').any() and g.question.iloc[-1] == 'other':   # not when it was a clause: all clauses negatived (2011-12-27)
        D.loc[g.index[-1], ['question', 'final']] = ['passing', 'yes']
D.to_csv(P / 'ls_divisions.csv', index=False)
V.to_csv(P / 'ls_votes.csv', index=False)
if len(D):
    print(D[['division_id', 'question', 'ayes_said', 'ayes', 'ayes_read', 'noes_said', 'noes', 'noes_read', 'abstain_said', 'abstain_read', 'unmatched', 'check']].to_string())
    print(V.match.value_counts().to_string())
