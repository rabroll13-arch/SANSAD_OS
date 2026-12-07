# header fingerprint by report type over state elections
import json,openpyxl,re
from pathlib import Path
R=Path(__file__).resolve().parent.parent
def path(m):
    p=R/m['file']
    if p.suffix=='.xls': p=R/'converted'/p.parent.name/(p.stem+'.xlsx')
    return p
if __name__=='__main__':
    import sys
    man=json.load(open(R/'data/manifest.json',encoding='utf8'))
    pat=re.compile(sys.argv[1],re.I); n=int(sys.argv[2]); cats=set(map(int,sys.argv[3].split(','))) if len(sys.argv)>3 else None
    seen={}
    for m in man:
        if not pat.search(m['title']) or (cats and m['category_id'] not in cats): continue
        ws=openpyxl.load_workbook(path(m),data_only=True).worksheets[0]
        rows=[[v for v in r] for r in ws.iter_rows(max_row=n,values_only=True)]
        key=json.dumps([r for r in rows[:4] if sum(isinstance(v,(int,float)) for v in r)<3],default=str)
        print('##',m['category_id'],m['title'],ws.dimensions, 'same as %s'%seen[key] if key in seen else '')
        if key in seen: continue
        seen[key]=m['category_id']
        for r in rows: print('  ',[v for v in r])
