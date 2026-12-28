#!/usr/bin/python3
"""Check command budgets without peeking at the eventual contact point."""
from pathlib import Path
import math,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
from paired_build import without_time
def rowbefore(r):
    return {k:r.get(k) for k in ('state','observation','points','seen','new')}
def unpriced(a,b):
    # Ordering and execution must agree. Lazy and exhaustive planners differ
    # in the number of intermediate evaluations and the local array index.
    assert without_time(a['summary'])['status']==b['summary']['status']
    assert len(a['steps'])==len(b['steps'])
    for x,y in zip(a['steps'],b['steps']):
        assert rowbefore(x)==rowbefore(y) and x.get('execution')==y.get('execution')
        u=x.get('plan',{});v=y.get('plan',{})
        for k in ('status','ds','rank','origin','ref','u','score','map_gap','margin'):
            if u.get(k)!=v.get(k):
                assert k=='score' and abs(u[k]-v[k])<1.e-11,(k,u.get(k),v.get(k))
        for k in ('before_rad','required_rad','insufficient','debt'):
            assert (u.get('extra') or {}).get(k)==(v.get('extra') or {}).get(k)
    return len(b['steps'])
def cross(a,b):
    """a is limited, b is unlimited. A rejected action does not earn a frame."""
    spent=0.;last=-1;required=0.;denied=False
    assert len(a['steps'])<=len(b['steps'])
    for i,(x,y) in enumerate(zip(a['steps'],b['steps'])):
        assert rowbefore(x)==rowbefore(y)
        t=x.get('plan',{});z=y.get('plan',{})
        px=t.get('extra') or {};p=z.get('extra') or {}
        assert not p.get('insufficient')
        if z.get('chosen',-1)<0:
            assert without_time(x)==without_time(y)
            continue
        loc=x['state']['q']
        req=p['required_rad']
        assert abs(p['before_rad']-spent)<1.e-9
        assert px['before_rad']==p['before_rad'] and px['required_rad']==req
        if spent+req>2+1.e-12:
            assert px.get('insufficient') and t['status']=='stuck' and not x.get('execution')
            assert i+1==len(a['steps']) and z['chosen']==px['rejected']
            calculated=0.
            for q in px['debt']:
                calculated+=math.dist(q,loc)
                loc=q
            assert abs(calculated-req)<1.e-10
            assert [e['command']['q'] for e in y['execution']]==px['debt'][:len(y['execution'])]
            denied=True;last=i;required=req
            break
        assert without_time(x)==without_time(y)
        full=0.
        for e in x.get('execution',[]):
            q=e['command']['q'];full+=math.dist(q,loc);loc=q
        assert full<=req+1.e-9
        if not any('stop' in e for e in x.get('execution',[])):assert abs(full-req)<1.e-9
        spent+=req
    assert a['summary']['q_motion']<=2+1.e-9
    if denied:
        h=a['summary']
        assert h['status']=='stuck' and h['success']==0 and abs(spent-h['q_motion'])<1.e-9
        assert h['roi_after']==a['steps'][-1]['seen'] and abs(h['y']-a['steps'][-1]['state']['tip'][1])<1.e-9
    else:assert without_time(a['summary'])==without_time(b['summary'])
    return dict(stopped=int(denied),tick=last,paid=a['summary']['q_motion'],would_cost=required,
                status=a['summary']['status'],final=b['summary']['status'],would_reach=b['summary']['success'],
                gain=a['summary']['roi_after']-a['summary']['roi_init'])
def validate_scores(b0,b1,p):
    a=b0['steps'][0]['plan'];b=b1['steps'][0]['plan']
    candidates=a.get('candidates',[])
    assert len(candidates)==len(b.get('candidates',[]))
    if not candidates:return 0
    base=p.get('feed',1. if p['method']=='TBS' else .44)
    for v,u in zip(candidates,b['candidates']):
        assert u['end']==v['end'] and u['order']==v['order']
        price=base*p['price']*math.dist(b1['steps'][0]['state']['q'],u['end']['q'])/.26
        assert abs(u['score']-v['score']+price)<2.e-11
    return len(candidates)
def smoke(program,laws):
    with Pipe(program) as pi,Pipe('archive/F01/bin/sim') as prev:
        counts=collections.Counter()
        for d in ['matrix_210000','duct_220000']:
            for i in [0,7,12,15]:
                w=read(fpath('dev',d))['scenes'][i]
                results={}
                for k,v in laws.items():
                    # two prices and the shortcuts
                    if 'price' in v and v['price'] not in [0.,.25]:continue
                    seed=4371+i
                    short=pi(request(w,v,seed));long=pi(request(w,dict(v,allowance=-1),seed))
                    validate(short);validate(long)
                    counts['stop']+=cross(short,long)['stopped']
                    counts['pairs']+=1;results[k]=short
                    if v.get('price',0.)==0:
                        old=prev(request(w,{name:t for name,t in v.items() if name not in ('price','allowance')},seed))
                        for x,y in zip(old['steps'],long['steps']):
                            assert rowbefore(x)==rowbefore(y) and x.get('execution')==y.get('execution')
                        assert without_time(old['summary'])==without_time(long['summary'])
                        counts['originals']+=1
                    elif i==0:
                        a=pi(request(w,dict(v,price=0),seed,full=True,one=True))
                        b=pi(request(w,v,seed,full=True,one=True))
                        counts['scores']+=validate_scores(a,b,v)
                for key in ('R2','TBSc'):counts['matched']+=unpriced(results[key+'_00'],results[key])
                print(stamp(),d,i,dict(counts),flush=True)
        wall=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
        twin=dict(geom=wall['geom']+[dict(c=[2,253,-7],h=[16,4,13],r=[[1,0,0],[0,1,0],[0,0,1]],tag='blind',radius=0)])
        for name,v in laws.items():
            if v.get('price',0.)!=.25:continue
            x,y=[pi(request(w,v,485,full=True,one=True))['steps'][0] for w in (wall,twin)]
            assert x['seen']==y['seen']==0 and without_time(x)==without_time(y)
            counts['interventions']+=1
        assert counts['interventions']==5 and 0<counts['stop']<counts['pairs'] and counts['scores']>0
        print('PASS',stamp(),'commands, earnings and hidden geometry',dict(counts),flush=True)

