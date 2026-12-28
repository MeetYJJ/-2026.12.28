#!/usr/bin/python3
"""Fresh validation and withheld mixtures. The evaluator can read the worlds."""
from scheme import *
import numpy as np
def inspect_geometry(g,probe,guard):
    scenes0=g['scenes'];ty=g['type']
    ispair=ty.startswith('pair')
    controls=ty.endswith('pin')
    seed=g['seed']
    if ispair:
        gate=[68,80][seed%2] if ty=='pairport' else [66,78][seed%2]
        n,d=([1,4],[72,86]) if ty=='pairport' else ([2,5],[70,82])
        assert [(x['entrance'],x['n'],x['width']) for x in scenes0]==[(i,m,w) for i in [0,gate] for m in n for w in d]
        for i in range(4):
            a,b=[x['geom'] for x in (scenes0[i],scenes0[i+4])]
            assert len(b)>len(a) and all(t in b for t in a)
        for i in (0,1,4,5):
            a,b=[x['geom'] for x in (scenes0[i],scenes0[i+2])]
            assert a==b[:len(a)]
    elif controls:assert [x['entrance'] for x in scenes0]==[0,-1]
    else:
        assert ty in ['coil','port']
        assert [(x['n'],x['width']) for x in scenes0]==[(m,d) for m in g['counts'] for d in g['widths']]
    a=probe(dict(worlds=[dict(geom=w['geom']) for w in scenes0]))
    assert len(a)==len(scenes0)
    if ispair:assert all(a[i+4]['changed'][i]==0 for i in range(4))
    if controls:assert a[1]['changed'][0]==0
    path=g['witnesses'][0] if 'witnesses' in g else g['witness']
    assert len(path)<=26 and path[-1]['tip'][1]>=310 and g['cert']['ok']
    assert max(x['max_deg'] for x in path)<=25+1.e-6
    for i,(w,v) in enumerate(zip(scenes0,a)):
        assert w['support']['ok'] and w['support']['lower']>.2
        result=guard(dict(geom=w['geom'],items=[dict(path=path)]))[0]
        assert result['unproved']==0 and result['lower_mm']>0 and result['steps']==len(path)-1
        assert v['valid'] and len(w['geom'])>0
        yield dict(family=ty,seed=seed,idx=i,n=w['n'],width=w['width'],entrance=w.get('entrance',''),
           near=w.get('kind','passage'),support=w['support']['lower'],audit=result['lower_mm'],axial=v['gap'],
           paired=int(ispair or controls),valid=v['valid'],trials=g['cert']['attempts'],
           nposes=len(path),geom_sha=sha(encode(w['geom'])))
def collect(split):
    test=split=='sample'
    name='curve_relay_sample' if test else NAMES[split]
    opts=distributions(split)
    if not test:
        scenes(name,opts);integrity(name)
        seeds={x['seed'] for x in expand(opts)}
        for p in Path('data/scenes').glob('*/worlds.json'):
            if p.parent.name!=name:
                present={int(z['id'].split('_')[-1]) for z in read(p) if z['id'].split('_')[-1].isdigit()}
                assert not seeds.intersection(present),p
        locks('scenes-'+name,['data/scenes/'+name+'/'+k+'.json' for k in ('spec','worlds')])
    if split=='plain':
        assert all(x['n']==16 for x in keys(name))
        return
    links=[digest(p) for p in [GENERATOR,'relay/geometry.py','audit/entry','audit/arc_guard','config/arm.json']]
    out=[]
    with Pipe(GENERATOR) as sim,Pipe('audit/entry') as axial,Pipe('audit/arc_guard') as audit:
        for k,job in enumerate(expand(opts)):
            ident=job['type']+'_'+str(job['seed'])
            f=Path('data/relay_sample',ident+'.json.gz') if test else fpath(name,ident)
            x=sim(job)
            if test:
                assert sim(job)==x
                dump(f,x)
            else:assert read(f)==x
            r0=Path('review/relay_geometry',ident+'.json')
            chk=sha(encode([links,digest(f)]))
            if not test and r0.is_file():
                q=read(r0)
                assert chk==q['key'] and q['sha']==sha(encode(q['rows']))
                rows=q['rows']
            else:
                rows=list(inspect_geometry(x,axial,audit))
                dump(r0,dict(key=chk,rows=rows,sha=sha(encode(rows))))
            out+=rows
            if k%40==39:print(stamp(),name,k+1,'mothers',len(out),'witnesses',flush=True)
    hashes={r['geom_sha'] for r in out}
    assert len(out)==len(hashes)==(320 if split=='pin' else SIZES[split][1]*5*8)
    if not test:
        previous={r['geom_sha'] for r in get_csv('analysis/curve_geometry/curve_relay_sample.csv')}
        assert not previous.intersection(hashes)
    save_csv('analysis/curve_geometry/'+name+'.csv',({k:r[k] for k in sorted(r)} for r in out))
    print('PASS',stamp(),name,len(hashes),'unique, witnesses and first views, min guard',min(r['audit'] for r in out),flush=True)
if __name__=='__main__':collect('sample')

