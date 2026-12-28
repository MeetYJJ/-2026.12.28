#!/usr/bin/python3
"""YLD01. Independent split selection, reduction in risk AND recovery of success."""
from laws import *
from grouped_comparisons import infer_grouped,exact
from inference import Paired,checked,permutations,holm,boot_weights
import stats as oldstop
import numpy as np
def counts(name):
    checked(name);out={}
    for r in get_csv('analysis/'+name+'/overall.csv'):
        out[r['tag']]=dict(n=int(r['episodes']),s=int(r['successes']),r=int(r['fail_contact'])+int(r['fail_uncertified']))
    return out
def pick(a,b):
    n=a['R2']['n'];m=b['R2']['n']
    assert all(q['n']==n for q in a.values()) and all(q['n']==m for q in b.values())
    rows=[];eligible=[]
    for k in ('Dense','Line','Arc'):
        da=a[k]['s']-a['Ray']['s']
        ar=a[k]['r']-a['Ray']['r']
        br=b[k]['r']-b['Ray']['r']
        ds=b['R2']['s']-b[k]['s']
        db=b['R2']['r']-b[k]['r']
        assert min(da,ar,br,ds,db)>=0
        ok=da*100>=3*n and ar*100<=n and br*100<=m and db*100>=3*m and ds*100<=m
        if ok:eligible.append((k,da))
        rows.append(dict(tag=k,eligible=int(ok),gain=da/n,added=ar/n,added_direct=br/m,
                         saved_direct=db/m,lost_direct=ds/m,gain_n=da,added_n=ar,extra_n=br,saved_n=db,lost_n=ds))
    if not eligible:return 'Ray',rows
    best=max(z[1] for z in eligible)
    return next(k for k,t in eligible if 100*(best-t)<=n),rows
def select_gate():
    w=list(worlds('val'))
    a,b=map(counts,w)
    assert a['R2']['n']==576 and b['R2']['n']==1536
    chosen,rank=pick(a,b)
    folder=Path('analysis/corridor')
    save_csv(folder/'ranking.csv',rank)
    fixed(folder/'selection.json',encode(dict(chosen=chosen,rules=rank,counts={w[0]:a,w[1]:b},setup=laws(chosen)))+b'\n')
    print('PASS',stamp(),'validation',chosen,rank,flush=True)
def score(p,t,r,field):
    mask=np.ones(p.N,dtype=bool)
    sizes,mom,blocks=p.cluster(mask);G,L=blocks.shape
    v=p.val(field)[:,blocks]
    # A positive difference is always tag t minus r. Positive-event
    # counts are clusters with at least one positive paired discrepancy.
    delta=v[p.tags.index(t)]-v[p.tags.index(r)]
    d=delta.sum(axis=1).astype(int)
    z=boot_weights(sizes)@(d/L)
    lo,hi,upper=np.percentile(z,[2.5,97.5,95])
    extra=int((delta>0).any(axis=1).sum())
    floor=(1-.05**(1./G)) if not extra else 0.
    a,b=exact.signs(d.tolist())
    sim=permutations(d[:,None])[0]
    return dict(tag=t,other=r,field=field,groups=G,n=G*L,count=int(d.sum()),effect=d.sum()/(G*L),
                lo=lo,hi=hi,upper=upper,upper_guarded=max(floor,upper) if not extra else upper,plus_groups=extra,
                plus=int((delta>0).sum()),minus=int((delta<0).sum()),sign_exact=a/b,p_sign=sim)
def primary():
    s=read('analysis/corridor/selection.json')['chosen']
    w=list(worlds('test'))
    x,y=map(lambda v:Paired([v]),w)
    path=Path('analysis/results/corridor')
    assert x.N==2400 and y.N==6400
    gains=[score(x,s,'Ray','success'),score(y,'R2',s,'risk')]
    limits=[score(x,s,'Ray','risk'),score(y,'R2',s,'success'),score(y,s,'Ray','risk')]
    tests=holm({i:q['p_sign'] for i,q in enumerate(gains)})
    precise=exact.adjust({i:q['sign_exact'] for i,q in enumerate(gains)})
    for j,q in enumerate(limits):
        q.update(batch=w[int(j>0)],condition=['added','lost_direct','added_direct'][j],
                 passes=int(q['upper_guarded']<=.01+1.e-12))
    for j,q in enumerate(gains):
        ok=(q['count']*100>=q['n']*3 and q['lo']>0 and tests[j]<.05)
        safety=all(l['passes'] for l in limits if l['batch']==w[j])
        q.update(batch=w[j],p_holm=tests[j],holm_exact=precise[j],benefit=int(ok),bounds=int(safety),passes=int(ok and safety))
    save_csv(path/'primary.csv',gains)
    save_csv(path/'limits.csv',limits)
    dump(path/'decision.json',dict(passes=bool(all(z['passes'] for z in gains)),selected=s,
         evidence={k:digest(path/k) for k in ['primary.csv','limits.csv']},held=digest('manifests/corridor-held.lock')))
    print('PASS',stamp(),s,'YLD01 pooled decision',[(int(q['count']),q['field'],q['passes']) for q in gains],flush=True)
def cuts(name):
    # At the first stage at which a coarser rule would stop, inspect the
    # alternative rule at the *identical* state. No extrapolation afterwards.
    cfg,idx=check_all(name)
    base=Path('analysis')/name
    pm={(x['id'],int(x['idx']),x['tag']):x for x in get_csv(base/'prefixes.csv.gz')}
    dest=Path('data/corridor_discrepancies')/name
    shards={(x['id'],x['tag']):x for x in idx}
    out=[];clock=time.monotonic()
    for s,x in cases(cfg):
        ident=x['id']
        h=sha(encode([digest('corridor/assess.py'),x,[shards[ident,k] for k in algos[:4]]]))
        loc=dest/(ident+'.json.gz')
        if loc.exists():
            r=read(loc);assert r['lock']==h and sha(encode(r['rows']))==r['hash']
            out+=r['rows'];continue
        runs={k:read(shards[ident,k]['file']) for k in algos[:4]};rows=[]
        scenes=family(s,ident)['scenes']
        for i,w in enumerate(scenes):
            for ref,k in [('Ray','Dense'),('Ray','Line'),('Line','Arc'),('Ray','Arc')]:
                v=pm[ident,i,ref];u=pm[ident,i,k]
                a=int(v['tick']);b=int(u['tick'])
                if b>=0:assert 0<=a<=b
                if a<0:continue
                f=runs[ref][i]['steps'][a]
                g=runs[k][i]['steps'][a]
                assert f['state']==g['state'] and f['seen']==g['seen']
                z=g['plan']['extra']
                if b!=a:z=z['gate']
                assert z['tests']>=53 and 'max_gap' in z
                stage='dense' if k=='Dense' else ('arc' if 'arc' in z else 'line')
                if a==b:reason='stopped'
                elif k=='Dense':reason='sample_clear'
                else:reason=z[stage]['reason']
                if a==b:assert int(v['lost'])==int(u['lost']) and int(v['avoided'])==int(u['avoided'])
                rows.append(dict(id=ident,idx=i,family=ident.split('_')[0],width=w['width'],count=w['n'],
                    blocked=w.get('barrier',{}).get('blocked',''),ref=ref,other=k,time=a,next=b,
                    later=int(b>a),never=int(b<0),stage=stage,reason=reason,queries=z['tests'],
                    straight=z.get('line',{}).get('nodes',0),curved=z.get('arc',{}).get('nodes',0),
                    recovered=int(v['lost'])-int(u['lost']),added=int(v['avoided'])-int(u['avoided']),
                    source=u['file'],sha=u['sha']))
        dump(loc,dict(lock=h,rows=rows,hash=sha(encode(rows))))
        out+=rows
        if time.monotonic()-clock>=50:
            print(stamp(),name,len(out),'prefix decision changes',flush=True);clock=time.monotonic()
    for x in out:assert min(x['recovered'],x['added'])>=0
    save_csv(base/'discrepancies.csv.gz',out)
    changes=collections.defaultdict(list)
    for x in out:changes[x['ref'],x['other'],x['stage'],x['reason']].append(x)
    rows=[]
    for (ref,k,t,r),v in sorted(changes.items()):
        rows.append(dict(ref=ref,other=k,stage=t,reason=r,cases=len(v),
                    **{key:sum(x[key] for x in v) for key in ('later','never','recovered','added','straight','curved','queries')}))
    save_csv(base/'changes.csv',rows)
    print('PASS',stamp(),name,len(out),'aligned first stop decisions',flush=True)
def analyze(name,setup,lock):
    oldstop.reference=setup['gates']
    oldstop.check_prefixes(name)
    cuts(name)
    refs=['Ray','R2','Dense','Line','Arc','Cover']
    n=48 if name.endswith('val') else 200
    dims=((n,n),6) if 'corridor' in name else ((2*n,),16)
    infer_grouped(name,[name],refs,[],dims,['manifests/'+lock+'.lock','corridor/assess.py'])
    if 'direct' in name:
        p=Paired([name])
        z=np.array([family(s,i)['scenes'][j]['barrier']['blocked'] for s,f,i,j,*_ in p.keys],dtype=bool)
        assert p.val('success')[:,z].sum()==0
        path=Path('analysis/results')/name
        save_csv(path/'by_proof.csv',(a for b in (False,True) for a in p.summary(z==b,blocked=int(b))))
        block={(i,j):b for (s,f,i,j,*_),b in zip(p.keys,z)}
        q=list(get_csv('analysis/'+name+'/prefixes.csv.gz'))
        rows=[]
        for t in setup['gates']:
            for b in (False,True):
                group=[r for r in q if r['tag']==t and block[r['id'],int(r['idx'])]==b]
                rows.append(dict(tag=t,blocked=int(b),n=len(group),
                    **{u:sum(int(x[u]) for x in group) for u in ['stop','lost','avoided','remaining','unused']}))
        save_csv(path/'stops_by_proof.csv',rows)
    print('PASS',stamp(),name,'truncations and all methods',flush=True)
