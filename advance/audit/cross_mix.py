#!/usr/bin/python3
"""Post-hoc sensitivity to the proportions of the twelve fixed physical conditions.
No changes to controls, test outcomes, or predeclared decisions are made here.
"""
import sys,os,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
import numpy as np
A=Path('analysis/results/curve_cross')
B=Path('analysis/cross_mix')
def slow(d,r):
    from scipy.optimize import linprog
    n=len(d);I=np.eye(n);v=np.ones(n)/n
    opt=linprog(np.r_[d,np.zeros(n)],
        A_ub=np.vstack([np.c_[I,-I],np.c_[-I,-I],np.r_[np.zeros(n),np.ones(n)]]),
        b_ub=np.r_[v,-v,2*r],A_eq=np.r_[np.ones(n),np.zeros(n)][None,:],b_eq=np.ones(1),
        bounds=(0,1),method='interior-point',options={'tol':1.e-10})
    assert opt.success
    return opt.fun
def worst(d,r):
    d=np.asarray(d);n=len(d);w=np.ones(n)/n
    order=np.argsort(d,kind='stable');low=order[0]
    for i in order[:0:-1]:
        q=min(w[i],r)
        w[i]-=q;w[low]+=q;r-=q
        if r<=0:break
    assert w.min()>-1e-10 and abs(w.sum()-1)<1.e-8
    return w@d,w
def reach(d,h):
    if d.min()>h+1e-12:return ''
    if d.mean()<=h+1e-12:return 0.
    left=0.;right=1.-1./len(d)
    for k in range(60):
        mid=(left+right)*.5
        if worst(d,mid)[0]<=h:left,right=left,mid
        else:left=mid
    assert abs(worst(d,right)[0]-h)<=1e-9
    return right
def check():
    rng=np.random.default_rng(90409);err=0.
    for j in range(40):
        d=rng.integers(-120,150,12)/200
        if j<4:d[:]=.25
        r=rng.uniform(0,1) if j>1 else float(j)
        v,w=worst(d,r);z=slow(d,r);err=max(err,abs(z-v))
        assert abs(z-v)<=1.e-7 and np.linalg.norm(w-1/12,1)<=2*r+1.e-9
    print('PASS',stamp(),'40 direct LP checks',err,flush=True)
def prepare():
    check()
    tests=[(q['ref'],q['other']) for q in get_csv(A/'effects.csv') if q['confirmatory']=='1']
    assert len(tests)==6
    index={};labels=set();ids=set();src=set()
    for x in get_csv(A/'paired.csv.gz'):
        k=(x['ref'],x['other'])
        if k not in tests:continue
        cell=x['family'],int(x['count']),int(float(x['width']))
        labels.add(cell);ids.add(x['id']);p=(k,x['id'],cell)
        assert p not in index
        index[p]=tuple(float(x[t+'_d']) for t in ['success','risk','gain'])
        src.update((x['path_'+s],x['sha_'+s]) for s in 'ab')
    assert len(index)==14400 and len(src)==3600 and len(ids)==400 and len(labels)==12
    assert all(digest(p)==h for p,h in src)
    groups=['port','coil'];labels=sorted(labels,key=lambda v:(groups.index(v[0]),v[2],v[1]))
    order={t:sorted(v for v in ids if v.startswith(t+'_')) for t in groups}
    assert all(len(v)==200 for v in order.values())
    core={t:np.array([[index[t,j,g] for j in order[g[0]]] for g in labels]) for t in tests}
    rng=np.random.default_rng(749297)
    weights=np.stack([rng.multinomial(200,np.ones(200)/200,20000) for _ in groups],axis=0)
    table=[];rates=[];env=[];omit=[];controls=[]
    m=1./12
    for t,z in core.items():
        easy=dict(ref=t[0],other=t[1])
        parent,=[r for r in get_csv(A/'effects.csv') if (r['ref'],r['other'])==t]
        effects=z.mean(axis=1);d=effects[:,0]
        assert abs(d.mean()-float(parent['success_d']))<1.e-10
        # A cell uses one row from each of its 200 mothers. All other cells
        # of the same family use exactly the same multiplicities.
        rep=np.hstack([(weights[i]@z[6*i:6*(1+i),:,0].T)/200 for i in range(2)])
        for i,(family,n,width) in enumerate(labels):
            row=dict(**easy,family=family,count=n,width=width,success=d[i],net=int(round(d[i]*200)),
                risk=effects[i,1],gain=effects[i,2],more=int((z[i,:,0]>0).sum()),less=int((z[i,:,0]<0).sum()))
            row['lo'],row['hi']=np.percentile(rep[:,i],[2.5,97.5])
            table.append(row)
            a=(rep.sum(axis=1)-rep[:,i])/11
            raw=(d.sum()-d[i])/11
            omit.append(dict(**row,remaining=raw,rem_net=int(round(raw*2200)),rem_lo=np.percentile(a,2.5),rem_hi=np.percentile(a,97.5)))
        peak=int(np.argmax(d));bad=int(np.argmin(d))
        rates.append(dict(**easy,full=d.mean(),min=d.min(),max=d.max(),
              best='_'.join(map(str,labels[peak])),least='_'.join(map(str,labels[bad])),
              radius3=reach(d,.03),radius0=reach(d,0),rad5=worst(d,.05)[0],
              rad10=worst(d,.10)[0]))
        for j in range(221):
            r=j/240
            lo,w=worst(d,r);minus,u=worst(-d,r)
            env.append(dict(**easy,tv=r,worst=lo,best=-minus))
        for alt in ('G','V','U'):
            if alt>=t[0][1]:continue
            q=('R'+alt,t[1][0]+alt)
            diff=z[:,:,0]-core[q][:,:,0]
            v=(weights[0]@diff[:6].sum(axis=0)+weights[1]@diff[6:].sum(axis=0))/2400
            controls.append(dict(**easy,base=q[0],control=q[1],d=diff.mean(),lo=np.percentile(v,2.5),hi=np.percentile(v,97.5)))
    for name,data in [('cells',table),('radius',rates),('bounds',env),('leave',omit),('between',controls)]:save_csv(B/(name+'.csv'),data)
    print('PASS',stamp(),len(table),'cells',len(omit),'omissions',len(controls),'cross-pool interactions',flush=True)
if __name__=='__main__':os.chdir(root);prepare()

