#!/usr/bin/python3
"""Offline HG02 audit. Cache one independently checked mother at a time.
Checks compare poses, commands and measured rays, without changing a trajectory."""
from diagnose import *
from paired_build import without_time
from collections import defaultdict
from resolve import cyclecheck
from statistics import mean
import fcntl

def condensed(o,r):
    a=o['steps'][:r['looks']+1]
    assert all(x['state']['feed']==0 for x in a)
    assert all(x.get('masked',False)==(i>0 and o['method'].get('mask_peek',False)) for i,x in enumerate(a))
    # Raw full pixels are independently verified elsewhere. In this pass
    # compare recorded states and measurement counters exactly.
    prefix=without_time(a[:-1])
    end=a[-1]
    gate={k:end[k] for k in ['state','points','seen','new','observation']}
    z=end['plan'].get('extra') or {}
    gate.update({k:z.get(k) for k in ['crossed','predicted','gate_ok','surplus','certified_d']})
    controls=[[x['state'],[e['command'] for e in (x.get('execution') or [])]] for x in a[:-1]]
    return dict(prefix=sha(encode([prefix,gate])),views=sha(encode([controls,end['state']])),
         actions=sha(encode(without_time(o['steps']))),masked=sum(x.get('masked',False) for x in a))

def collect(instrument,frame,w,tag,ident,index):
    r,v,measure=inspect(instrument,w,frame,False)
    if frame['method']['picker']=='Cycle':
        q=cyclecheck(frame)
        assert q['plan']==r['sequence'] and q['best']==r['gap']
        for k in v['profile'][1:]:
            assert abs(frame['steps'][k['tick']-1]['plan']['terms']['objective']-k['forecast'])<1.e-6
    coord=dict(id=ident,idx=index,tag=tag,kind=w['kind'],width=w['width'],n=w['n'])
    ticks=[]
    for k in v['profile']:
        ticks.append(dict(**coord,tick=k['tick'],sector=k.get('sector',''),gap=k.get('gap',360),
                     slack=k['slack'],forecast=k.get('forecast',''),realized=k.get('realized',''),
                     dx=k['d'][0],dz=k['d'][1],positive=r['positive'],risk=r['risk'],status=r['status']))
    return dict(**coord,**r,**condensed(frame,r)),ticks

def paired(d):
    for a,b,query in [(k,k+'Try','insert') for k in 'Hull Cycle Even Rim Fixed Drop'.split()]+[
                        ('Fixed','Drop','mask'),('FixedTry','DropTry','mask'),
                        ('Cycle','Even','order'),('Cycle','Hull','order')]:
        if a not in d or b not in d:continue
        x=d[a];y=d[b]
        same=int(x['views']==y['views']);end=int(x['actions']==y['actions'])
        if query=='insert':
            assert same and x['prefix']==y['prefix'],(x['id'],a,b,x['idx'])
            if x['positive']:assert end
            else:assert not x['success']
        if query=='mask':
            # A constraint failure observed at an earlier step would invalidate
            # the equal-motion interpretation and is separately retained.
            assert y['masked']==y['looks'] and not x['masked']
        yield dict(id=x['id'],idx=x['idx'],kind=x['kind'],ref=a,other=b,contrast=query,
             views=same,complete=end,same_angles=int(x['sequence']==y['sequence']),
             cert=x['positive'],additional=int(not x['positive'] and y['positive']),
             lost=int(x['positive'] and not y['positive']),xs=x['success'],ys=y['success'],
             xr=x['risk'],yr=y['risk'],wins=int(x['success']>y['success']),losses=int(x['success']<y['success']),
             risk_more=int(x['risk']>y['risk']),risk_less=int(x['risk']<y['risk']))

def counts(rows):
    groups=defaultdict(list)
    for x in rows:groups[x['tag'],x['kind']].append(x)
    for (t,k),a in sorted(groups.items()):
        def avg(q):
            b=[x[q] for x in a if x[q]!='']
            return mean(b) if b else ''
        sums='looks finished positive false_disk conflict contradicted unsignaled risk risk_preempted success blocked_success masked'.split()
        means='unique gap forecast realized zero under missing miss0 miss1 miss2 miss3 miss4 miss5'.split()
        yield dict(tag=t,kind=k,episodes=len(a),**{q:sum(int(x[q]) for x in a) for q in sums},
                    **{q:avg(q) for q in means},full_circle=sum(x['gap']==45. for x in a),
                    early=sum(0<=x['early']<x['looks'] for x in a))

def paired_counts(rows):
    groups=defaultdict(list)
    for x in rows:groups[x['ref'],x['other'],x['contrast'],x['kind']].append(x)
    for (t,u,q,k),a in sorted(groups.items()):
        keys='views complete same_angles cert additional lost xs ys xr yr wins losses risk_more risk_less'.split()
        yield dict(ref=t,other=u,contrast=q,kind=k,n=len(a),**{v:sum(int(x[v]) for x in a) for v in keys})

def analyze(name):
    dest=Path('analysis')/name
    ins=['hull/'+k for k in ('post.py','diagnose.py','measure','measure.cpp','resolve.py','support.hpp','check.py')]
    ins+=['data/'+name+'/index.json',str(dest/'summary.lock.json'),'config/arm.json']
    roots={k:digest(k) for k in ins}
    key=sha(encode(roots))
    folder=Path('review')/'support'/name/key
    folder.mkdir(exist_ok=True,parents=True)
    lock=(folder/'work.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    cfg,items=check_all(name)
    batches=defaultdict(dict)
    for x in items:
        if cfg['methods'][x['tag']]['method']=='Aperture':batches[x['id']][x['tag']]=x
    out=[];ticks=[];against=[]
    with Pipe('hull/measure') as child:
        for seq,(ident,entries) in enumerate(sorted(batches.items())):
            assert all(digest(e['file'])==e['hash'] for e in entries.values())
            w=family(next(iter(entries.values()))['set'],ident)['scenes']
            stamp0=sha(encode([key,entries,w]))
            cache=folder/(ident+'.json.gz')
            if cache.exists():
                z=read(cache)
                assert z['stamp']==stamp0 and sha(encode(z['body']))==z['hash']
                rows,steps,contrasts=z['body']
            else:
                rows=[];steps=[];contrasts=[]
                methods={k:read(v['file']) for k,v in entries.items()}
                for idx,scene in enumerate(w):
                    d={}
                    for t,episodes in sorted(methods.items()):
                        assert len(episodes)==len(w)==9
                        r,records=collect(child,episodes[idx],scene,t,ident,idx)
                        rows.append(r);steps.extend(records);d[t]=r
                    contrasts.extend(paired(d))
                z=[rows,steps,contrasts]
                dump(cache,dict(stamp=stamp0,body=z,hash=sha(encode(z))))
            out.extend(rows);ticks.extend(steps);against.extend(contrasts)
            if seq%4==0:print(stamp(),name,seq+1,'of',len(batches),len(out),len(ticks),flush=True)
    emitted={}
    for q,rows in [('support_rays.csv.gz',out),('support_steps.csv.gz',ticks),
                   ('support_patterns.csv',counts(out)),('view_pairs.csv.gz',against),
                   ('view_totals.csv',paired_counts(against))]:
        if q.startswith('view') and not against:continue
        save_csv(dest/q,rows);emitted[str(dest/q)]=digest(dest/q)
    dump(dest/'support_rays.json',dict(inputs=roots,outputs=emitted,episodes=len(out),frames=len(ticks),pairs=len(against)))
    print('PASS',stamp(),name,len(batches),'groups',len(out),'paths',len(ticks),'probes',len(against),'pairs',flush=True)

if __name__=='__main__':
    os.chdir(root)
    for n in sys.argv[1:]:
        assert n in ('curve_hull_test','curve_hull_val')
        analyze(n)

