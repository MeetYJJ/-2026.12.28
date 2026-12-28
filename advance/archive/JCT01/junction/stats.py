#!/usr/bin/python3
"""Predetermined eight-cell analysis. Four controls reported separately."""
from check import *
from inference import Paired,checked,holm,permutations,B,P,BOOT,SIGN
import confirmation as exact
from collections import Counter
def paths(split):
    active=name(split)
    return Path('analysis')/active,Path('analysis/results')/active
def describe(split):
    k=name(split)
    dest,top=paths(split)
    state=checked(k);cfg,index=check_all(k)
    tags=sorted(cfg['methods'])
    lookup={(q['id'],q['tag']):q for q in index}
    outcomes=[];last=time.monotonic()
    for i,(source,entry) in enumerate(cases(cfg)):
        assert source==k
        label=entry['id']
        files=[lookup[label,s] for s in tags]
        assert all(digest(j['file'])==j['hash'] for j in files)
        code=sha(encode([digest(__file__),digest('junction/check.py'),files]))
        cache=Path('review/junction_details')/k/(label+'.json.gz')
        if cache.exists():
            old=read(cache);a=old['rows'];assert code==old['lock'] and sha(encode(a))==old['digest']
        else:
            a=[]
            scene=family(source,label)
            raw={v['tag']:read(v['file']) for v in files}
            for ix,s in enumerate(scene['scenes']):
                data={tag:r[ix] for tag,r in raw.items()}
                r=paired(data)
                assert len({p['stream'] for p in data.values()})==1
                for tag,p in data.items():
                    validate(p)
                    if ix==11:assert p['summary']['roi_after']==0
                    d=primary_value(p,s)
                    a.append(dict(id=label,idx=ix,n=s['n'],diameter=s['width'],gatewidth=s['entrance'],kind=s['kind'],tag=tag,
                         file=lookup[label,tag]['file'],sha=lookup[label,tag]['hash'],**r[tag],**d))
            dump(cache,dict(lock=code,rows=a,digest=sha(encode(a))))
        outcomes.extend(a)
        if time.monotonic()-last>45:
            last=time.monotonic();print(stamp(),k,i+1,'paired handoff summaries',flush=True)
    assert len(outcomes)==state['n']
    save_csv(dest/'branches.csv.gz',({col:r[col] for col in sorted(r)} for r in outcomes))
    main=[s for s in outcomes if s['idx']<8]
    totals=[]
    for t in tags:
        subset=[r for r in outcomes if r['tag']==t]
        for cell in ['joint','near','far','open','closed']+list(range(8)):
            test=[z for z in subset if (z['idx']==cell if isinstance(cell,int) else z['kind']==cell)]
            assert len(test)==PLAN[split][1]*(8 if cell=='joint' else 1)
            released=[z for z in test if z['release']>=0];n=len(test)
            mean=lambda k,part=test:np.mean([z[k] for z in part]) if part else ''
            count=lambda fn:sum(bool(fn(z)) for z in test)
            v=dict(tag=t,cell=cell,episodes=n,success=count(lambda z:z['success']),risk=count(lambda z:z['risk']),
                       ever=count(lambda z:z['first_ok']>=0),commit=count(lambda z:z['commit']>=0),
                       proven=count(lambda z:z['gate']==1),hands=len(released),
                       miss=count(lambda z:z['status']=='stuck'),budget=count(lambda z:z['status']=='budget'),
                       endpoint=count(lambda z:z['status']=='no_endpoint'),path=count(lambda z:z['status']=='path_budget'),
                       before=count(lambda z:z['risk'] and z['release']<0),
                       after=count(lambda z:z['risk'] and z['release']>=0),
                       near=count(lambda z:z['hit']=='near'),deep=count(lambda z:z['hit']=='distal'),
                       closed=count(lambda z:z['hit']=='closed'),wall=count(lambda z:z['hit']=='wall'),
                       scans=mean('n_scan'),remaining=mean('remaining',released),changed=count(lambda z:z['changes']),
                       via=count(lambda z:z['intermediate']),maxvia=max(z['midangle'] for z in test),
                       mask_ok=count(lambda z:z.get('mask_same',0)),q_motion=mean('motion'),gain=mean('growth'),
                       elapsed=mean('elapsed'),spool=mean('spool'))
            assert v['risk']==v['before']+v['after']==v['near']+v['deep']+v['closed']+v['wall']
            totals.append(v)
    save_csv(dest/'conditions.csv',totals)
    p=Paired([k]);m=np.array([row[3]<8 for row in p.keys])
    assert int(m.sum())==PLAN[split][1]*8
    p.details(top,cells=False)
    save_csv(top/'primary.csv',p.summary(m))
    selected={z['tag']:z for z in totals if z['cell']=='joint'}
    assert set(selected)==set(p.tags)
    assert all(row['success_n']==selected[row['tag']]['success'] and row['risk_n']==selected[row['tag']]['risk']
               for row in p.summary(m))
    print('PASS',stamp(),k,len(outcomes),'branches',len(main),'primary',flush=True)
    return selected,p,m
def primary_value(p,s):
    a=p['summary']
    hit='none'
    if a['status'] in ['contact','uncertified']:
        w=p['steps'][-1]['execution'][-1]
        j=w['obj']
        assert 0<=j<len(s['geom'])
        item=s['geom'][j]
        if item['tag']=='port':hit='near' if s['entrance']>0 and j<5+s['ports'][0]['facets'] else 'distal'
        else:hit=item['tag']
    return dict(hit=hit,elapsed=a['fusion_ms']+a['decision_ms'],motion=a['q_motion'],spool=a['sum_abs_spool'],
                growth=(a['roi_after']-a['roi_init'])/a['roi_total'])
def choose(selected):
    def pair(a,b):
        x=selected[a];y=selected[b];n=x['episodes'];assert n==y['episodes']==384
        s=y['success']-x['success'];r=y['risk']-x['risk']
        yes=(100*s>=3*n and 100*r<=n) or (100*s>=-n and 100*r<=-n)
        return dict(incumbent=a,other=b,n=n,ds=s,dr=r,change=yes,kept=b if yes else a)
    one=pair('Hand','Keep')
    two=pair(one['kept'],'Ready' if one['change'] else 'HandEarly')
    return dict(steps=[one,two],selection=two['kept'])
def estimate(p,m,selected,top,full):
    ref=selected
    tests=primary(selected) if full else []
    mask=m.astype(bool)
    sizes,groups,blocks=p.cluster(mask)
    assert blocks.shape==(len(groups),8)
    prob={};adjust={};exact0={}
    deltas=[]
    for k in tests:
        ix,jx=p.tags.index(ref),p.tags.index(k)
        counts=p.val('success')[:,blocks].sum(axis=2)
        d=counts[ix]-counts[jx];assert np.array_equal(np.rint(d),d)
        deltas.append(d)
        a,b=exact.signs([int(x) for x in d])
        exact0[k]=a/b
    if tests:
        prob=dict(zip(tests,map(float,permutations(np.stack(deltas,axis=1)))))
        adjust=holm(prob)
        ex=exact.adjust(exact0)
        save_csv(top/'robust.csv',[dict(ref=ref,other=k,sign_exact=exact0[k],holm_exact=ex[k],sign_sim=prob[k],holm_sim=adjust[k]) for k in tests])
    refs=list(dict.fromkeys([ref,*FACTORS]))
    estimates=[]
    for a in refs:
        for r in p.effects(a,mask,family='joint'):
            b=r['other']
            assert r['episodes']==len(groups)*8
            if a==ref and b in tests:
                ok=(r['success_plus']-r['success_minus'])*100>=3*r['episodes'] and r['success_lo']>0 and r['risk_upper95']<=.01+1.e-12 and adjust[b]<.05
                r.update(p_sign=prob[b],p_holm=adjust[b],confirmatory=1,passes=int(ok))
                print(stamp(),a,b,r['success_d'],r['success_lo'],r['success_hi'],r['risk_upper95'],adjust[b],ok,flush=True)
            estimates.append(r)
    assert sum(x['confirmatory'] for x in estimates)==len(tests)
    save_csv(top/'effects.csv',estimates)
    save_csv(top/'paired.csv.gz',(dict(**r,main=int(r['idx']<8)) for a in refs for r in p.traces(a)))
    extra='manifests/junction-held.lock' if full else 'manifests/junction.lock'
    k=top.name
    dump(top/'trace.json',dict(batches={k:checked(k)},n=p.N,primary_n=int(mask.sum()),groups=len(groups),methods=p.tags,refs=refs,
                               primary=tests,B=B,P=P,boot=BOOT,sign=SIGN,inputs={t:digest(t) for t in
                                  [extra,'junction/stats.py','scripts/inference.py','audit/confirmation.py']}))
def analysis(split):
    dest,top=paths(split)
    values,p,m=describe(split)
    choice='Hand'
    if split=='val':
        rule=choose(values);choice=rule['selection']
        fixed(dest/'choice.json',encode(rule)+b'\n')
        print('CHOICE',stamp(),rule,flush=True)
    elif split=='test':choice=read(paths('val')[0]/'choice.json')['selection']
    estimate(p,m,choice,top,split=='test')
    print('PASS',stamp(),split,'checks and comparisons',choice,flush=True)
if __name__=='__main__':os.chdir(root);analysis(sys.argv[1])

