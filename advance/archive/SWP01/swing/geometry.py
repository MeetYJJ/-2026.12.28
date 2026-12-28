#!/usr/bin/python3
"""Fresh validation and withheld mixtures. The evaluator can read the worlds."""
from profiles import *
import numpy as np
def inspect_geometry(g,probe,guard):
    scenes0=g['scenes'];ty=g['type']
    ispair=ty.startswith('pair')
    controls=ty.endswith('pin')
    twin=ty.startswith("double")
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
    elif twin:
        target=[(doors,h,n,w) for doors in (1,2) for h in (66,80) for n in (2,5) for w in (70,82)]
        assert [(x['doors'],x['entrance'],x['n'],x['width']) for x in scenes0]==target
        for i in range(8):
            a,b=[x['geom'] for x in (scenes0[i],scenes0[i+8])]
            assert b[:len(a)]==a and len(b)==len(a)+4
            assert all(6<=t['c'][1]-t['h'][1]<10 and t['tag']=='entry' for t in b[-4:])
            assert all(20<=t['c'][1]-t['h'][1] and t['c'][1]+t['h'][1]<35 and t['tag']=='entry' for t in a[-4:])
        for j in range(16):
            if j%4<2:
                a,b=[x['geom'] for x in (scenes0[j],scenes0[j+2])]
                assert len(a)<len(b) and all(t in b for t in a)
    elif controls:assert [x['entrance'] for x in scenes0]==[0,-1]
    else:
        assert ty in ['coil','port','slot','rail']
        assert [(x['n'],x['width']) for x in scenes0]==[(m,d) for m in g['counts'] for d in g['widths']]
        for i in range(4):
            a,b=[x['geom'] for x in (scenes0[i],scenes0[i+4])]
            assert len(a)<len(b) and all(t in b for t in a)
    a=probe(dict(worlds=[dict(geom=w['geom']) for w in scenes0]))
    assert len(a)==len(scenes0)
    if ispair:assert all(a[i+4]['changed'][i]==0 for i in range(4))
    if twin:assert all(a[i+8]['changed'][i]==0 for i in range(8))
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
           paired=int(ispair or controls or twin),valid=v['valid'],trials=g['cert']['attempts'],
           nposes=len(path),geom_sha=sha(encode(w['geom'])))
def collect(split):
    test=split=='sample'
    name='curve_swing_sample' if test else NAMES[split]
    opts=distributions(split)
    if not test:
        scenes(name,opts);integrity(name)
        seeds={x['seed'] for x in expand(opts)}
        for p in Path('data/scenes').glob('*/worlds.json'):
            if p.parent.name!=name:
                present={int(z['id'].split('_')[-1]) for z in read(p) if z['id'].split('_')[-1].isdigit()}
                assert not seeds.intersection(present),p
        locks('scenes-'+name,['data/scenes/'+name+'/'+k+'.json' for k in ('spec','worlds')])
    links=[digest(p) for p in [GENERATOR,'swing/geometry.py','audit/entry','audit/arc_guard','config/arm.json']]
    out=[]
    with Pipe(GENERATOR) as sim,Pipe('audit/entry') as axial,Pipe('audit/arc_guard') as audit:
        for k,job in enumerate(expand(opts)):
            ident=job['type']+'_'+str(job['seed'])
            f=Path('data/swing_sample',ident+'.json.gz') if test else fpath(name,ident)
            x=sim(job)
            if test:
                assert sim(job)==x
                dump(f,x)
            else:assert read(f)==x
            r0=Path('review/swing_geometry',ident+'.json')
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
    expected={'sample':184,'dev':448,'val':1344,'test':5376,'twin':1280,'pin':320}[split]
    assert len(out)==len(hashes)==expected,(len(out),len(hashes),expected)
    for q in Path('analysis/curve_geometry').glob('curve_swing_*.csv'):
        if q.stem!=name:assert not hashes.intersection(r['geom_sha'] for r in get_csv(q))
    if not test:
        previous={r['geom_sha'] for r in get_csv('analysis/curve_geometry/curve_swing_sample.csv')}
        assert not previous.intersection(hashes)
    save_csv('analysis/curve_geometry/'+name+'.csv',({k:r[k] for k in sorted(r)} for r in out))
    print('PASS',stamp(),name,len(hashes),'unique, witnesses and first views, min guard',min(r['audit'] for r in out),flush=True)
if __name__=='__main__':collect('sample')

