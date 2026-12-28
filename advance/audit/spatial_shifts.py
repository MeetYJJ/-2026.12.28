#!/usr/bin/python3
"""Post-hoc, family-wide finite-sample checks for the main 4 x 4 study.
No role in method selection or the seven original primary contrasts.
"""
from pathlib import Path
import sys,gzip,csv,math,itertools
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import checked,save_csv,stamp,root,digest,dump
from confirmation import adjust,signs
def conditional(u,v):
    # Conditional two-sided p for paired binary observations. No mid-p.
    m=u+v
    if m==0:return 1.
    t=min(u,v)
    return min(1.,2*sum(math.comb(m,i) for i in range(t+1))/(1<<m))
def run():
    src=Path('analysis/results/main')
    folder=Path('analysis/grid_audit')
    checked('confirm');checked('comparison')
    cells=list(csv.DictReader((src/'grid_pairs.csv').open()))
    raw={}
    tags=sorted(set(r['tag'] for r in cells)-{'R2'})
    assert len(tags)==32
    with gzip.open(src/'paired.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            assert r['ref']=='R2'
            tag=r['other']
            if tag=='R2':continue
            g=r['family'];n=int(float(r['count']));w=float(r['width']);i=r['id']
            a=raw.setdefault((g,n,w,tag),{})
            assert i not in a
            a[i]=(int(float(r['success_d'])),int(float(r['risk_d'])))
    assert len(raw)==1024
    out=[];shapes={}
    for c in cells:
        if c['tag']=='R2':continue
        g=c['family'];n=int(float(c['obstacles']));w=float(c['width']);tag=c['tag']
        box=raw[g,n,w,tag]
        assert len(box)==int(c['n'])==200
        keys=sorted(box)
        assert shapes.setdefault(g,keys)==keys
        x=np.array([box[k] for k in keys],int)
        for j,outcome in enumerate(('success','risk')):
            prefix='' if not j else 'risk_'
            u,v=[int((x[:,j]==z).sum()) for z in (1,-1)]
            assert (u,v)==(int(c[prefix+'ref_only']),int(c[prefix+'other_only']))
            est=(u-v)/len(x)
            assert abs(est-float(c['d_'+outcome+'_mean']))<1e-10
            p=conditional(u,v)
            out.append(dict(family=g,count=n,width=w,other=tag,outcome=outcome,n=200,plus=u,minus=v,estimate=est,
                        lo=c['d_'+outcome+'_lo'],hi=c['d_'+outcome+'_hi'],p=p))
    assert len(out)==2048
    def correct(rows):
        pv=adjust({i:r['p'] for i,r in enumerate(rows)})
        for i,r in enumerate(rows):r.update(holm=pv[i],family_size=len(rows),below05=int(pv[i]<.05))
    correct(out)
    save_csv(folder/'all_cells.csv',out)
    chosen=[]
    for tag in tags:
        for endpoint in ('success','risk'):
            r=[v for v in out if v['other']==tag and v['outcome']==endpoint]
            assert len(r)==32
            chosen.append(dict(other=tag,outcome=endpoint,min_d=min(z['estimate'] for z in r),max_d=max(z['estimate'] for z in r),
                positive=sum(z['estimate']>0 for z in r),negative=sum(z['estimate']<0 for z in r),
                holm_pos=sum(z['estimate']>0 and z['below05'] for z in r),holm_neg=sum(z['estimate']<0 and z['below05'] for z in r)))
    save_csv(folder/'directions.csv',chosen)
    rows=[];seed=410720
    for g in sorted(shapes):
        ns=sorted({j[1] for j in raw if j[0]==g});ws=sorted({j[2] for j in raw if j[0]==g})
        assert len(ns)==len(ws)==4
        fam=[];numbers=[]
        for label in tags:
            v=np.array([[[raw[g,n,w,label][key] for w in ws]for n in ns] for key in shapes[g]],dtype=int)
            assert v.shape==(200,4,4,2)
            for name,a,den in (
                ('wide_minus_narrow',(v[:,:,-1]-v[:,:,0]).sum(1),4),
                ('many_minus_few',(v[:,-1]-v[:,0]).sum(1),4),
                ('interaction',(v[:,-1,-1]-v[:,0,-1])-(v[:,-1,0]-v[:,0,0]),1)):
                for j,kind in enumerate(('success','risk')):
                    t=a[:,j];x,y=signs([int(s) for s in t])
                    fam.append(dict(family=g,other=label,contrast=name,outcome=kind,n=len(t),den=den,
                        estimate=t.mean()/den,positive=int((t>0).sum()),negative=int((t<0).sum()),p=x/y))
                    numbers.append(t/den)
        # Same indices for all contrasts. Each group contains all 16 cells.
        vals=np.array(numbers)
        weights=np.random.RandomState(seed).multinomial(200,np.ones(200)/200.,size=20000)/200.
        u=np.percentile(weights@vals.T,[2.5,97.5],axis=0)
        for j,r in enumerate(fam):r.update(lo=u[0,j],hi=u[1,j])
        rows.extend(fam)
    assert len(rows)==384
    correct(rows)
    save_csv(folder/'crossed.csv',rows)
    dump(folder/'inputs.json',dict(created=stamp(),exploratory=True,ref='R2',seed=seed,boot=20000,inputs={k:digest(src/k) for k in ['grid_pairs.csv','paired.csv.gz']},
       script=digest(__file__),cells=len(out),interactions=len(rows)))
    print(stamp(),'PASS cell checks',len(out),'and interactions',len(rows),flush=True)
if __name__=='__main__':run()

