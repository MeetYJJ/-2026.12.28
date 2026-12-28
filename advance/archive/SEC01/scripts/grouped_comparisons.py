#!/usr/bin/python3
"""Multi-reference paired comparisons with integer whole-family sign flips."""
import sys
from inference import *
sys.path.append(str(root/'audit'))
import confirmation as exact
def infer_grouped(label,runs,refs,primary,dimensions,extra=()):
    p=Paired(runs)
    flat=np.ones(p.N,dtype=bool)
    sizes,mothers,blocks=p.cluster(flat)
    assert (sizes,blocks.shape[1])==dimensions
    assert len(set(refs))==len(refs)>0 and not set(refs)-set(p.tags)
    assert len(set(primary))==len(primary)
    assert all(i in refs and j in p.tags and i!=j for i,j in primary)
    base=Path('analysis/results')/label
    p.details(base)
    success=p.val('success')[:,blocks].sum(axis=2).T
    risk=p.val('risk')[:,blocks].sum(axis=2).T
    assert np.array_equal(np.rint(success),success) and np.array_equal(np.rint(risk),risk)
    delta=lambda t,i,j:t[:,p.tags.index(i)]-t[:,p.tags.index(j)]
    raw={};Holm={};more=[];test={}
    if primary:
        assert sizes==(200,200)
        counts=np.stack([delta(success,i,j) for i,j in primary],axis=1)
        raw=dict(zip(primary,map(float,permutations(counts))))
        Holm=holm(raw)
        for k,col in zip(primary,counts.T):
            a,b=exact.signs([int(v) for v in col])
            test[k]=a/b
        verified=exact.adjust(test)
        # Omnibus conservative bounds using the same group product as
        # audit/confirmation.py. Supplement only, not a replacement test.
        root_tail=(.05/(2*len(primary)))**(1/len(mothers));m=dimensions[1]
        for i,j in primary:
            a=delta(success,i,j).astype(int)
            b=delta(risk,i,j).astype(int)
            more.append(dict(ref=i,other=j,sign_exact=test[i,j],holm_exact=verified[i,j],sign_sim=raw[i,j],holm_sim=Holm[i,j],
                 groups=len(mothers),size=m,success_lower=exact.gmean(m+a,m)*root_tail-1,
                 risk_upper=1-exact.gmean(m-b,m)*root_tail,
                 family_tail=.05/(2*len(primary))))
        save_csv(base/'robust.csv',more)
    effects=[]
    for ref in refs:
        for row in p.effects(ref,flat,family='all'):
            other=row['other'];key=ref,other
            gain=int(delta(success,*key).sum())
            dr=int(delta(risk,*key).sum())
            assert gain==row['success_plus']-row['success_minus']
            assert dr==row['risk_plus']-row['risk_minus']
            assert abs(row['success_d']*p.N-gain)<1e-7 and abs(row['risk_d']*p.N-dr)<1e-7
            if key in primary:
                ok=gain*100>=3*p.N and row['success_lo']>0 and Holm[key]<.05 and row['risk_upper95']<=.01+1.e-12
                row.update(p_sign=raw[key],p_holm=Holm[key],confirmatory=1,passes=int(ok))
                print(label,key,gain,dr,row['success_d'],row['success_lo'],row['success_hi'],row['risk_upper95'],Holm[key],row['passes'],flush=True)
            effects.append(row)
    assert sum(int(r['confirmatory']) for r in effects)==len(primary)
    save_csv(base/'effects.csv',effects)
    save_csv(base/'by_family.csv',(row for f in p.families for ref in refs for row in p.effects(ref,p.types==f,family=f)))
    save_csv(base/'paired.csv.gz',(row for ref in refs for row in p.traces(ref)))
    save_csv(base/'mother_counts.csv',(dict(family=p.types[ix[0]],id=k,ref=ref,other=j,n=len(ix),
        successes=int(success[h,p.tags.index(ref)]),other_successes=int(success[h,p.tags.index(j)]),
        risks=int(risk[h,p.tags.index(ref)]),other_risks=int(risk[h,p.tags.index(j)]))
        for ref in refs for j in p.tags if j!=ref for h,(k,ix) in enumerate(zip(mothers,blocks))))
    dump(base/'trace.json',dict(batches={k:checked(k) for k in runs},n=p.N,groups=len(mothers),methods=p.tags,
           refs=refs,primary=primary,B=B,P=P,boot=BOOT,sign=SIGN,inputs={k:digest(k) for k in
            ('scripts/grouped_comparisons.py','scripts/inference.py','audit/confirmation.py',*extra)}))
    print('PASS',stamp(),label,p.N,len(p.tags),'methods',len(primary),'predeclared comparisons',flush=True)
    return effects
def test():
    exact.check()
    p=Paired(['confirm'])
    mask=np.ones(p.N,dtype=bool)
    sizes,_,blocks=p.cluster(mask)
    assert sizes==(200,200) and blocks.shape==(400,16)
    s=p.val('success')[:,blocks].sum(axis=2).T
    ref=p.tags.index('R2')
    d=np.stack([s[:,ref]-s[:,p.tags.index(k)] for k in exact.labels],axis=1)
    z=dict(zip(exact.labels,map(float,permutations(d))))
    adj=holm(z)
    saved={r['other']:r for r in get_csv('analysis/results/confirm/effects.csv')}
    for i in exact.labels:
        assert z[i]==float(saved[i]['p_sign'])
        assert adj[i]==float(saved[i]['p_holm'])
    raw=np.arange(200).reshape(100,2)%5
    assert np.all(permutations(raw)==permutations(-raw))
    print('PASS',stamp(),'7 previous paired tests, integer counts, exact signs, symmetries',flush=True)
if __name__=='__main__':os.chdir(root);test()

