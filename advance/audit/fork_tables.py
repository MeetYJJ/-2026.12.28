#!/usr/bin/python3
"""Descriptive decomposition of all R2 failures. Outcomes are available only
after execution. No row from this script is consumed by a controller."""
from intervene import *
def ratio(n,d):return (n/d if d else 0)
def main():
    F={z['key']:z for z in get_csv(where/'failures.csv')}
    S={(z['key'],int(z['tick'])):z for z in get_csv(where/'states.csv')}
    paths={'actions.csv.gz','states.csv','failures.csv','summary.csv'}
    groups=collections.defaultdict(list);br={};n=0
    for z in get_csv(where/'actions.csv.gz'):
        n+=1;key=z['key'],int(z['tick'])
        info={k:int(z[k]) for k in 'rank slot success selected risk arrived executed bridges next_gain net_gain'.split()}
        info.update({k:float(z[k]) for k in ('ds','score','gap','y')})
        info['status']=z['status']
        if info['executed'] and not info['arrived']:assert info['risk']
        if info['selected']:assert key not in br and not info['success'];br[key]=info
        else:groups[key].append(info)
    assert n==42384 and len(F)==43 and len(S)==735
    cases=[];traces=[]
    for key,u in sorted(F.items()):
        name=u['id'];idx=int(u['idx'])
        p=path('confirm','test',name,'R2')
        o=read(p)[idx]
        assert digest(p)==read(p.with_suffix('.ok'))['hash']
        assert o['summary']['status']==u['original']
        steps={t:x for t,x in enumerate(o['steps']) if 'plan' in x}
        last=max(steps);total=[];good=[];ok=[];first_slot=[];altsets=[]
        for t,item in steps.items():
            z=(key,t);s=S[z];q=br.get(z)
            pool=groups[z]
            assert len(pool)==int(s['alternatives']) and len(pool)+(q is not None)==int(s['legal'])
            assert sorted(a['rank'] for a in pool+([q] if q else []))==list(range(int(s['legal'])))
            hits=[a for a in pool if a['success']]
            assert len(hits)==int(s['rescued'])
            good+=hits;total+=pool
            if hits:ok.append(t)
            if q:
                assert int(item['plan']['extra']['slot'])==q['slot']
                if pool:first_slot.append(min(pool,key=lambda a:a['rank'])['success'])
            for rank_bound in (2,4,10):
                if any(a['rank']<rank_bound for a in hits):altsets.append(rank_bound)
            best=min(hits,key=lambda a:a['rank']) if hits else None
            z0=dict(key=key,t=t,stop=last,original=u['original'],y=item['state']['tip'][1],
                slots=int(s['legal']),others=len(pool),recover=len(hits),direct=sum(a['bridges']==0 for a in hits),
                peak_rank=best['rank']+1 if best else -1,peak_slot=best['slot'] if best else -1,
                executed=int(q is not None),selected_rank=q['rank']+1 if q else -1,selected_slot=q['slot'] if q else -1,
                rank2=int(any(a['rank']==1 for a in hits)),look=int(any(a['ds']==0 for a in hits)),
                feed=int(any(a['ds']>0 for a in hits)),full=int(any(a['ds']==22 for a in hits)),
                immediate=sum(a['executed'] and not a['arrived'] for a in pool),new=q['next_gain'] if q else '',
                more_new=sum(a['next_gain']>q['next_gain'] for a in hits) if q else '',
                less_new=sum(a['next_gain']<q['next_gain'] for a in hits) if q else '')
            traces.append(z0)
        assert len(ok)==int(u['ticks']) and len(good)==int(u['successes']) and len(total)==int(u['other'])
        use=int(bool(good))
        assert use==int(u['recoverable']) and max(ok,default=-1)==int(u['last'])
        assert sum(a['executed'] and not a['arrived'] for a in total)==int(u['immediate_risks'])
        cases.append(dict(key=key,id=name,idx=idx,original=u['original'],states=len(steps),t_final=last,
            earliest=min(ok,default=-1),last=max(ok,default=-1),feasible=use,states_fixed=len(ok),
            lead=last-max(ok) if ok else -1,
            broken=int(bool(ok) and max(ok)-min(ok)+1!=len(ok)),at_final=int(last in ok),
            at_initial=int(0 in ok),last2=int(any(t>=last-1 for t in ok)),last3=int(any(t>=last-2 for t in ok)),
            rank2=int(any(a['rank']==1 for a in good)),top2=int(2 in altsets),top4=int(4 in altsets),
            top10=int(10 in altsets),first_other=int(any(first_slot)),
            min_rank=min((a['rank']+1 for a in good),default=-1),
            look=int(any(a['ds']==0 for a in good)),advance=int(any(a['ds']>0 for a in good)),
            full=int(any(a['ds']==22 for a in good)),direct=int(any(a['bridges']==0 for a in good)),
            forced=sum(a['executed'] for a in total),alternatives=len(total),
            hits=sum(a['risk'] for a in total),successes=len(good)))
    save_csv(where/'availability.csv',traces)
    save_csv(where/'timing.csv',cases)
    summary=[]
    for reason in ['all']+sorted({v['original'] for v in cases}):
        c=[v for v in cases if reason in ('all',v['original'])]
        s=[v for v in traces if reason in ('all',v['original'])]
        add={k:sum(r[k] for r in c) for k in 'states feasible states_fixed broken at_final at_initial last2 last3 rank2 top2 top4 top10 first_other look advance direct full forced alternatives hits successes'.split()}
        add.update(states_with_action=sum(r['executed'] for r in s),no_endpoint=sum(r['slots']==0 for r in s))
        summary.append(dict(original=reason,n=len(c),groups=len({r['id'] for r in c}),**add))
    save_csv(where/'timing_summary.csv',summary)
    dump(where/'posthoc.json',dict(code=digest(__file__),index=digest(loc/'index.json'),
        files={f:digest(where/f) for f in paths|{'availability.csv','timing.csv','timing_summary.csv'}}))
    print('PASS',stamp(),summary[0],flush=True)
if __name__=='__main__':os.chdir(root);main()

