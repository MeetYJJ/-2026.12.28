#!/usr/bin/python3
"""Retrospective synthesis. Only independent identical camera / controller cohorts.
Command selftest performs finite null checks independently of simulation data.
"""
from pool_runs import *
import base64,itertools,functools
from fractions import Fraction
import confirmation
from cross_mix import worst,reach
BATCH=20000
LEVEL=.05/(2*len(CROSS))
LAM=[2.**-k for k in range(11)]
CELLS=[(a,k,w) for a,n,width in [('port',[2,5],[68,76,94]),('coil',[2,8],[82,92,110])] for w in width for k in n]
TITLES=['success','risk','gain','q','wire','y','contact']
def tilt_factors(q,d=6):
    bins=collections.Counter(q)
    assert min(bins)>=-d and max(bins)<=d
    return [(-math.inf if z==1. and bins[-d] else
             math.fsum(n*math.log1p(z*v/d) for v,n in bins.items())) for z in LAM]
def lower(q,alpha=LEVEL,d=6):
    logs=tilt_factors(q,d)
    lo,hi=-1.,1.
    for _ in range(60):
        m=(lo+hi)*.5
        if m<=-1.:break
        vals=[a-len(q)*math.log1p(m*t) for t,a in zip(LAM,logs)]
        top=max(vals);logmix=top+math.log(math.fsum(math.exp(z-top) for z in vals)/len(LAM))
        if logmix>=-math.log(alpha):lo=m
        else:hi=m
    return lo
def fixed_lower(q,alpha=LEVEL,d=6):
    return confirmation.gmean([v+d for v in q],d)*alpha**(1/len(q))-1.
def exactsign(a):
    # Each + or - on the absolute integer cluster contrast has weight 1/2.
    # Count subsets below the smaller tail, without approximation.
    z=[abs(int(k)) for k in a if k]
    total=sum(z);dist=abs(sum(a));D=(total-dist)//2
    if not dist:return Fraction(1)
    row=[1]+[0]*D
    for g in sorted(z):
        for i in range(D,g-1,-1):row[i]+=row[i-g]
    return Fraction(sum(row),1<<(len(z)-1))
def selftest():
    rng=np.random.RandomState(23738);confirmation.check()
    for reps in range(24):
        z=rng.randint(-6,7,size=rng.randint(1,12)).tolist()
        assert exactsign(z)==Fraction(*confirmation.signs(z))
        a=lower(z)
        assert -1<=a<=np.mean(z)/6
    for n in [3,11,128,2720]:
        for c in [-6,0,6]:
            v=[c]*n
            assert abs(fixed_lower(v)-(1+c/6)*LEVEL**(1/n)+1)<1.e-10
            assert lower(v)<=c/6+1.e-10
    # Directly test expectation of the mixed e statistic for non-iid
    # three-valued independent mother variables and simultaneous threshold.
    laws=[[.8,.07,.13],[.27,.12,.61],[.49,.02,.49],[.03,.01,.96],[.31,.51,.18],[.02,.25,.73]]
    n=len(laws);m=sum(p[2]-p[0] for p in laws)/n;expect=tail=mass=0.
    for x in itertools.product((-1,0,1),repeat=n):
        p=math.prod(f[j+1] for f,j in zip(laws,x));mass+=p
        e=sum(math.prod((1+t*y)/(1+t*m) for y in x) for t in LAM)/len(LAM)
        expect+=p*e
        if lower([6*j for j in x],.25)>=m:tail+=p
    assert abs(mass-1)<1.e-12 and expect<=1+1.e-11 and tail<=.25
    # All 12 weights share one exact total-variation constraint.
    v=np.array([1.,-1.,0.]*4)
    assert abs(reach(v,-.25)-.125)<1.e-10
    print('PASS',stamp(),'exact signs, 729 non-iid outcomes',expect,'tail',tail,flush=True)
def lockdone(k):
    for line in (BASE/(k+'.csv.gz.done')).read_text().splitlines():
        s,p=line.split('  ',1);assert digest(p)==s
def keycell(v):
    return (v['family'],int(v['n']),int(float(v['width'])))
def table(name):
    lockdone(name)
    t=list(get_csv(BASE/(name+'.csv.gz')))
    idx={(v['id'],keycell(v),v['tag']):v for v in t}
    assert len(t)==len(idx) and all(r['same']=='1' for r in t)
    if not all(r['full']=='1' for r in t):raise RuntimeError('inspect additional telemetry before aggregating: '+name)
    families={f:sorted({r['id'] for r in t if r['family']==f}) for f in ('port','coil')}
    n=160 if name=='curve_fov' else 200
    assert {len(q) for q in families.values()}=={n}
    return idx,families
def sample(pairs,n):
    # shape n x 6 x 2 x outcomes
    x=np.array([[[[float(r[k]) for k in TITLES] for r in couple] for couple in row] for row in pairs])
    assert x.shape==(n,6,2,len(TITLES)) and np.isfinite(x).all()
    return x
def trials(name,seed,label='held'):
    idx,groups=table(name)
    tags={t for i,j,t in idx}
    accum={}
    for a,b in CROSS:
        if a not in tags or b not in tags:continue
        slices=[];ids=[]
        for j,(family,subset) in enumerate(groups.items()):
            options=[c for c in CELLS if c[0]==family]
            paired=[[(idx[i,c,a],idx[i,c,b]) for c in options] for i in subset]
            assert all(x['rng']==y['rng'] and x['idx']==y['idx'] for s in paired for x,y in s)
            slices.append(sample(paired,len(subset)));ids.extend(subset)
        raw=np.stack(slices)
        delta=raw[:,:,:,0,:]-raw[:,:,:,1,:]
        n=raw.shape[1]
        rep=np.zeros((BATCH,len(CELLS),3),dtype=np.float64)
        for j in range(2):
            rep[:,6*j:6*(j+1)]=np.einsum('bi,ijk->bjk',seed[j],delta[j,:,:,:3],optimize=True)
        accum[a,b]=(raw,rep,ids)
    return accum
def summarize(x,rep):
    # x is pooled by family, with each mother getting exactly one row.
    assert x.ndim==5 and x.shape[:1]==(2,) and x.shape[2:4]==(6,2)
    n=x.shape[1];sample=x.reshape(-1,2,len(TITLES));delta=sample[:,0]-sample[:,1]
    r={'groups':2*n,'n':12*n}
    shifts=(rep/(12*n)).sum(axis=1)
    for j,k in enumerate(TITLES):
        r[k+'_a'],r[k+'_b']=sample[:,:,j].mean(axis=0);r[k+'_d']=delta[:,j].mean()
        if j<3:r[k+'_lo'],r[k+'_hi']=np.percentile(shifts[:,j],[2.5,97.5])
        if j<2:
            r[k+'_na'],r[k+'_nb']=map(int,sample[:,:,j].sum(axis=0))
            r[k+'_plus']=int((delta[:,j]>0).sum());r[k+'_minus']=int((delta[:,j]<0).sum())
    return r
def batches(paths):
    x,y=zip(*[(u[0],u[1]) for u in paths])
    return np.concatenate(x,axis=1),np.stack(y).sum(axis=0)
def cohort(k):
    n=160 if k=='curve_fov' else 200
    rng=np.random.RandomState(741339+SET.index(k))
    w=[rng.multinomial(n,np.full(n,1/n),size=BATCH).astype(np.float64) for _ in range(2)]
    return trials(k,w)
def corrected(signs):
    order=sorted(signs,key=signs.get);p=Fraction(0);out={}
    for j,k in enumerate(order):
        p=max(p,min(Fraction(1),signs[k]*(len(signs)-j)));out[k]=p
    return out
def export_pair(a,b,x,rep):
    assert np.max(np.abs(np.rint(rep[:,:,:2])-rep[:,:,:2]))<1.e-7
    p=BASENAME/(a+'-'+b+'.json.gz')
    n=int(x.shape[1]);assert np.max(np.abs(rep[:,:,:2]))<=n
    info=dict(a=a,b=b,n=n,cells=CELLS,outcomes=TITLES,
       left=x[:,:,:,0,:].mean(axis=1).reshape(12,-1).tolist(),
       right=x[:,:,:,1,:].mean(axis=1).reshape(12,-1).tolist(),
       reps=BATCH,source=sha(encode(x.shape)+x.tobytes()),
       draws=base64.b64encode(np.rint(rep[:,:,:2]).astype('<i2').tobytes()).decode('ascii'))
    dump(p,info)
def summarize_all(names,where,debug=False):
    global BASENAME
    BASENAME=where/'replicates'
    BASENAME.mkdir(parents=True,exist_ok=True)
    cross={k:cohort(k) for k in names}
    total=[];slices=[];mix=[];omitted=[];runs=[];cells=[];mothers=[];signs={}
    for a,b in CROSS:
        key=(a,b);d={k:c[key] for k,c in cross.items() if key in c}
        if not d:continue
        batches_used=list(d)
        if not debug:assert len(d)>=2
        x,rep=batches(d.values());n=x.shape[1]
        rec=dict(ref=a,other=b,batches=len(d),included=' '.join(batches_used))
        tot=summarize(x,rep)
        for k,(r,z,ids) in d.items():
            resp=summarize(r,z)
            runs.append(dict(**rec,batch=k,**resp))
            s=r[:,:,:,0]-r[:,:,:,1];s=s.sum(axis=2).reshape(-1,len(TITLES))
            mothers.extend(dict(ref=a,other=b,batch=k,id=i,success=int(q[0]),risk=int(q[1])) for i,q in zip(ids,s))
            if len(d)>1:
                q,p=batches(t for j,t in d.items() if j!=k)
                omitted.append(dict(**rec,exclude=k,**summarize(q,p)))
        delta=(x[:,:,:,0,:]-x[:,:,:,1,:])
        contrast=np.rint(delta.sum(axis=2)).reshape(-1,len(TITLES)).astype(int)
        success=contrast[:,0].tolist();safety=(-contrast[:,1]).tolist()
        assert abs(tot['success_d']-sum(success)/(n*12))<1.e-10
        signs[key]=p=exactsign(success)
        tot.update(exact=float(p),numer=p.numerator,denom=p.denominator,
                   lo_fixed=fixed_lower(success),hi_fixed=-fixed_lower(safety),
                   lo_mix=lower(success),hi_mix=-lower(safety),declared_tail=LEVEL)
        total.append(dict(**rec,**tot))
        cell=delta.mean(axis=1).reshape(12,-1)
        draws=rep/n
        for j,(family,count,width) in enumerate(CELLS):
            details=dict(**rec,family=family,count=count,width=width)
            record=dict(**details,n=n)
            for t,v in enumerate(TITLES):
                record[v+'_d']=cell[j,t]
                if t<3:record[v+'_lo'],record[v+'_hi']=np.percentile(draws[:,j,t],[2.5,97.5])
            record.update(net=int(round(cell[j,0]*n)),risk_net=int(round(cell[j,1]*n)))
            cells.append(record)
            remain=(cell.sum(axis=0)-cell[j])/11
            d0=(draws.sum(axis=1)-draws[:,j])/11
            slices.append(dict(**details,n=n*11,success_d=remain[0],success_lo=np.percentile(d0[:,0],2.5),success_hi=np.percentile(d0[:,0],97.5),
                                risk_d=remain[1],gain_d=remain[2],net=int(round(11*n*remain[0]))))
        for sign,method in [(1,a),(-1,b)]:
            v=sign*cell[:,0]
            mix.append(dict(**rec,focus=method,full=v.mean(),least=v.min(),best=v.max(),to3=reach(v,.03),to0=reach(v,0),
                    min5=worst(v,.05)[0],min10=worst(v,.1)[0]))
        export_pair(a,b,x,rep)
        print('PASS',stamp(),a,b,len(d),len(success),'mothers',tot['success_na'],tot['success_nb'],flush=True)
    holm=corrected(signs)
    for r in total:r['holm']=float(holm[r['ref'],r['other']])
    if not debug:assert len(total)==8 and len(cells)==96 and len(runs)==sum(len(t) for t in cross.values())
    files=[]
    for file,v in [('batch',runs),('effects',total),('leave_batch',omitted),('cells',cells),
          ('leave_cell',slices),('weights',mix),('mothers',mothers)]:
        if not v:continue
        path1=where/(file+('.csv.gz' if file=='mothers' else '.csv'))
        save_csv(path1,v);files.append(path1)
    checks=[BASE/(k+'.csv.gz') for k in names]+[Path(s) for s in ['manifests/pool-code.lock','audit/pool_stats.py','audit/cross_mix.py','audit/confirmation.py']]
    dump(where/'synthesis.json',dict(stamp=stamp(),batch=names,seed=741339,B=BATCH,tail=LEVEL,debug=debug,
           hashes={str(p):digest(p) for p in checks+files+sorted(BASENAME.glob('*.json.gz'))}))
    print('PASS',stamp(),'synthesis',len(total),'paired contrasts',len(runs),'within-batch results',flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='selftest':selftest()
    elif sys.argv[1]=='partial':summarize_all(sys.argv[2:],Path('review/pool_demo'),True)
    elif sys.argv[1]=='stats':summarize_all(SET,BASE)
    else:raise ValueError('selftest, partial, stats')

