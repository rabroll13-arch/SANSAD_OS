# Indian election and Parliament data

Code and checked data behind a dashboard of Indian election results, candidates' declarations, Delhi 2025 booth
results, and recorded votes (divisions) in the Lok Sabha and Rajya Sabha.

## The website

`docs/` is the dashboard as a standalone website for GitHub Pages: the page plus the data files it reads.
To turn it on: on GitHub, open the repository's **Settings → Pages**, set **Source** to *Deploy from a branch*,
choose branch `main` and folder `/docs`, and save. The site appears at `https://<your-user-name>.github.io/<repository-name>/`
a minute or two later. Each page has its own address, for example `#map`, `#results` or `#people`.

After changing the data or the page, rebuild it with `python scripts/11_build_site.py` then `python scripts/23_pages.py`,
and commit the changed files in `docs/`.

## What is in this repository

| Folder | What it holds |
|---|---|
| `scripts/` | Every step of the pipeline, numbered in the order they run |
| `data/` | Election results built from ECI's statistical reports, with the checks against ECI's own summaries (`checks.csv`, `verification_LS2024.csv`) |
| `dashboard/` | The files the dashboard reads: seats, candidates, parties, booths, the simplified map, divisions and votes |
| `form20/booths.json` | Delhi 2025 booth-level results read from Form 20 |
| `parliament/` | Recorded votes read from the debates: `rs_divisions.csv`, `rs_votes.csv`, `ls_divisions.csv`, `ls_votes.csv` |
| `sansad/reports.json` | Cited reports, each checked on the page it comes from |

## What is not in it, and where to get it

Raw files that anyone can download again are left out. The scripts fetch them:

| Raw data | Source | Script |
|---|---|---|
| ECI statistical reports (Excel) | eci.gov.in/statistical-reports | `1_download.py`, then `2_convert.ps1` |
| Delhi 2025 Form 20 PDFs | ceodelhi.gov.in | `7_form20_download.py` |
| 2024 Lok Sabha boundaries | github.com/shijithpk/2024_maps_supplement (Unlicense) | read by `8_map.py` from `map/` |
| Member lists and profiles | sansad.in | `12_sansad.py`, `16_parliament.py` |
| Bills | sansad.in | `16_parliament.py` |
| Rajya Sabha debate PDFs | cms.rajyasabha.nic.in via sansad.in | `18_debate_links.py`, `19_fetch_rs.py` |
| Lok Sabha debate PDFs | sansad.in (opens only in a browser) | `18_debate_links.py`, `20_ls_shortlist.py`; see `parliament/HOW_TO_DOWNLOAD.md` |

Candidates' affidavits are deliberately left out. They contain PAN numbers, home addresses and relatives' names,
which this project never publishes. Only figures confirmed twice in an affidavit reach the dashboard.

## Recorded votes: how they are checked

A division is kept only when the names read from the printed list add up to the totals the Chair announced, or to
the count printed at the head of each list (where the Chair's count was later corrected or read out in Hindi).
Party is each member's party now, as listed on Digital Sansad, not necessarily their party on the day of the vote.
Names the reader could not match to a member are kept with party "Unknown".

## Terms of the sources

ECI notes that its statistical reports are for academic and research use and that the statutory forms are the final
record. Parliament debates and member lists are public records published on sansad.in. Check each source's own
terms before reusing the data.
