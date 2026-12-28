#!/usr/bin/python3
"""Offline concordance within R2 failures only. Never consumed by a planner."""
from pathlib import Path
import sys,os,collections,bisect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import get_csv,save_csv
from common import root,digest,dump,stamp

def concordance(hits,fail,k):
    hs=[float(x[k]) for x in hits]
    fs=sorted(float(x[k]) for x in fail)
    win=sum(bisect.bisect_left(fs,v) for v in hs)
    tie=sum(bisect.bisect_right(fs,v) for v in hs)-win
    assert 0<=win<=win+tie<=len(hs)*len(fs)
    if len(hits)+len(fail)<=10:
        assert sum(a>b for a in hs for b in fs)==win
        assert sum(a==b for a in hs for b in fs)==tie
    return win,tie

def report():
    os.chdir(root)
    d=Path('analysis/redirect')
    states={(x['key'],x['tick']):x for x in get_csv(d/'states.csv')}
    groups=collections.defaultdict(list)
    for r in get_csv(d/'actions.csv.gz'):
        if int(r['selected']):continue
        groups[r['key'],r['tick']].append(r)
    assert len(states)==735 and sum(map(len,groups.values()))==41665
    rows=[];totals=[]
    for method in ('score','gap','ds','next_gain'):
        for equal in (False,True):
            if method=='ds' and equal:continue
            for key,state in states.items():
                branch=groups[key]
                assert sum(int(x['success']) for x in branch)==int(state['rescued'])
                assert len(branch)==int(state['alternatives'])
                bins=collections.defaultdict(list)
                for x in branch:bins[float(x['ds']) if equal else 'all'].append(x)
                n=0;w=0;t=0
                for b,part in bins.items():
                    good=[x for x in part if int(x['success'])]
                    bad=[x for x in part if not int(x['success'])]
                    nw,nt=concordance(good,bad,method)
                    n+=len(good)*len(bad);w+=nw;t+=nt
                rows.append(dict(method=method,equal=int(equal),key=key[0],tick=key[1],origin=state['original'],
                    n=n,w=w,t=t,rate=(w+.5*t)/n if n else '',sha=state['sha']))
            for category in ['all','contact','path_budget','budget','no_endpoint']:
                subs=[x for x in rows if x['n'] and x['method']==method and x['equal']==int(equal)
                      and (category=='all' or category==x['origin'])]
                n=sum(x['n'] for x in subs);w=sum(x['w'] for x in subs);t=sum(x['t'] for x in subs)
                assert n and len(subs)==len({(x['key'],x['tick']) for x in subs})
                totals.append(dict(method=method,equal=int(equal),origin=category,states=len(subs),cases=len({x['key'] for x in subs}),
                                  n=n,w=w,t=t,rate=(w+.5*t)/n,macro=sum(x['rate'] for x in subs)/len(subs)))
    save_csv(d/'rank_states.csv',rows)
    save_csv(d/'rank_pairs.csv',totals)
    dump(d/'rank_sources.json',{str(x):digest(x) for x in [Path('audit/rescue_pairs.py'),d/'states.csv',d/'actions.csv.gz',
                                                    d/'rank_states.csv',d/'rank_pairs.csv']})
    print(stamp(),'PASS',len(rows),len(totals))
if __name__=='__main__':report()

