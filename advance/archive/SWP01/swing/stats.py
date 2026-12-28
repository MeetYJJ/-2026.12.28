#!/usr/bin/python3
"""Inference for the predeclared seven-family study and separate stress cohorts."""
from profiles import *
import confirmation as exact
def decide(p):
    flat=np.ones(p.N,dtype=bool)
    rows={r['tag']:dict(episodes=r['episodes'],success=r['success_n'],risk=r['risk_n']) for r in p.summary(flat)}
    return choose(rows)
def thresholds(ref,counts,risks,m,primary):
    assert len(primary)==len(set(primary)) in (7,8)
    pairs=[(ref,i) for i in primary]
    diff=np.stack([counts[ref]-counts[t] for t in primary],axis=1)
    raw=dict(zip(pairs,map(float,permutations(diff))))
    adjusted=holm(raw)
    signs={}
    for a,x in zip(pairs,diff.T):
        z,d=exact.signs([int(v) for v in x]);signs[a]=z/d
    true_holm=exact.adjust(signs)
    a=.05/(2*len(pairs))
    out={}
    for (t,s),delta in zip(pairs,diff.T):
        G=len(delta);dr=risks[t]-risks[s]
        out[t,s]=dict(ref=t,other=s,groups=G,variants=m,p_exact=signs[t,s],exact_holm=true_holm[t,s],
          p_sign=raw[t,s],p_holm=adjusted[t,s],risk_count=int(dr.sum()),gain=int(delta.sum()),
          success_lower=exact.gmean(m+delta,m)*a**(1/G)-1,risk_upper=1-exact.gmean(m-dr,m)*a**(1/G),joint_tail=a)
    return out
def factorial(p,where):
    # Every contrast averages the matched change across fixed settings
    # of the other switches. Include interactions in probability units.
    rows=[]
    features=[('order',1),('fan',2),('slide',4),('order_fan',3),('order_slide',5),('fan_slide',6),('all_three',7)]
    for f in ['all']+p.families:
        use=(p.types==f) if f!='all' else np.ones(p.N,dtype=bool)
        sizes,names,ix=p.cluster(use)
        order=[p.tags.index(k) for k in GATES]
        by=[]
        for label,mask in features:
            weight=np.array([np.prod([1. if i&bit else -1. for bit in (1,2,4) if mask&bit])
                for i in range(8)])/(2.**(3-bin(mask).count('1')))
            assert weight.sum()==0
            by.append(weight)
        rows0=[dict(family=f,groups=len(names),n=int(use.sum()),effect=label) for label,q in features]
        w=boot_weights(sizes)
        for metric in ['success','risk','q_motion','frames','online_ms']:
            d=p.val(metric)[order][:,ix].mean(axis=2)
            differences=d.T@np.array(by).T
            lo,hi=np.percentile(w@differences,[2.5,97.5],axis=0)
            for i,z in enumerate(rows0):
                z.update({metric:float(differences[:,i].mean()),metric+'_lo':lo[i],metric+'_hi':hi[i]})
        rows+=rows0
    save_csv(where/'factors.csv',rows)
def analyze(k):
    name=NAMES[k];p=Paired([name]);spec=setup(k)
    assert sorted(spec['methods'])==p.tags
    dest=Path('analysis/results',name);base=Path('analysis',name)
    all0=np.ones(p.N,dtype=bool)
    sizes,ids,ix=p.cluster(all0)
    target={'dev':((8,)*7,8),'val':((24,)*7,8),'test':((96,)*7,8),'twin':((40,40),16),'pin':((80,80),2)}
    assert (sizes,ix.shape[1])==target[k]
    p.details(dest)
    idx=np.array([x[3] for x in p.keys])
    if k in ('dev','val','test'):
        tied=np.array([x[1].startswith('pair') for x in p.keys])
        split=dict(near=(idx>=4)&tied,absent=(idx<4)&tied,passage=~tied)
        factorial(p,dest)
    elif k=='twin':
        split=dict(single=idx<8,double=idx>=8)
    else:split=dict(absent=idx==0,pin=idx==1)
    assert np.all(sum(split.values())==1)
    save_csv(dest/'entrance.csv',(r for t,mask in split.items() for r in p.summary(mask,kind=t)))
    save_csv(dest/'indexed.csv',(r for f in p.families for j in sorted(set(idx)) for r in p.summary((idx==j)&(p.types==f),family=f,index=j)))
    choice=dict(choice='Serial') if k=='dev' else (decide(p) if k=='val' else choices())
    ref=choice['choice']
    def total(label):return {t:b.astype(int) for t,b in zip(p.tags,p.val(label)[:,ix].sum(axis=2))}
    S,R=total('success'),total('risk')
    planned=choice['primary'] if k=='test' else []
    h=thresholds(ref,S,R,ix.shape[1],planned) if planned else {}
    if h:save_csv(dest/'robust.csv',h.values())
    refs=list(dict.fromkeys([ref,'Serial']+(['Bend'] if k in ['dev','val','test'] else [])))
    effects=[]
    for a in refs:
        for z in p.effects(a,all0,family='all'):
            b=z['other']
            ds=int(sum(S[a]-S[b]));dr=int(sum(R[a]-R[b]))
            assert ds==z['success_plus']-z['success_minus'] and dr==z['risk_plus']-z['risk_minus']
            if (a,b) in h:
                u=h[a,b]
                assert ds==u['gain'] and dr==u['risk_count']
                passed=ds*100>=p.N*3 and z['success_lo']>0 and u['p_holm']<.05 and z['risk_upper95']<=.01+1.e-12
                z.update(confirmatory=1,p_sign=u['p_sign'],p_holm=u['p_holm'],passes=int(passed))
                print(stamp(),name,a,b,'difference',ds,dr,'pass',passed,flush=True)
            effects.append(z)
    assert sum(z['confirmatory'] for z in effects)==len(planned)
    save_csv(dest/'effects.csv',effects)
    save_csv(dest/'paired.csv.gz',(z for a in refs for z in p.traces(a)))
    save_csv(dest/'mother_counts.csv',(dict(id=ident,family=p.types[ix[i,0]],n=ix.shape[1],tag=t,success=S[t][i],risk=R[t][i])
         for i,ident in enumerate(ids) for t in p.tags))
    if k=='test':
        result={z['other']:z for z in effects if z['confirmatory']}
        save_csv(dest/'primary.csv',result.values())
        fixed_rules=[z for z in planned if z not in ['S'+t for t in CHASE]]
        assert fixed_rules==(['Serial'] if ref!='Serial' else [])+['D1','Dual','SIL']
        okay={t:result[t]['passes'] for t in fixed_rules}
        decision=dict(choice=ref,validated=choice['qualified'],cross=okay,recommend=bool(choice['qualified'] and all(okay.values())))
        dump(dest/'decision.json',decision)
        print('RESULT',stamp(),name,decision,flush=True)
    save_csv(dest/'by_family.csv',(r for f in p.families for r in p.effects(ref,p.types==f,family=f)))
    save_csv(dest/'by_entry.csv',(r for typ,mask in split.items() for r in p.effects(ref,mask,kind=typ)))
    if k=='val':
        fixed(base/'decision.json',encode(choice)+b'\n')
        print('CHOSEN',stamp(),ref,choice['qualification'],flush=True)
    files=['swing/stats.py','swing/profiles.py','scripts/inference.py','audit/confirmation.py',str(base/'switch.csv'),
           str(base/'contrasts.csv'),'analysis/curve_sil_val/decision.json']
    if k!='dev':files.append('analysis/curve_swing_val/decision.json')
    dump(dest/'trace.json',dict(batches={name:checked(name)},n=p.N,groups=len(ids),methods=p.tags,
         refs=refs,primary=[[ref,t] for t in planned],B=B,P=P,boot=BOOT,sign=SIGN,inputs={f:digest(f) for f in files}))
    print('PASS',stamp(),name,p.N,'cases',len(effects),'comparisons',len(planned),'confirmatory',flush=True)

