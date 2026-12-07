# Saving the debate PDFs

`scripts/18_debate_links.py` lists every sitting day's debate PDF from the public sansad.in index. It downloads nothing.

## Files it makes

| File | What it is |
|---|---|
| `debate_links.csv` | One row per House per sitting day: date, Lok Sabha number, session, link, suggested file name, and whether it is already saved |
| `links_LS.txt` | Every Lok Sabha link, one per line (15th Lok Sabha, June 2009, onward) |
| `links_RS.txt` | Every Rajya Sabha link, one per line (2000 onward) |

## Downloading in your browser

1. Install a bulk-download extension in your own browser (any extension that downloads a pasted list of links).
2. Set its save folder to `ECI Election Data\parliament\debates\`.
3. Paste the contents of `links_LS.txt`, then `links_RS.txt`. Start with a small batch, about 20 links, to check it works.
4. File names don't matter. The reader finds the House and date from each PDF's first page.

Lok Sabha links only open in a browser (sansad.in refuses scripts). Rajya Sabha links come from cms.rajyasabha.nic.in, which also answers scripts.

## Not covered here

Lok Sabha debates from before June 2009 (13th and 14th Lok Sabha, 1999–2009) are not on sansad.in. They are in the Lok Sabha Digital Library, eparlib.nic.in.

## After saving

Rerun `python scripts/18_debate_links.py` to mark which days are saved. Then the votes reader picks out the days with recorded divisions.
