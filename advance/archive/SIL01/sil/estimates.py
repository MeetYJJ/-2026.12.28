#!/usr/bin/python3
"""One combined family of pre-specified success and risk contrasts."""
from design_sil import *
import confirmation as exact
def tests_sil(ref,counts,M,plan):
    if not plan:return {}
    assert set(plan.values())=={'risk','success'}
    keys=sorted(plan)
    x=np.stack([counts[plan[t]][ref]-counts[plan[t]][t] for t in keys],axis=1)
    assert np.array_equal(x,np.rint(x))
    raw=dict(zip(keys,map(float,permutations(x))))
    adjust=holm(raw)
    extra={}
    for k,y in zip(keys,x.T):
        u,v=exact.signs(list(map(int,y)))
        extra[k]=u/v
    pexact=exact.adjust(extra)
    out={}
    a=.05/(2*len(keys))
    for k in keys:
        d,r=[counts[s][ref]-counts[s][k] for s in ('success','risk')]
        G=len(d)
        out[k]=dict(ref=ref,other=k,endpoint=plan[k],p_sign=raw[k],p_holm=adjust[k],p_exact=extra[k],exact_holm=pexact[k],
           ds=int(sum(d)),dr=int(sum(r)),joint_alpha=a,joint_success_low=exact.gmean(M+d,M)*a**(1./G)-1.,
           joint_risk_upper=1.-exact.gmean(M-r,M)*a**(1./G))
    return out
def passes_sil(r,term):
    n=r['episodes']
    if not r['p_holm']<.05:return False
    if term=='risk':
        return bool(100*(r['risk_plus']-r['risk_minus'])<=-n and r['risk_hi']<0. and r['success_lower95']>=-.01-1.e-12)
    assert term=='success'
    return bool(100*(r['success_plus']-r['success_minus'])>=3*n and r['success_lo']>0. and r['risk_upper95']<=.01+1.e-12)
def write_sil(k):
    name=NAME[k]
    p=Paired([name])
    out=Path('analysis/results')/name;base=Path('analysis')/name
    assert sorted(scheme(k)['methods'])==p.tags
    mask=np.ones(p.N,dtype=bool)
    sizes,mothers,i=p.cluster(mask)
    G,M=i.shape
    layout=design_sil(k)['design']
    assert sizes==tuple(v['size'] for v in layout) and all(len(v['widths'])*len(v['counts'])==M for v in layout)
    assert p.N==G*M
    p.details(out)
    if k=='dev':
        ref='Vertical'
    else:
        if k=='val':
            rec={v['tag']:dict(episodes=v['episodes'],success=v['success_n'],risk=v['risk_n']) for v in p.summary(mask)}
            decision=decide_sil(rec)
            fixed(base/'decision.json',encode(decision)+b'\n')
        decision=selected()
        ref=decision['choice']
    plan=contrasts(ref) if k=='test' else {}
    counts={v:{t:a.astype(int) for t,a in zip(p.tags,p.val(v)[:,i].sum(axis=2))} for v in ['success','risk']}
    tests=tests_sil(ref,counts,M,plan)
    if tests:save_csv(out/'bounds.csv',tests.values())
    ordered=[ref]+[t for t in PHASES if t!=ref]+['Dual']
    w=boot_weights(sizes)
    effects=[]
    for t in ordered:
        for r in p.effects(t,mask,family='all'):
            z=r['other']
            d=p.val('success')[p.tags.index(t),i]-p.val('success')[p.tags.index(z),i]
            assert sum(counts['success'][t]-counts['success'][z])==r['success_plus']-r['success_minus']
            low=float(np.percentile(w@d.mean(axis=1),5))
            floor=-(1.-.05**(1./G)) if not np.any(d<0.) else 1.
            r.update(success_lower95=min(low,floor),success_boot_L95=low,zero_loss_floor=floor if floor!=1. else '',
                     endpoint='',p_exact='',exact_holm='')
            if t==ref and z in plan:
                x=tests[z]
                assert x['ds']==r['success_plus']-r['success_minus'] and x['dr']==r['risk_plus']-r['risk_minus']
                r.update(confirmatory=1,**{q:x[q] for q in ('endpoint','p_sign','p_holm','p_exact','exact_holm')})
                r['passes']=int(passes_sil(r,plan[z]))
                print(stamp(),name,t,z,r['endpoint'],x['ds'],x['dr'],r['p_holm'],r['passes'],flush=True)
            effects.append(r)
    assert len(effects)==(len(p.tags)-1)*len(ordered)
    assert sum(z['confirmatory'] for z in effects)==len(plan)
    save_csv(out/'effects.csv',effects)
    save_csv(out/'paired.csv.gz',(r for t in ordered for r in p.traces(t)))
    save_csv(out/'by_family.csv',(r for f in p.families for r in p.effects(ref,p.types==f,family=f)))
    save_csv(out/'mother_counts.csv',(dict(id=mother,family=p.types[i[j,0]],n=M,tag=t,
           success=counts['success'][t][j],risk=counts['risk'][t][j]) for j,mother in enumerate(mothers) for t in p.tags))
    if k=='test':
        primary={r['other']:r for r in effects if r['confirmatory']}
        assert {t:v['endpoint'] for t,v in primary.items()}==plan
        save_csv(out/'primary.csv',primary.values())
        required=['Dual','Reset']+(['Vertical'] if ref!='Vertical' else [])
        ok={t:primary[t]['passes'] for t in required}
        result=dict(choice=ref,validated=decision['qualified'],gates=ok,
             recommend=bool(decision['qualified'] and all(ok.values())),last_view=primary['Masked']['passes'])
        dump(out/'decision.json',result)
        print('RESULT',stamp(),result,flush=True)
    files=['sil/design_sil.py','sil/record.py','sil/estimates.py','audit/confirmation.py','scripts/inference.py',
           str(base/'scope.csv'),'manifests/sil.lock']
    if k!='dev':files.append('analysis/'+NAME['val']+'/decision.json')
    dump(out/'trace.json',dict(batches={name:checked(name)},n=p.N,groups=G,methods=p.tags,refs=ordered,
         primary=[[ref,t] for t in plan],endpoints=plan,B=B,P=P,boot=BOOT,sign=SIGN,inputs={e:digest(e) for e in files}))
    print('PASS',stamp(),name,G,M,len(effects),'effect rows',len(plan),'primary comparisons',flush=True)

