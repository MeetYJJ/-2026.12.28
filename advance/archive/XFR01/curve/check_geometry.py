#!/usr/bin/python3
"""Check the new generator without invoking a decision algorithm."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
import numpy as np
def design(t,n):
    return [dict(type=kind,start=seed+t,size=n,counts=counts,widths=widths)
        for kind,seed,counts,widths in [('port',930000,[2,5],[68,76,94]),('coil',940000,[2,8],[82,92,110])]]
def check_one(g,v):
    path=g['witness']
    assert path[-1]['tip'][1]>=310
    assert len(path)<=26
    assert len(g['scenes'])==len(v)==6
    for j,(w,d) in enumerate(zip(g['scenes'],v)):
        c=w['support'];assert c['ok'] and c['lower']>.2
        assert d['valid']>0
        yield dict(family=g['type'],seed=g['seed'],idx=j,n=w['n'],width=w['width'],geom_sha=sha(encode(w['geom'])),
                   trials=g['cert']['attempts'],mech_rej=g['cert']['mechanical'],geom_rej=g['cert']['geometry'],
                   support_mm=c['lower'],axial=d['gap'],blocked=int(d['gap']<=0),valid=d['valid'],deep=d['deep'],frames=len(path),
                   bend_deg=max(x['max_deg'] for x in path),spool=max(x['peak_mm'] for x in path),y=path[-1]['tip'][1])
def check(k):
    smoke=k=='smoke'
    entries=design(0,8) if smoke else read('data/scenes/'+k+'/spec.json')['design']
    rows=[]
    with Pipe('curve/generator') as mk,Pipe('audit/entry') as axial:
        for i,j in enumerate(expand(dict(design=entries))):
            g=mk(j)
            if smoke:
                assert mk(j)==g
                dump('data/curve_smoke/'+j['type']+'_'+str(j['seed'])+'.json.gz',g)
            else:
                path=fpath(k,'%s_%d'%(j['type'],j['seed']))
                assert read(path)==g
            v=axial(dict(worlds=[dict(geom=w['geom']) for w in g['scenes']]))
            rows.extend(check_one(g,v))
            if smoke or i%40==39:print(stamp(),k,j['type'],j['seed'],g['cert']['attempts'],'attempt(s)',sum(x['gap']<=0 for x in v),'axial blocks',flush=True)
    assert len({z['geom_sha'] for z in rows})==len(rows)
    for group in ('port','coil'):
        p=[x for x in rows if x['family']==group]
        print(stamp(),group,len(p),'mean/worst attempts',sum(t['trials'] for t in p)/len(p),max(t['trials'] for t in p),
              'axial blocks',sum(t['blocked'] for t in p),'low',min(t['support_mm'] for t in p),'min y',min(t['y'] for t in p))
    save_csv('analysis/curve_geometry/'+k+'.csv',rows)
    print('PASS',stamp(),k,len(rows),'witnesses, regenerated',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for k in sys.argv[1:]:check(k)

