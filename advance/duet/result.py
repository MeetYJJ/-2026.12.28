#!/usr/bin/python3
from scheme import *
from assess import score,oldstop,Paired,checked,infer_grouped,holm,exact
import numpy as np,time
from verify import review
def check_cross(name):
    cfg,idx=check_all(name);checked(name)
    by=Path('analysis',name)
    records={(r['id'],r['tag']):r for r in idx}
    first=[];work=[];clock=time.monotonic()
    for _,x in cases(cfg):
        key=x['id']
        loc=Path('data/duet_join',name,key+'.json.gz')
        lock=sha(encode([digest('duet/result.py'),digest('duet/scheme.py'),x,[records[key,k] for k in tags]]))
        if loc.exists():
            v=read(loc);assert v['lock']==lock and sha(encode(v['data']))==v['hash']
            q=v['data']
        else:
            q=dict(work=[],first=[])
            rows={k:read(records[key,k]['file']) for k in tags}
            worlds=family(name,key)['scenes']
            for i,w in enumerate(worlds):
                runs={k:rows[k][i] for k in tags}
                ticks=nested(runs)
                base=dict(id=key,idx=i,family=key.split('_')[0],blocked=w.get('barrier',{}).get('blocked',''),
                  count=w['n'],width=w['width'])
                for k in tags[3:]:
                    terms=[s['plan']['extra'] for s in runs[k]['steps'] if 'plan' in s]
                    stages=[t.get('gate',t) for t in terms]
                    def total(u,v):return sum(z.get(u,{}).get(v,0) for z in stages)
                    basis=terms[-1].get('basis',terms[-1].get('stop','none')) if terms else 'none'
                    v=dict(**base,tag=k,basis=basis,tick=ticks[k] if ticks[k]!=100 else -1,calls=len(terms),
                           elapsed=sum(t['gate_ms'] for t in terms),steps=len(stages))
                    for u in ['line','arc','solo','joint']:
                        v[u+'_nodes']=total(u,'nodes')
                    for u in ['projected','singles','pairs']:
                        v[u]=total('solo',u)+total('joint',u)
                    q['work'].append(v)
                for a,b in [('Solo','Arc'),('Joint','Solo'),('Joint','Arc'),('Line','Joint')]:
                    sa,sb=ticks[a],ticks[b]
                    if sa==100:continue
                    left,right=runs[a],runs[b]
                    z=left['steps'][sa];r=right['steps'][sa]
                    for k in ['state','observation','new','points','seen']:assert z[k]==r[k]
                    la,lb=primary(left),primary(right)
                    delta=int(lb['risk'])-int(la['risk'])
                    lost=int(lb['success'])-int(la['success'])
                    assert min(delta,lost)>=0
                    A=z['plan']['extra'];B=r['plan']['extra']
                    if sa!=sb:B=B['gate']
                    check=a.lower()
                    if a=='Joint' and b=='Solo' and sa<sb:
                        assert A['basis']=='joint' and A['joint']['duets']>0
                    q['first'].append(dict(**base,earlier=a,later=b,at=sa,basis=A.get('basis',check),
                      at_other=sb if sb<100 else -1,same=int(sa==sb),deferred=int(sa<sb<100),continued=int(sb==100),
                      saved=delta,lost=lost,status=lb['status'],joint=A.get('joint',{}).get('duets',0),
                      reason=B.get(b.lower(),{}).get('reason','early') if sa<sb else 'same',
                      file=records[key,a]['file'],other=records[key,b]['file']))
            dump(loc,dict(data=q,lock=lock,hash=sha(encode(q))))
        first+=q['first'];work+=q['work']
        if time.monotonic()-clock>55:
            print(stamp(),name,key,len(work),'work rows',flush=True);clock=time.monotonic()
    save_csv(by/'aligned.csv.gz',first);save_csv(by/'work.csv.gz',work)
    summary=[]
    for k in tags[3:]:
        v=[r for r in work if r['tag']==k]
        t=dict(tag=k,n=len(v))
        for z in ['calls','elapsed','line_nodes','arc_nodes','solo_nodes','joint_nodes','projected','singles','pairs']:
            t[z]=sum(r[z] for r in v)
        for basis in ['none','line','arc','solo','joint']:t[basis]=sum(r['basis']==basis for r in v)
        assert sum(t[x] for x in ['none','line','arc','solo','joint'])==len(v)
        t['ms_per']=t['elapsed']/t['calls']
        summary.append(t)
    save_csv(by/'cost.csv',summary)
    changes=[]
    for a,b in [('Solo','Arc'),('Joint','Solo'),('Joint','Arc'),('Line','Joint')]:
        v=[r for r in first if (r['earlier'],r['later'])==(a,b)]
        t=dict(earlier=a,later=b,n=len(v))
        for u in ['same','deferred','continued','saved','lost','joint']:t[u]=sum(r[u] for r in v)
        assert t['same']+t['deferred']+t['continued']==t['n']
        a1,b1=[next(r for r in get_csv(by/'truncations.csv') if r['tag']==k and r['family']=='all') for k in (a,b)]
        for f,g in [('lost','lost'),('saved','remaining'),('continued','stop')]:
            assert int(a1[g])-int(b1[g])==(-1 if f=='saved' else 1)*t[f]
        changes.append(t)
    save_csv(by/'increments.csv',changes)
    print('PASS',stamp(),name,'certificates ordered over',len(work)//4,'paired conditions')
def prepare_tables(name):
    oldstop.reference=settings()['gates']
    oldstop.check_prefixes(name)
    check_cross(name)
    dim=((200,200),6) if name=='curve_duet' else ((400,),16)
    infer_grouped(name,[name],tags,[],dim,['manifests/duet-held.lock','duet/result.py'])
    if name=='curve_plain_duet':
        p=Paired([name])
        z=np.array([family(s,i)['scenes'][j]['barrier']['blocked'] for s,f,i,j,*_ in p.keys],dtype=bool)
        assert p.val('success')[:,z].sum()==0
        save_csv(Path('analysis/results')/name/'by_proof.csv',(a for b in (False,True) for a in p.summary(z==b,blocked=int(b))))
def comparisons():
    src=['curve_duet','curve_plain_duet']
    dst=Path('analysis/results/duet')
    x,y=[Paired([name]) for name in src]
    assert (x.N,y.N)==(2400,6400)
    primary=[score(y,k,'Joint','risk') for k in ['Arc','Solo']]
    extra=[dict(batch=name,**score(p,t,'Joint','success')) for p,name in [(x,src[0]),(y,src[1])] for t in ['Arc','Solo','Dense']]
    extra+=[dict(batch=name,**score(p,'Joint','Dense','risk')) for p,name in [(x,src[0]),(y,src[1])]]
    for r in extra:r['meets']=int(r['upper_guarded']<=.01+1.e-12)
    save_csv(dst/'bounds.csv',extra)
    mult=holm({q['tag']:q['p_sign'] for q in primary})
    correction=exact.adjust({q['tag']:q['sign_exact'] for q in primary})
    for row in primary:
        t=row['tag'];n=row['n']
        assert row['minus']==0 and row['count']==row['plus']
        sig=int(row['count']*100>=n*3 and row['lo']>0 and mult[t]<.05)
        safety=[r for r in extra if r['tag']==t];assert len(safety)==2
        qualified=int(all(r['meets'] for r in safety))
        row.update(batch=src[1],p_holm=mult[t],holm_exact=correction[t],benefit=sig,bounds=qualified,passes=sig*qualified)
        print(stamp(),'Joint relative to',t,row['count'],row['effect'],row['passes'],flush=True)
    save_csv(dst/'primary.csv',primary)
    dump(dst/'decision.json',dict(both=all(t['passes'] for t in primary),
        dense_checks=all(t['meets'] for t in extra if 'Dense' in (t['tag'],t['other'])),
        sources={str(p):digest(p) for p in [dst/'primary.csv',dst/'bounds.csv',Path('manifests/duet-held.lock')]}))

