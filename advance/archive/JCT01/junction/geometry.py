#!/usr/bin/python3
"""Geometry, certificates, and causal matching checks, separate from policies."""
import sys,numpy as np,os
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ['curve','scripts','audit']]
from base import *
PLAN={'sample':(1820000,12),'dev':(1821000,24),'val':(1822000,48),'test':(1830000,320)}
def config(s):
    a,n=PLAN[s]
    return dict(version='JCT01',generator='junction/generator',design=[dict(type='elbow',start=a,size=n)])
def verify_group(g,axial,guard):
    paths=g['witnesses']
    q=g['scenes']
    assert len(q)==12 and len(paths)==2
    assert [(w['entrance'],w['n'],w['width']) for w in q[:8]]==[(h,n,d) for h in [68,80] for n in [1,4] for d in [72,86]]
    for j in (0,1,4,5):
        assert q[j+2]['geom'][:len(q[j]['geom'])]==q[j]['geom']
    for base in [0,4]:
        for j in (0,2):
            for u,v in zip(q[base+j]['ports'],q[base+j+1]['ports']):
                assert all(u[k]==v[k] for k in u if k!='diameter')
    assert 9.-1.e-10<=np.linalg.norm(g['initial'])<=12.+1.e-10
    for w in q[:8]+[q[8]]:
        hole=w['ports'][0]
        assert np.linalg.norm(np.array(hole['c'])[::2]-g['initial'])<1.e-9
        assert hole['diameter']*.5-np.linalg.norm(g['initial'])>np.hypot(1.10,.825)*(hole['c'][1]+hole['thickness']*.5)
    a=axial(dict(worlds=[dict(geom=w['geom']) for w in q]))
    for i in range(4):assert a[i+4]['changed'][i]==0
    assert a[9]['changed'][2]==a[9]['changed'][6]==a[10]['changed'][8]==0
    assert a[11]['deep']==0
    for i,(w,v) in enumerate(zip(q,a)):
        assert v['valid']>0
        authentic=w['path']>=0
        if authentic:
            path=paths[w['path']]
            assert path[-1]['tip'][1]>=310 and len(path)<=26
            result=guard(dict(geom=w['geom'],items=[dict(path=path)]))[0]
            assert result['unproved']==0 and result['lower_mm']>0 and result['steps']==len(path)-1
            assert w['support']['ok'] and w['support']['lower']>.2
        else:
            assert i==11 and w['kind']=='closed'
        yield dict(family=g['type'],seed=g['seed'],idx=i,kind=w['kind'],gate=w['entrance'],n=w['n'],width=w['width'],
            geom_sha=sha(encode(w['geom'])),trials=g['cert']['attempts'],mech_rej=g['cert']['mechanical'],
            geom_rej=g['cert']['geometry'],support_mm=w['support']['lower'] if authentic else '',
            lower=result['lower_mm'] if authentic else '',axial=v['gap'],blocked=int(v['gap']<=0),valid=v['valid'],deep=v['deep'],
            offset=np.linalg.norm(g['initial']),turn=np.linalg.norm(g['direction']),
            frames=len(path) if authentic else '',bend_deg=max(x['max_deg'] for x in path) if authentic else '',
            spool=max(x['peak_mm'] for x in path) if authentic else '',y=path[-1]['tip'][1] if authentic else '')
def geometry(split):
    test=split=='sample'
    name='curve_junction_'+split
    opts=config(split)
    if not test:
        scenes(name,opts);integrity(name)
        locks('scenes-'+name,['data/scenes/'+name+'/'+k for k in ('spec.json','worlds.json')])
    out=[]
    tag=[digest(p) for p in ('junction/generator','junction/geometry.py','audit/entry','config/arm.json','audit/arc_guard')]
    with Pipe(opts['generator']) as gen,Pipe('audit/entry') as axial,Pipe('audit/arc_guard') as guard:
        for i,j in enumerate(expand(opts)):
            identity='elbow_'+str(j['seed'])
            path=fpath(name,identity) if not test else Path('data/junction_sample',identity+'.json.gz')
            g=gen(j)
            if test:
                assert gen(j)==g
                dump(path,g)
            else:assert read(path)==g
            stamp0=sha(encode([tag,digest(path)]))
            dest=Path('review/junction_geometry')/(identity+'.json')
            if not test and dest.is_file():
                d=read(dest)
                assert d['key']==stamp0 and d['sha']==sha(encode(d['rows']))
                rows=d['rows']
            else:
                rows=list(verify_group(g,axial,guard))
                dump(dest,dict(key=stamp0,rows=rows,sha=sha(encode(rows))))
            out.extend(rows)
            if test or i%24==23:
                print(stamp(),name,j['seed'],g['cert']['attempts'],'attempts',sum(int(r['blocked']) for r in rows[:8]),'blocks',flush=True)
    assert len({x['geom_sha'] for x in out})==len(out)==PLAN[split][1]*12
    if not test:
        samples={r['geom_sha'] for r in get_csv('analysis/curve_geometry/curve_junction_sample.csv')}
        assert not samples.intersection(x['geom_sha'] for x in out)
    save_csv('analysis/curve_geometry/'+name+'.csv',({k:r[k] for k in sorted(r)} for r in out))
    good=[r for r in out if r['idx']!=11]
    print('PASS',stamp(),name,len(out),'worlds',len(good),'witnesses',min(r['support_mm'] for r in good),
          min(r['lower'] for r in good),max(r['trials'] for r in good),'max attempts',flush=True)
if __name__=='__main__':
    os.chdir(root);geometry('sample')

