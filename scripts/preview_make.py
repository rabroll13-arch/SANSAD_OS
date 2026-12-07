"""Builds dashboard/_preview.html: the site page plus a small stand-in for the dashboard runtime, for local visual checks only."""
from pathlib import Path
O = Path(__file__).resolve().parent.parent / 'dashboard'
h = (O / 'site.html').read_text(encoding='utf8')
i = h.rindex('<script>')
shim = '''<!doctype html><meta charset="utf8"><body style="margin:0;font-family:system-ui"><script src="https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js"></script><style>:root{--font-anthropic-sans:system-ui;--font-anthropic-serif:Georgia;--cds-font-size-caption:12px;--cds-font-size-body:14px;--cds-font-size-heading:17px;--cds-font-size-title:26px;--cds-gap-xs:4px;--cds-gap-sm:8px;--cds-gap-md:12px;--cds-gap-lg:16px;--cds-gap-xl:24px;--cds-pad-lg:16px;--cds-radius:8px;--cds-font-weight-medium:500}[hidden]{display:none!important}</style><div id="dash-root">'''
rt = '''</div><script>
window.params={election:'LS2024',state:'',seat:'',mapseat:'',boothseat:'50'};const D={},C={},DR={};
const dash=window.dash={params:()=>params,setParams(p){Object.assign(params,p);redraw()},resetParams(){},calc(n,c){C[n]=c},draw(n,f){if(f){DR[n]=f}else run(n)},data(n){if(D[n])return{status:'ok',data:D[n]};return{status:'ok',data:C[n].fn(...C[n].inputs.map(x=>dash.data(x).data))}},colors:['#3987e5'],setLink(){}};
function run(n){document.querySelectorAll('[data-draw="'+n+'"]').forEach(e=>{if(!e.closest('[hidden]')){try{DR[n](e)}catch(x){console.error(n,x)}}})}function redraw(){Object.keys(DR).forEach(run)}
(async()=>{for(const n of ['seats','candidates','elections','parties','booths','boothseats','people','members','divisions','votes','benches'])D[n]=d3.csvParse(await(await fetch(n+'.csv')).text(),r=>{for(const k in r)if(r[k]==='')r[k]=null;return r});D.shapes=await(await fetch('map.json')).json();
const s=document.createElement('script');s.textContent='(()=>{'+document.getElementById('app').textContent+'})()';document.body.append(s);redraw();document.querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>setTimeout(redraw,20)))})();
</script>'''
(O / '_preview.html').write_text(shim + h[:i] + '<script type="text/plain" id="app">' + h[i + 8:] + rt, encoding='utf8')
