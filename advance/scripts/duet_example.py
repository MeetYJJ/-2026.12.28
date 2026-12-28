#!/usr/bin/python3
"""Extract the complete set of two-point cells in the DPT01 development check.
Run duet/check_flow.py first when reproducing this small control batch.
"""
from common import *
from metrics import get_csv,save_csv
import sys
def extract(home):
    os.chdir(root)
    path=home/'analysis/curve_duet_debug'
    rows=list(get_csv(path/'certificates.csv'))
    mixed=[x for x in rows if int(x['joint'])]
    src=path/'supports.csv.gz'
    pts=list(get_csv(src))
    assert len(rows)==29 and len(mixed)==1 and len(pts)==4
    r=mixed[0]
    assert all((x['id'],x['idx'],x['tick'])==(r['id'],r['idx'],r['tick']) for x in pts)
    assert r['id']=='plain_2320044' and r['idx']=='4' and r['tick']=='10'
    assert r['needs_coupling']==r['joint']=='4' and r['cells']=='34'
    f=home/r['src']
    assert digest(f)==r['sha']
    g=read(f)[4]['steps'][10]['plan']['extra']
    assert g['basis']=='joint'
    bycode={x['code']:x for x in g['cells'] if x['kind']=='joint'}
    assert set(bycode)=={int(x['code']) for x in pts}
    for x in pts:
        z=bycode[int(x['code'])]
        assert abs(z['weight']-float(x['weight']))<1.e-10 and abs(z['U']-float(x['joint']))<1.e-8
    out=Path('analysis/duet')
    save_csv(out/'example.csv',pts)
    save_csv(out/'increments.csv',list(get_csv(path/'increments.csv')))
    dump(out/'example.json',dict(id=r['id'],idx=4,tick=10,rows=len(rows),paired=len(mixed),cells=r['cells'],
         scene_hash=digest(home/'data/scenes/curve_duet_debug/plain_2320044.json.gz'),extra=g,
         sources={str(s.relative_to(home)):digest(s) for s in [f,src,path/'increments.csv',path/'certificates.csv']}))
    print('PASS',stamp(),home,len(rows),'proofs',len(bycode),'joint cells')
if __name__=='__main__':extract(Path(sys.argv[1] if len(sys.argv)>1 else 'review/duet/67c1f0b7d48ada'))

