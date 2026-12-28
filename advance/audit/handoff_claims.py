#!/usr/bin/python3
"""Independent LIP02 primary family. Seven hypotheses have two different masks."""
from rederive import *
from metrics import save_csv
PLAN=[('slots','E8','Even8'),('slots','E8','Trace8'),('slots','Active6','E6'),('slots','Active6','Phase6'),
      ('slots','Gate','R2'),('distant','Gate','E8'),('distant','Gate','R2')]
def verify_lip(release=False):
    base=Path('analysis/handoff')
    f=read(base/'study.json')
    assert f['lock']==digest('manifests/handoff.lock') and f['measures']==digest(base/'measures.csv.gz')
    assert [list(k) for k in PLAN]==f['primary']
    t=collections.defaultdict(dict)
    for a,g,i,s,v in extract('handoff',f['summary'],{tag for _,u,v in PLAN for tag in (u,v)},None):
        k=g+(i,s)
        assert k not in t[a]
        t[a][k]=v
    keys=sorted(next(iter(t.values())))
    assert all(sorted(p)==keys for p in t.values()) and len(keys)==5600
    assert len({k[:2] for k in keys})==400
    assert [k[2] for k in keys]==list(range(14))*400
    blocks={tag:np.array([row[k] for k in keys]).reshape(400,14,2) for tag,row in t.items()}
    prim={(r['section'],r['ref'],r['other']):r for r in rows(base/'comparisons.csv') if int(r['primary'])}
    assert sorted(prim)==sorted(PLAN)
    out=[];counts=[]
    for key in PLAN:
        s,u,v=key
        h=(blocks[u]-blocks[v])[:,2:10 if s=='slots' else 12]
        if s=='distant':h=h[:,8:]
        size,n,_=h.shape
        assert size==400 and n=={'slots':8,'distant':2}[s]
        y=h.sum(axis=1)
        z=prim[key]
        def ok(k,x):assert abs(float(z[k])-x)<1.e-10,(key,k,x,z[k])
        ok('mothers',size);ok('episodes',size*n)
        plus=int((h[:,:,0]>0).sum());minus=int((h[:,:,0]<0).sum())
        ok('plus',plus);ok('minus',minus)
        counts.append(y[:,0])
        band=boot(y,[size])/n
        for i,a in enumerate(['success','risk']):
            ok(a+'_d',h[:,:,i].mean());ok(a+'_lo',band[0,i]);ok(a+'_hi',band[1,i])
        extra=int((h[:,:,1]>0).any(axis=1).sum())
        upper=band[2,1] if extra else max(band[2,1],1.-.05**(1./size))
        ok('risk_upper95',upper);ok('added_risk_groups',extra)
        out.append(dict(section=s,ref=u,other=v,mothers=size,per_group=n,episodes=size*n,success_plus=plus,success_minus=minus,
           success_d=h[:,:,0].mean(),success_lo=band[0,0],success_hi=band[1,0],risk_d=h[:,:,1].mean(),
           risk_lo=band[0,1],risk_hi=band[1,1],risk_upper95=upper,extra=extra))
    approx=signs(np.stack(counts,axis=1));adj=holm(approx)
    probs=[exact(q) for q in counts];corrected=holm(probs)
    for i,(key,r) in enumerate(zip(PLAN,out)):
        obs=prim[key]
        def ok(k,x):assert abs(float(obs[k])-x)<1.e-10,(key,k,x,obs[k])
        ok('p',approx[i]);ok('p_holm',adj[i]);ok('exact',float(probs[i]));ok('holm_exact',float(corrected[i]))
        base_ok=(r['success_plus']-r['success_minus'])*100>=3*r['episodes'] and r['success_lo']>0 and r['risk_upper95']<=.01+1.e-12
        val=int(base_ok and adj[i]<.05)
        ok('passes',val)
        r.update(p_sign=approx[i],p_holm=adj[i],p_exact=float(probs[i]),p_exact_holm=float(corrected[i]),
                 passes=val,passes_exact=int(base_ok and corrected[i]<Fraction(1,20)))
    save_csv(('analysis/release' if release else 'review/claims')+'/handoff.csv',out)
    print('PASS',stamp(),'7 handoff hypotheses',len(keys),'paired variants, 400 groups',sum(r['passes'] for r in out),'passed')
if __name__=='__main__':
    os.chdir(root)
    selftest();verify_lip('--release' in sys.argv)

