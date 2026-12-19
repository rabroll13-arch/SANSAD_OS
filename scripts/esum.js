// Results: under the headline, the chosen election's summary (written by AI, checked by 34_election_summaries.py).
// Shown for all states only, since it describes the whole election. 11_build_site.py fills in ELSUM.
const ELSUM = {};
{ const lead = document.getElementById('lead');
  if (lead) {
    const box = document.createElement('div'), tx = document.createElement('p'), note = document.createElement('small');
    box.className = 'ei-dsum ei-esum'; box.hidden = true; note.textContent = 'Written by AI from the figures on this page.';
    box.append(tx, note); lead.after(box);
    const show = () => { const p = dash.params(), t = p.state ? '' : ELSUM[p.election || 'LS2024'] || ''; if (tx.textContent !== t) tx.textContent = t; box.hidden = !t; };
    new MutationObserver(show).observe(lead, {subtree: true, childList: true, characterData: true}); show();
  }
}
