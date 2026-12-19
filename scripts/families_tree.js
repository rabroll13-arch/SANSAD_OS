
// ---- family tree (added by scripts/30_families.py) ----
// generations from the confirmed links (a father or mother is one generation above, a spouse the same);
// members are listed eldest generation first, and each family is named after its eldest member
families.forEach(F=>{const g=new Map([[F.ids[0],0]]);let ch=true,n=0;
  while(ch&&n++<60){ch=false;F.edges.forEach(e=>{const d=e.f==='sp'?0:1;
    if(g.has(e.rel_id)&&!g.has(e.mp)){g.set(e.mp,g.get(e.rel_id)+d);ch=true;}else if(g.has(e.mp)&&!g.has(e.rel_id)){g.set(e.rel_id,g.get(e.mp)-d);ch=true;}});}
  const m=Math.min(...g.values());F.ids.forEach(id=>g.set(id,(g.get(id)??m)-m));F.gen=g;
  F.ids.sort((a,b)=>{const A=byId.get(a),B=byId.get(b);return g.get(a)-g.get(b)||(since(A)??9999)-(since(B)??9999)||(born(A)??9999)-(born(B)??9999)||A.n.localeCompare(B.n);});
  F.head=F.ids[0];F.name=`${byId.get(F.head).n} family`;});

// tree view: one family, eldest generation on top. Couples (spouses, or two parents of the same child) sit side by side;
// a child hangs from the middle of its parents by a curved line (solid from a couple or a father, dashed from a mother alone)
let layout='net';
const tree=document.getElementById('tree');
const wrap2=(t,n)=>{if(t.length<=n)return[t];const w=t.split(' ');let a='';const out=[];w.forEach(x=>{if(a&&(a+' '+x).length>n){out.push(a);a=x;}else a=a?a+' '+x:x;});out.push(a);return out.slice(0,2);};
function drawTree(){
  let i=selFam;if(i==null||!famVis(families[i])){const b=fam.querySelector('button[data-fam]');i=b?+b.dataset.fam:null;}
  if(i==null){tree.innerHTML='<p class="empty">No family in this view.</p>';return;}
  const F=families[i],G=F.gen,ord=new Map(F.ids.map((id,k)=>[id,k])),maxG=Math.max(...F.ids.map(id=>G.get(id)));
  const W0=Math.max(320,tree.clientWidth-32),SP=W0<560?122:156,GAP=SP*1.25,RH=186,X=new Map();
  const par=id=>F.edges.filter(e=>e.mp===id&&e.f!=='sp');
  // couples: spouse links, plus two parents of the same child
  const partner=new Map(),pair=(a,b)=>{if(a===b)return;(partner.get(a)||partner.set(a,new Set()).get(a)).add(b);(partner.get(b)||partner.set(b,new Set()).get(b)).add(a);};
  F.edges.forEach(e=>{if(e.f==='sp')pair(e.mp,e.rel_id);});
  F.ids.forEach(id=>{const ps=par(id).map(e=>e.rel_id);if(ps.length===2)pair(ps[0],ps[1]);});
  for(let g=0;g<=maxG;g++){
    const r=F.ids.filter(id=>G.get(id)===g),seen=new Set(),units=[];
    r.forEach(id=>{if(seen.has(id))return;const u=[id];seen.add(id);
      for(let k=0;k<u.length;k++)(partner.get(u[k])||[]).forEach(q=>{if(!seen.has(q)&&G.get(q)===g){seen.add(q);u.push(q);}});
      // the one whose parents are in the tree goes first (left), the partner beside them
      u.sort((a,b)=>(par(b).length>0)-(par(a).length>0)||ord.get(a)-ord.get(b));units.push(u);});
    units.forEach(u=>{const xs=u.flatMap(id=>par(id).map(e=>X.get(e.rel_id))).filter(v=>v!=null);u.want=xs.length?xs.reduce((s,v)=>s+v,0)/xs.length:null;u.k=Math.min(...u.map(id=>ord.get(id)));});
    let mx=0;units.forEach((u,k)=>{if(u.want==null)u.want=g===0?k*GAP*2:(mx+=GAP*2);});
    units.sort((a,b)=>a.want-b.want||a.k-b.k);
    // place each unit centred on what it wants, pushing right to avoid overlaps, then re-centre the row
    let right=-1e9;const pos=[];
    units.forEach(u=>{const w=(u.length-1)*SP;let left=u.want-w/2;if(left<right+GAP)left=right+GAP;u.forEach((id,k)=>pos.push([id,left+k*SP]));right=left+w;});
    const want=units.reduce((s,u)=>s+u.want,0)/units.length,have=units.reduce((s,u)=>{const xs=pos.filter(p=>u.includes(p[0])).map(p=>p[1]);return s+(Math.min(...xs)+Math.max(...xs))/2;},0)/units.length;
    pos.forEach(([id,x])=>X.set(id,x+want-have));
  }
  const x0=Math.min(...X.values()),x1=Math.max(...X.values()),W=Math.max(W0,x1-x0+SP+40),off=(W-(x1-x0))/2-x0,H=(maxG+1)*RH-40;
  const P=id=>[X.get(id)+off,44+G.get(id)*RH],LOW=84,NR=24;   // LOW: below the name labels; NR: half the size of a person's mark
  let s=`<svg width="${W}" height="${H}" role="img" aria-label="Family tree of the ${esc(F.name)}">`;
  // couple links: a short dotted line between partners, at the height of their marks
  const done=new Set();
  partner.forEach((qs,a)=>qs.forEach(b=>{const k=[a,b].sort().join('|');if(done.has(k)||G.get(a)!==G.get(b))return;done.add(k);
    const[xa,y]=P(a),[xb]=P(b),l=Math.min(xa,xb)+NR+2,r=Math.max(xa,xb)-NR-2,sp=F.edges.some(e=>e.f==='sp'&&((e.mp===a&&e.rel_id===b)||(e.mp===b&&e.rel_id===a)));
    s+=Math.abs(xa-xb)<=SP*1.05?`<path d="M${l},${y} H${r}" class="tlink tsp"><title>${esc(byId.get(a).n)} and ${esc(byId.get(b).n)}${sp?': spouses':': parents of the same child'}</title></path>`
      :`<path d="M${xa},${y-NR-2} C${xa},${y-70} ${xb},${y-70} ${xb},${y-NR-2}" class="tlink tsp"><title>${esc(byId.get(a).n)} and ${esc(byId.get(b).n)}: spouses</title></path>`;}));
  // parent to child: from the middle of the couple (or from the single parent), down past the labels, then a smooth curve
  F.ids.forEach(c=>{const ps=par(c);if(!ps.length)return;const[cx,cy]=P(c);
    let sx,sy,cls='tlink',tt;
    if(ps.length===2){const[a,ya]=P(ps[0].rel_id),[b]=P(ps[1].rel_id);sx=(a+b)/2;sy=ya;tt=`${byId.get(ps[0].rel_id).n} and ${byId.get(ps[1].rel_id).n} are parents of ${byId.get(c).n}`;
      s+=`<path d="M${sx},${sy} V${sy+LOW}" class="tlink"/>`;sy+=LOW;}
    else{const[a,ya]=P(ps[0].rel_id);sx=a;sy=ya+LOW;if(ps[0].f==='mo')cls+=' tmo';tt=`${byId.get(ps[0].rel_id).n} is ${RS[ps[0].f].name.toLowerCase()} of ${byId.get(c).n}`;}
    const ym=(sy+cy-NR-2)/2;s+=`<path d="M${sx},${sy} C${sx},${ym} ${cx},${ym} ${cx},${cy-NR-2}" class="${cls}"><title>${esc(tt)}</title></path>`;});
  F.ids.forEach(id=>{const o=byId.get(id),[x,y]=P(id),c=pcol(o.p),y1=since(o),on=id===sel,fm=isFormer(id),nm=wrap2(o.n,18);
    s+=`<g class="tnode" data-id="${id}"><title>${esc(o.n)} · ${esc(o.p)} · ${PM[id]?PM[id]+(fm?'':', sitting '+o.h+' MP'):fm?'former MP':'sitting '+o.h+' MP'}${y1?', first in Parliament '+y1:''}</title>`
      // the person's official photo (sansad.in) inside their mark, ringed in their party's colour; a plain mark where there is none
      +(()=>{const shp=(r,a)=>fm?`<rect x="${x-r}" y="${y-r}" width="${2*r}" height="${2*r}" rx="${r*.3}" ${a}/>`:`<circle cx="${x}" cy="${y}" r="${r}" ${a}/>`,k='tc'+id.replace(/\W/g,'');
        if(!o.ph)return shp(NR-6,`fill="${c}" stroke="${on?'var(--sel)':'var(--ink)'}" stroke-width="${on?3:1.4}"`);
        return `<clipPath id="${k}">${shp(NR-3,'')}</clipPath>`+shp(NR,`fill="${c}"`)
          +`<image href="data:image/jpeg;base64,${o.ph}" x="${x-NR+3}" y="${y-NR+3}" width="${2*NR-6}" height="${2*NR-6}" preserveAspectRatio="xMidYMin slice" clip-path="url(#${k})"/>`
          +shp(NR,`fill="none" stroke="${on?'var(--sel)':c}" stroke-width="${on?4:3}"`);})();
    nm.forEach((t,k)=>{s+=`<text x="${x}" y="${y+NR+18+k*15}" text-anchor="middle" class="tname">${esc(t)}</text>`;});
    const pmL=PM[id]?1:0;if(pmL)s+=`<text x="${x}" y="${y+NR+18+nm.length*15}" text-anchor="middle" class="tsub tpm">${PM[id]}</text>`;
    s+=`<text x="${x}" y="${y+NR+18+(nm.length+pmL)*15}" text-anchor="middle" class="tsub">${esc(o.p)} · ${fm?(y1?'from '+y1:'former'):o.h+(y1?' · from '+y1:'')}</text></g>`;});
  tree.innerHTML=`<div class="treehead"><b>${esc(F.name)}</b><span>${F.since?'in Parliament since '+F.since:''}</span>${F.cross?'<span class="xp">Across parties</span>':''}</div>`+s+'</svg>';
}
tree.addEventListener('click',e=>{const n=e.target.closest('.tnode');if(n)select(n.dataset.id,false);});
document.getElementById('layout').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;layout=b.dataset.l;
  document.querySelectorAll('#layout button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
  const on=layout==='tree';fig.hidden=on;tree.hidden=!on;document.getElementById('key').hidden=on;
  document.querySelectorAll('.howto').forEach(h=>{h.hidden=on;});document.getElementById('treenote').hidden=!on;
  if(on)drawTree();else{fitted=true;fit();}});
new ResizeObserver(()=>{if(layout==='tree')drawTree();}).observe(tree);
