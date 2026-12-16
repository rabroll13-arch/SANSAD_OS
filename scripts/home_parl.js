// ---- Home: both Houses as seat charts, party highlight, recorded votes ----
// Reads only the members, benches, divisions and votes datasets, so new members, bills and votes need no code change.
// colour follows the party, never its rank; validated for colour-blind separation on the dark surface. Other parties share grey.
const PCOL = {BJP: '#e8590c', INC: '#1c6dd0', SP: '#0f8a5f', AITC: '#c48a00', DMK: '#7048c8', TDP: '#a0522d', 'JD(U)': '#d1307e'};   // the same party colours as every other page; the rest chosen to stay apart for colour-blind readers
const GOT = '#1f8a4c';   // the 'votes got' line; the 'votes needed' line keeps its dashed gold
const OTHER = '#a39d93', VCOL ={Aye: '#3fae6a', No: '#e5484d', Abstain: '#c48a00'}, NONE = '#c9bca6', DNV = '#e5484d';   // DNV: seats that did not vote, red, kept together between the Noes and the Ayes
const HOUSE = {LS: 'Lok Sabha', RS: 'Rajya Sabha'};
const BTYPE = {ordinary: 'Ordinary Bill (Article 107)', money: 'Money Bill (Article 110)', financial: 'Financial Bill (Article 117)', constitution: 'Constitution Amendment Bill (Article 368)'};
let hParty = '', hBill = '', hDiv = '';
const pcol = (p) => PCOL[p] || OTHER;
const rowsOf = (id) => { const d = dash.data(id); return d.status === 'ok' ? d.data || [] : []; };
const hRedraw = () => { const q = document.querySelector('[data-draw="pq"]'); if (q) q.closest('label').hidden = false;   // a hidden picker is never drawn: show it, and 'pq' hides it again if there is one vote
  dash.draw('pbill'); dash.draw('pq'); dash.draw('pchips'); dash.draw('hemi'); dash.draw('pvsum'); dash.draw('pbillnote'); };
// the outcome: 'passed' only for the vote that passes the bill; any other question is carried or not
const verdictOf = (d, t) => t.need === null ? '' : String(d.final).toLowerCase() === 'yes' ? (t.ayes >= t.need ? 'passed' : 'not passed') : (t.ayes >= t.need ? 'carried' : 'not carried');
const namesHidden = (d) => !!(d && String(d.names_note || '').trim());   // totals only: the printed names did not add up, so none are shown
const num = (v) => (v === null || v === undefined || v === '' || isNaN(Number(v)) ? null : Number(v));
const fmt = (v) => (v === null ? '—' : v.toLocaleString('en-IN'));
// party order for the buttons: most seats in both Houses first; independents, nominated and vacancies last
function partyOrder(members) {
  const n = d3.rollup(members, (v) => v.length, (m) => m.party), tail = ['IND', 'NOM', 'Vacant'];
  return [...n.keys()].sort((a, b) => (tail.indexOf(a) - tail.indexOf(b)) || (n.get(b) - n.get(a)) || a.localeCompare(b));
}
// seating order, left to right: opposition, unaligned, independents, nominated, vacant, then the ruling side, its largest party furthest right
function seatOrder(members) {
  const side = new Map(rowsOf('benches').map((b) => [b.party, String(b.side || '').toLowerCase()]));
  const n = d3.rollup(members, (v) => v.length, (m) => m.party), tail = {IND: 1, NOM: 2, Vacant: 3};
  const rank = (p) => side.get(p) === 'ruling' ? 4 : tail[p] || (side.get(p) === 'opposition' ? -1 : 0);
  return [...n.keys()].sort((a, b) => (rank(a) - rank(b)) || (rank(a) === 4 ? n.get(a) - n.get(b) : n.get(b) - n.get(a)) || a.localeCompare(b));
}
dash.calc('parlstats', {inputs: ['members'], title: 'Seats in Parliament', description: 'Seats, vacancies and the largest party in each House, from the current member lists.', fn: (members) => {
  const out = {};
  for (const h of ['LS', 'RS']) {
    const m = members.filter((x) => x.house === h), held = m.filter((x) => x.party !== 'Vacant');
    const top = d3.greatest(d3.rollups(held, (v) => v.length, (x) => x.party), (d) => d[1]) || ['', 0];
    Object.assign(out, {[h.toLowerCase() + '_seats']: m.length, [h.toLowerCase() + '_vacant']: m.length - held.length, [h.toLowerCase() + '_top']: top[0], [h.toLowerCase() + '_top_n']: top[1]});
  }
  return [out];
}});
dash.draw('parlstat', (el) => { const d = dash.data('parlstats'); el.classList.remove('ei-skel'); if (d.status !== 'ok' || !d.data || !d.data[0]) { el.textContent = '—'; return; } const v = d.data[0][el.dataset.field]; el.textContent = typeof v === 'number' ? v.toLocaleString('en-IN') : (v || '—'); });
// the division shown in House h for the chosen bill: the one picked, else that House's latest final vote, else its latest
function divFor(h) {
  if (!hBill) return null;
  const rows = rowsOf('divisions').filter((d) => d.bill_id === hBill && d.house === h);
  rows.sort((a, b) => String(b.date).localeCompare(String(a.date)) || String(b.division_id).localeCompare(String(a.division_id), undefined, {numeric: true}));   // latest first: a bill back from the other House is passed again
  return rows.find((d) => d.division_id === hDiv) || rows.find((d) => String(d.final).toLowerCase() === 'yes') || rows[0] || null;
}
// counts and the votes needed, by bill type. N is the House's full strength, vacancies included
function tally(d, N) {
  const vs = rowsOf('votes').filter((v) => v.division_id === d.division_id);
  const ayes = num(d.ayes) ?? vs.filter((v) => v.vote === 'Aye').length, noes = num(d.noes) ?? vs.filter((v) => v.vote === 'No').length;
  const pv = ayes + noes, type = String(d.bill_type || 'ordinary').toLowerCase();
  if (type === 'money' && d.house === 'RS') return {ayes, noes, pv, type, need: null, rule: 'The Rajya Sabha can only recommend changes to a Money Bill; the Lok Sabha decides'};
  if (type === 'constitution') {
    const a = Math.floor(N / 2) + 1, b = Math.ceil(2 * pv / 3);
    return {ayes, noes, pv, type, need: Math.max(a, b), rule: `special majority: at least ${fmt(a)} (more than half of all ${fmt(N)} seats) and at least ${fmt(b)} (two-thirds of the ${fmt(pv)} present and voting)`};
  }
  return {ayes, noes, pv, type, need: Math.floor(pv / 2) + 1, rule: `simple majority: more than half of the ${fmt(pv)} present and voting`};
}
// the bill filter: one option per bill, newest first by the year in its name ('..., 2023'; an 'Other vote' by its date), then by its latest vote; works across both Houses
const billYear = (b) => (String(b.bill).match(/Bill,\s*(\d{4})\s*\.?\s*$/i) || [])[1] || b.date.slice(0, 4);
dash.draw('pbill', (sel) => {
  const dv = rowsOf('divisions'), bills = d3.rollups(dv, (v) => ({bill: v[0].bill, type: String(v[0].bill_type || '').toLowerCase(), date: d3.max(v, (x) => String(x.date))}), (d) => d.bill_id)
    .sort((a, b) => billYear(b[1]).localeCompare(billYear(a[1])) || b[1].date.localeCompare(a[1].date));
  const opts = [new Option(dv.length ? 'No bill: colour by party' : 'No recorded votes added yet', '')];
  bills.forEach(([id, b]) => opts.push(new Option(`${b.bill}${BTYPE[b.type] ? ' · ' + BTYPE[b.type].replace(/ \(.*/, '') : ''}`, id)));
  sel.replaceChildren(...opts); sel.disabled = !dv.length; sel.value = hBill;
  sel.onchange = () => { hBill = sel.value; hDiv = ''; hRedraw(); };
});
// which vote on the bill: shown only when a bill has more than one recorded vote
dash.draw('pq', (sel) => {
  const dv = rowsOf('divisions').filter((d) => d.bill_id === hBill).sort((a, b) => String(a.date).localeCompare(String(b.date)) || String(a.house).localeCompare(String(b.house)) || String(a.division_id).localeCompare(String(b.division_id), undefined, {numeric: true}));
  sel.replaceChildren(new Option('Final vote in each House', ''), ...dv.map((d) => new Option(`${HOUSE[d.house] || d.house}, ${d.date}: ${d.question || 'vote'}${namesHidden(d) ? ' (totals only)' : ''}`, d.division_id)));
  sel.value = hDiv; sel.closest('label').hidden = dv.length < 2;
  sel.onchange = () => { hDiv = sel.value; hRedraw(); };
});
dash.draw('pbillnote', (el) => {
  if (!hBill) { el.textContent = 'Each dot is a seat, coloured by the party that holds it, with the ruling party on the right. The line marks a majority of the full House. Party buttons count seats in both Houses together.'; return; }
  const all = rowsOf('members'), kids = [];
  const first = rowsOf('divisions').find((d) => d.bill_id === hBill);
  kids.push(Object.assign(document.createElement('b'), {textContent: first.bill}), document.createTextNode(BTYPE[String(first.bill_type || '').toLowerCase()] ? `, ${BTYPE[String(first.bill_type).toLowerCase()]}. ` : '. '));
  for (const h of ['LS', 'RS']) {
    const d = divFor(h); if (!d) continue;
    const t = tally(d, all.filter((x) => x.house === h).length);
    const v = verdictOf(d, t), verdict = v ? ' ' + v[0].toUpperCase() + v.slice(1) + '.' : '';
    kids.push(document.createTextNode(`${HOUSE[h]}, ${d.date}${String(d.final).toLowerCase() === 'yes' ? '' : d.question && d.question !== 'Vote' ? ` (${d.question.toLowerCase()}, not the vote passing the bill)` : ' (one of the votes on the bill)'}: Ayes ${fmt(t.ayes)}, Noes ${fmt(t.noes)}${num(d.abstain) ? ', abstained ' + fmt(num(d.abstain)) : ''}. ${t.need === null ? t.rule + '.' : 'Needed ' + fmt(t.need) + ', by ' + t.rule + '.'}${verdict} `));
    if (d.source_url && /^https:\/\//.test(d.source_url)) { const a = document.createElement('a'); a.href = d.source_url; a.target = '_blank'; a.rel = 'noopener'; a.textContent = d.source || 'Source'; kids.push(a, document.createTextNode(' ')); }
    if (namesHidden(d)) kids.push(document.createTextNode(d.names_note + ' '));
  }
  if (String(first.bill_type).toLowerCase() === 'constitution') kids.push(document.createTextNode('Amendments to federal provisions also need half the state legislatures. '));
  kids.push(document.createTextNode('The chart shows the members who voted that day, each in their party colour: Ayes (circles) move to the right and Noes (squares) to the left, whatever their party; red diamonds in the middle were absent (did not vote). The dashed gold line marks the Ayes needed and the solid green line the Ayes the bill got. Party is each member\'s party now, as listed on sansad.in, not their party on the day of the vote: members who have since changed party are shown under their new party.'));
  el.replaceChildren(...kids);
});
// party buttons, built from the data
dash.draw('pchips', (el) => {
  const m = rowsOf('members'); if (!m.length) { el.replaceChildren(); return; }
  const n = d3.rollup(m, (v) => v.length, (x) => x.party), order = partyOrder(m).filter((p) => p !== 'Vacant');
  const mk = (p, label, count) => { const b = document.createElement('button'); b.type = 'button'; b.setAttribute('aria-pressed', String(hParty === p)); const i = document.createElement('i'); i.style.background = p ? pcol(p) : 'transparent'; if (!p) i.style.display = 'none'; b.append(i, document.createTextNode(label + (count ? ` ${count}` : ''))); b.onclick = () => { hParty = hParty === p ? '' : p; hRedraw(); }; return b; };
  const top = order.slice(0, 12), rest = order.slice(12);
  const kids = [mk('', 'All parties'), ...top.map((p) => mk(p, p, n.get(p)))];
  if (rest.length) {
    const s = document.createElement('select'); s.className = 'dash-select'; s.setAttribute('aria-label', 'Other parties');
    s.append(new Option(`${rest.length} more parties…`, ''), ...rest.map((p) => new Option(`${p} (${n.get(p)})`, p))); s.value = rest.includes(hParty) ? hParty : '';
    s.onchange = () => { hParty = s.value; hRedraw(); }; kids.push(s);
  }
  el.replaceChildren(...kids);
});
// seat positions: rows of a semicircle, sorted left to right by angle; T leaves room above for the line's label
function hemiSeats(N, W, T) {
  const rows = N > 300 ? 13 : N > 150 ? 9 : 6, r0 = 0.36, R = [];
  for (let i = 0; i < rows; i++) R.push(r0 + (1 - r0) * i / (rows - 1));
  const tot = d3.sum(R), cnt = R.map((r) => Math.round(N * r / tot));
  cnt[rows - 1] += N - d3.sum(cnt);
  const H = W / 2, rad = H - 12, cx = W / 2, cy = T + H - 4, pts = [];
  R.forEach((r, i) => { const k = cnt[i]; for (let j = 0; j < k; j++) { const a = Math.PI * (1 - (j + 0.5) / k); pts.push({a, x: cx + Math.cos(a) * r * rad, y: cy - Math.sin(a) * r * rad}); } });
  pts.sort((p, q) => q.a - p.a);
  const gap = (1 - r0) * rad / (rows - 1), arc = Math.PI * rad / cnt[rows - 1];
  return {pts, H: H + T, cx, cy, rin: r0 * rad - 8, rout: rad + 8, dot: Math.max(1.6, Math.min(gap, arc) * 0.4)};
}
// the angle that leaves exactly k seats to its right
const cutAngle = (pts, k) => { const i = pts.length - k; return i <= 0 ? Math.PI : i >= pts.length ? 0 : (pts[i - 1].a + pts[i].a) / 2; };
// Seats are kept between redraws and moved with CSS transitions, so a new vote slides each dot to its new place
dash.draw('hemi', (el) => {
  const h = el.dataset.house, all = rowsOf('members');
  if (!all.length) { el.replaceChildren(); el._hemi = null; el.textContent = '—'; return; }
  const m = all.filter((x) => x.house === h), N = m.length, W = Math.max(260, el.clientWidth), T = 26, key = `${h}:${W}:${N}`;
  let S = el._hemi;
  if (!S || S.key !== key || !el.contains(S.svg.node())) {
    el.replaceChildren();
    const tip = tipFor(el), L = hemiSeats(N, W, T);
    // on a phone the hole in the middle is too small for the count: put it under the arc instead
    const low = W < 520, HH = L.H + (low ? 48 : 0);
    const svg = d3.select(el).insert('svg', '.ei-tip').attr('viewBox', `0 0 ${W} ${HH}`).attr('height', HH).attr('role', 'img');
    const g = svg.append('g');
    const cut = svg.append('g').attr('transform', `translate(${L.cx},${L.cy})`).attr('class', 'ei-cut');
    const line = cut.append('line').attr('x1', L.rin).attr('x2', L.rout + 4).attr('y1', 0).attr('y2', 0);
    const lab = svg.append('text').attr('class', 'ei-cutlab');
    // a second, solid line: the Ayes actually received, labelled inside the arc
    const cut2 = svg.append('g').attr('transform', `translate(${L.cx},${L.cy})`).attr('class', 'ei-cut');
    const line2 = cut2.append('line').attr('x1', L.rin - 2).attr('x2', L.rout + 4).attr('y1', 0).attr('y2', 0).style('stroke', GOT).style('stroke-dasharray', 'none').style('stroke-width', '2px');
    const lab2 = svg.append('text').attr('class', 'ei-cutlab').style('fill', GOT);
    const big = svg.append('text').attr('x', L.cx).attr('y', low ? L.cy + 28 : L.cy - 30).attr('text-anchor', 'middle').attr('class', 'ei-hemibig');
    const small = svg.append('text').attr('x', L.cx).attr('y', low ? L.cy + 44 : L.cy - 10).attr('text-anchor', 'middle').attr('class', 'ei-hemismall');
    const msg = svg.append('text').attr('x', L.cx).attr('y', T + L.H * 0.42).attr('text-anchor', 'middle').attr('class', 'ei-hemismall');
    const ring = svg.append('circle').attr('r', L.dot + 3).attr('cx', 0).attr('cy', 0).attr('class', 'ei-ring').style('display', 'none');
    S = el._hemi = {key, svg, g, cut, line, lab, cut2, line2, lab2, big, small, msg, ring, tip, L, low};
  }
  const {svg, g, L, tip, ring} = S;
  const order = seatOrder(all), d = divFor(h), t = d ? tally(d, N) : null, novote = !!hBill && !d, hide = namesHidden(d);
  // with a vote shown, the House is the members who voted that day (former members too), and the other seats are 'did not vote'
  const now = new Map(m.map((x) => [x.member_id, x]));
  let roster = m.map((x) => ({...x, v: null}));
  if (d && !hide) {
    const vs = rowsOf('votes').filter((v) => v.division_id === d.division_id).slice(0, N);
    roster = vs.map((v) => ({...(now.get(v.member_id) || {}), member_id: v.member_id, name: v.name, party: v.party || 'Unknown', party_name: v.party_name, v: v.vote}));
    for (let i = roster.length; i < N; i++) roster.push({member_id: `${h}-nv-${i}`, party: '', pad: true, v: null});
  }
  // with a vote shown: No on the left, then Abstain, did not vote, and Aye on the right
  const grp = (s) => !d || hide ? 0 : s.v === 'No' ? 0 : s.v === 'Abstain' ? 1 : s.v === 'Aye' ? 4 : 2;
  const seats = roster
    .sort((a, b) => grp(a) - grp(b) || order.indexOf(a.party) - order.indexOf(b.party) || String(a.state).localeCompare(String(b.state)) || String(a.name).localeCompare(String(b.name)));
  seats.forEach((s, i) => Object.assign(s, L.pts[i], {i}));
  const lit = (s) => !hParty || s.party === hParty;
  // seats keep their party colour in a vote too: the vote shows in the position (Ayes right, Noes left) and the shape
  const fill = (s) => s.party === 'Vacant' ? 'transparent' : s.pad ? DNV : pcol(s.party);
  const isNo = (s) => d && s.v === 'No';
  g.selectAll('rect').data(seats, (s) => s.member_id).join('rect')
    .attr('x', -L.dot).attr('y', -L.dot).attr('width', 2 * L.dot).attr('height', 2 * L.dot).attr('rx', (s) => s.pad ? 0 : isNo(s) ? L.dot * 0.3 : L.dot)
    .style('transform', (s) => `translate(${s.x.toFixed(2)}px, ${s.y.toFixed(2)}px)${s.pad ? ' rotate(45deg) scale(0.8)' : ''}`).style('transition-delay', (s) => `${Math.round(500 * s.i / N)}ms`)
    .style('fill', fill).style('stroke', (s) => s.party === 'Vacant' ? '#6e665a' : d && s.v === 'Abstain' ? VCOL.Abstain : 'none').style('stroke-width', (s) => d && s.v === 'Abstain' ? '1.6px' : null).style('opacity', (s) => novote || hide ? 0.18 : lit(s) ? 1 : 0.14);
  // the line: votes needed for this bill, or a majority of the full House when no bill is chosen
  const need = d ? t.need : Math.floor(N / 2) + 1, a = need === null || novote ? null : cutAngle(L.pts, need);
  S.cut.style('display', a === null ? 'none' : null); S.lab.style('display', a === null ? 'none' : null);
  if (a !== null) {
    S.line.style('transform', `rotate(${(-a * 180 / Math.PI).toFixed(2)}deg)`);
    const lx = L.cx + Math.cos(a) * (L.rout + 6), ly = L.cy - Math.sin(a) * (L.rout + 6);
    S.lab.attr('text-anchor', a > Math.PI * 0.6 ? 'end' : a < Math.PI * 0.4 ? 'start' : 'middle').style('transform', `translate(${lx.toFixed(1)}px, ${(ly - 2).toFixed(1)}px)`)
      .text(d ? `${fmt(need)} needed` : `${fmt(need)} for a majority`);
  }
  const got = d && !novote ? Math.min(t.ayes, N) : null, b = got === null ? null : cutAngle(L.pts, got);
  S.cut2.style('display', b === null ? 'none' : null); S.lab2.style('display', b === null ? 'none' : null);
  if (b !== null) {
    S.line2.style('transform', `rotate(${(-b * 180 / Math.PI).toFixed(2)}deg)`);
    const r = L.rin - 14, gx = L.cx + Math.cos(b) * r, gy = L.cy - Math.sin(b) * r;
    S.lab2.attr('text-anchor', 'middle').style('transform', `translate(${gx.toFixed(1)}px, ${(gy + 4).toFixed(1)}px)`).text(`${fmt(t.ayes)} got`);
  }
  const held = seats.filter((s) => s.party !== 'Vacant');
  S.big.style('font-size', S.low ? '22px' : `${Math.round(Math.min(30, L.rin / (d ? 4.2 : 3)))}px`);
  if (d) {
    S.big.text(`${fmt(t.ayes)}–${fmt(t.noes)}`);
    S.small.text(`Ayes–Noes${verdictOf(d, t) ? ' · ' + verdictOf(d, t) : ''}`);
  } else {
    const shown = hParty ? held.filter(lit).length : held.length;
    S.big.text(novote ? '' : fmt(shown));
    S.small.text(novote ? '' : hParty ? `${hParty} of ${fmt(N)} seats` : `of ${fmt(N)} seats${N - held.length ? ', ' + (N - held.length) + ' vacant' : ''}`);
  }
  const moneyRS = d && t.need === null;
  S.msg.text(novote ? `No recorded vote on this bill in the ${HOUSE[h]}` : hide ? 'Totals only: names not shown for this vote' : moneyRS ? 'Money Bill: the Rajya Sabha only recommends' : '');
  svg.attr('aria-label', `${HOUSE[h]}: ${N} seats${hParty ? ', ' + hParty + ' highlighted' : ''}${d ? `, vote on ${d.bill}: Ayes ${t.ayes}, Noes ${t.noes}${t.need === null ? '' : ', ' + t.need + ' needed'}` : ''}`);
  const D = d3.Delaunay.from(seats, (s) => s.x, (s) => s.y);
  const near = (ev) => { const [x, y] = d3.pointer(ev, svg.node()), s = seats[D.find(x, y)]; return s && Math.hypot(s.x - x, s.y - y) < Math.max(10, L.dot * 2.5) ? s : null; };
  const dv = d && !hide, say = (s) => s.pad ? 'Absent: did not vote\n(away, in the Chair, or a vacant seat)' : s.party === 'Vacant' ? 'Vacant seat' : `${s.name}\n${dv ? 'Party now: ' : ''}${s.party_name || s.party}${s.seat ? '\n' + s.seat + ', ' + s.state : s.state ? '\n' + s.state : ''}${dv ? '\nVote: ' + (s.v || 'did not vote') : ''}`;
  svg.on('pointermove', (ev) => { const s = near(ev); if (!s) { tip.hide(); ring.style('display', 'none'); return; } ring.style('transform', `translate(${s.x}px, ${s.y}px)`).style('display', null); tip.show(ev, say(s)); })
    .on('pointerleave', () => { tip.hide(); ring.style('display', 'none'); })
    .on('click', (ev) => { const s = near(ev); if (s && !s.pad && s.party !== 'Vacant') { hParty = hParty === s.party ? '' : s.party; hRedraw(); } });
});
// party-by-party count for the vote shown in each House
dash.draw('pvsum', (el) => {
  el.replaceChildren();
  const ds = ['LS', 'RS'].map(divFor).filter(Boolean); if (!ds.length) return;
  const k = document.createElement('div'); k.className = 'ei-key';
  [['Aye: circle, right side', 'circle', '#5f574c'], ['No: square, left side', 'square', '#5f574c'], ['Abstain: yellow ring', 'ring', '#5f574c'], ['Absent: red diamond, in the middle', 'diamond', DNV]].forEach(([lab, sh, bg]) => { const s = document.createElement('span'); const i = document.createElement('i'); i.style.background = bg; i.style.borderRadius = sh === 'square' ? '2px' : sh === 'diamond' ? '0' : '50%'; if (sh === 'diamond') i.style.transform = 'rotate(45deg) scale(0.8)'; if (sh === 'ring') i.style.boxShadow = `0 0 0 2px ${VCOL.Abstain}`; s.append(i, document.createTextNode(lab)); k.append(s); });
  k.append(Object.assign(document.createElement('span'), {textContent: 'Colour is the party.'}));
  const t = document.createElement('table'); t.className = 'ei-table'; const hd = t.createTHead().insertRow();
  ['House', 'Party now', 'Aye', 'No', 'Abstain', 'Voted'].forEach((c, i) => { const th = document.createElement('th'); th.textContent = c; if (i > 1) th.className = 'ei-n'; hd.append(th); });
  const tb = t.createTBody();
  const notes = ds.filter(namesHidden).map((d) => Object.assign(document.createElement('p'), {className: 'ei-note', textContent: `${HOUSE[d.house]}, ${d.date}: ${d.names_note}`}));
  if (notes.length === ds.length) { el.append(...notes); return; }
  for (const d of ds.filter((x) => !namesHidden(x))) {
    const vs = rowsOf('votes').filter((v) => v.division_id === d.division_id), c = (v, w) => v.filter((x) => x.vote === w).length;
    d3.rollups(vs, (v) => ({Aye: c(v, 'Aye'), No: c(v, 'No'), Abstain: c(v, 'Abstain'), n: v.length}), (x) => x.party || 'Unknown')
      .sort((a, b) => b[1].n - a[1].n).filter(([p]) => !hParty || p === hParty)
      .forEach(([p, c]) => { const r = tb.insertRow(); [HOUSE[d.house], p, c.Aye, c.No, c.Abstain, c.n].forEach((v, i) => { const td = r.insertCell(); td.textContent = v; if (i > 1) td.className = 'ei-n'; }); });
  }
  const w = document.createElement('div'); w.className = 'ei-scroll'; w.style.maxHeight = '320px'; w.style.overflowY = 'auto'; w.append(t);
  el.append(k, w, ...notes);
});
