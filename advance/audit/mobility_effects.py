#!/usr/bin/python3
"""Exploratory paired movement-budget effects, including across-budget bands."""
from mobility import *
import itertools
def compare(sets):
    # A comparison mask is not chosen from the outcome.
    labels='R2 R4 TBSc H0 P3F Q8 Contour Deep Work VisualWork'.split()
    if 'comparison' in sets:labels+='P0 P0F P3 P3F_peak Push Coverage'.split()
    sources={};table={};groups=None
    cond=[(k,lim) for k in LIMS for lim in LIMS[k]]+[('all',-1)]
    for name in sets:
        cfg,idx=check_all(name);inputs={(x['id'],x['tag']):x for x in idx}
        base=Path('data')/'mobility'/name
        code=digest('audit/mobility.py')
        stats={(v['tag'],v['axis'],float(v['limit'])):v for v in get_csv('analysis/mobility/'+name+'.csv') if v['family']=='all'}
        for tag in cfg['methods']:
            if tag not in labels:continue
            rows=sorted([k for k,t in inputs if t==tag])
            if groups is None:groups=rows
            assert len(rows)==400 and groups==rows
            data=[]
            for rid in rows:
                s=read(base/rid/(tag+'.json.gz'));raw=inputs[rid,tag]
                assert s['lock']==sha(encode([raw,code])) and raw['n']==16
                assert s['hash']==sha(encode(s['data']))
                data.append(s['data']['sum'])
            x=np.asarray(data)[:,:,:3]/16.
            x[:,:,0]/=12500.
            for (axis,budget),m in zip(cond,x.mean(axis=0)):
                z=stats[tag,axis,budget]
                assert all(abs(val-float(z[col]))<1.e-10 for val,col in zip(m,['gain','reach','risk']))
            table[tag]=x
            sources[tag]=name
            print(stamp(),tag,'read',len(rows),flush=True)
    assert len(table)==len(labels)
    assert all(x.startswith('duct_') for x in groups[:200]) and all(x.startswith('matrix_') for x in groups[200:])
    rng=np.random.RandomState(733108)
    W=np.hstack([rng.multinomial(200,np.full(200,.005),20000) for _ in range(2)])/400.
    out=[];folder=Path('analysis/mobility')
    for label in labels[1:]:
        d=table['R2']-table[label]
        for j,metric in enumerate(['gain','reach','risk']):
            point=d[:,:,j].mean(0)
            z=W@np.ascontiguousarray(d[:,:,j])
            a,b=np.percentile(z,[2.5,97.5],axis=0)
            band=float(np.percentile(np.abs(z-point[None,:]).max(axis=1),95))
            for i,(axis,limit) in enumerate(cond):
                out.append(dict(ref='R2',other=label,metric=metric,axis=axis,limit=limit,
                                groups=400,episodes=6400,d=point[i],lo=a[i],hi=b[i],sim_lo=max(-1,point[i]-band),
                                sim_hi=min(1,point[i]+band),sim_radius=band))
        print(stamp(),'bands',label,flush=True)
    save_csv(folder/('effects.csv' if len(sets)>1 else 'effects_confirm.csv'),out)
    print('PASS',len(out),'grouped estimates')
if __name__=='__main__':
    os.chdir(root)
    compare(sys.argv[1:] or ['confirm','comparison'])

