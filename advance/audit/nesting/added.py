#!/usr/bin/python3
"""Re-verify a frozen successful command path against the added objects only."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[2]/p) for p in ('curve','scripts','audit')]
from base import *
from inference import checked,boot_weights
import numpy as np
os.chdir(root)
CROSS='audit/nesting/cross'
GUARD='audit/arc_guard'
RUNS=['curve_slots','curve_sil_test','curve_sil_frames']
BUCKETS=['new','reroute','blocked','unforced','failed','retained']
OUTCOMES=['sparse','dense','unmodified','cost','feedback','net','uncertain']+BUCKETS
def compact(x):
    return {k:x[k] for k in ('q','feed')}
def actions(q):
    assert q['summary']['success']==1
    return [[compact(u['command']) for u in z['execution']] for z in q['steps'] if 'execution' in z]
def truncate(q,u):
    a=[]
    for j,x in enumerate(q['steps']):
        obs=dict(state=compact(x['state']),execution=[])
        a.append(obs)
        for k,t in enumerate(x.get('execution',[])):
            r=dict(command=compact(t['command']))
            obs['execution'].append(r)
            if (j,k)==(u.get('tick'),u.get('piece')):
                for w in ('link','obj','until_t','safe_t','stop'):r[w]=u[w]
                r['uncertified']=u['status']=='uncertified'
                return dict(summary=dict(y=u['y'],success=0),steps=a)
    assert u['status']=='success' and abs(u['y']-q['summary']['y'])<1.e-7 and u['lower']>0.
    return dict(summary=dict(y=u['y'],success=1),steps=a)
def calc(cross,guard,extra,successful):
    if not successful:return {}
    assert extra
    keys=list(successful)
    results=cross(dict(extra=dict(geom=extra),motions=[actions(successful[t]) for t in keys]))
    items=[truncate(successful[k],u) for k,u in zip(keys,results)]
    checked0=guard(dict(geom=extra,items=items))
    assert len(checked0)==len(successful)==len(results)
    out={}
    for k,y,x in zip(keys,results,checked0):
        assert x['contact']==int(y['status']=='contact') and x['uncertified']==int(y['status']=='uncertified')
        assert x['steps']==y['steps'] and x['unproved']==0 and x['lower_mm']>0
        y['min_guard']=x['lower_mm']
        y['witness_mm']=x['hit_gap'] if x['contact'] else None
        out[k]=y
    return out
def group_flags(s,e,c):
    assert c<=s
    vals=dict(new=(not s and e),reroute=(s and not c and e),blocked=(s and not c and not e),
        unforced=(c and not e),failed=(not s and not e),retained=(c and e))
    v={k:int(b) for k,b in vals.items()}
    assert sum(v.values())==1
    v.update(cost=c-s,feedback=e-c,net=e-s)
    assert v['net']==v['cost']+v['feedback']==v['new']-v['blocked']-v['unforced']
    assert v['feedback']==v['new']+v['reroute']-v['unforced']
    return v
def gather(name,g,files,cross,guard):
    w=g['scenes'];kind=g['type']
    x={t:read(q['file']) for t,q in files.items()}
    result=[]
    for a,lo in enumerate(w):
        for b,hi in enumerate(w):
            if hi['n']<=lo['n'] or lo['width']!=hi['width']:continue
            k=len(lo['geom'])
            assert encode(lo['geom'])==encode(hi['geom'][:k])
            assert encode(lo['gates'])==encode(hi['gates'][:lo['n']])
            extra=hi['geom'][k:]
            assert len(extra)==(hi['n']-lo['n'])*dict(rail=2,slot=4,barred=6,frame=4)[kind]
            ok={t:f[a] for t,f in x.items() if f[a]['summary']['success']}
            check=calc(cross,guard,extra,ok)
            for tag,q in x.items():
                v=q[a];h=q[b]
                s=v['summary']['success'];d=h['summary']['success']
                assert (tag in check)==bool(s)
                z=check.get(tag,dict(status='not_applicable'))
                c=int(z['status']=='success')
                j=z.get('obj',-1)
                row=dict(batch=name,id=files[tag]['id'],family=kind,tag=tag,seed=g['seed'],width=lo['width'],
                  start=lo['n'],end=hi['n'],idx_a=a,idx_b=b,stream_a=v['stream'],stream_b=h['stream'],
                  sparse=s,dense=d,unmodified=c,uncertain=int(z['status']=='uncertified'),**group_flags(s,d,c))
                row.update(outcome_a=v['summary']['status'],outcome_b=h['summary']['status'],status=z['status'],
                    obstruction=extra[j]['tag'] if j>=0 else '',obj=j+k if j>=0 else '',path=files[tag]['file'],digest=files[tag]['hash'])
                for f in 'tick piece steps safe_t until_t link min_guard witness_mm queries y'.split():row[f]=z.get(f,'')
                result.append(row)
    assert len(result)==len(x)*(9 if len(w)==9 else 3)
    return result
def sample():
    for s,e,c in [(s,e,c) for s in range(2) for e in range(2) for c in range(s+1)]:group_flags(s,e,c)
    mk=lambda y,x:dict(c=[x,y,0.],h=[2.,1.,4.],r=np.eye(3).tolist(),radius=0.,tag='sample')
    seq=[dict(q=[0.]*10,feed=22*i) for i in range(17)]
    trial=dict(summary=dict(y=322.,success=1),steps=[dict(state=t,execution=[dict(command=seq[i+1])] if i<16 else []) for i,t in enumerate(seq)])
    with Pipe(CROSS) as plug,Pipe(GUARD) as verify:
        for i in range(6):
            y=31.+i*41.
            for off in (0.,12.,31.997,32.003,48.):
                r=calc(plug,verify,[mk(y,off)],{'axis':trial})['axis']
                assert (r['status']=='contact')==(off<32.),r
                if off==0:
                    assert abs(r['y']+30.-(y-1.))<.1
        loc=0
        for ident in ('slot_1700001','rail_1710001'):
            v=family('curve_slots',ident)
            q=[p for p in check_all('curve_slots')[1] if p['id']==ident]
            a=gather('curve_slots',v,{p['tag']:p for p in q},plug,verify)
            assert len(a)==33
            loc+=len(a)
    print('PASS',stamp(),'30 straight poses, 6 partitions and',loc,'matched controls')
def run_added(name):
    assert name in RUNS
    for h in ['nesting-plan','nesting','scenes-'+name]:verify_lock(h)
    if name.startswith('curve_sil'):verify_lock('sil-held')
    summary=checked(name)
    cfg0,index=check_all(name)
    files={(v['id'],v['tag']):v for v in index}
    allrows=[];start=time.monotonic()
    code=digest('manifests/nesting.lock')
    with Pipe(CROSS) as cross,Pipe(GUARD) as guard:
        for _,u in cases(cfg0):
            ident=u['id']
            selection={t:files[ident,t] for t in sorted(cfg0['methods'])}
            assert all(digest(v['file'])==v['hash'] for v in selection.values())
            hash0=sha(encode([u,code,selection]))
            f=Path('data/nesting')/name/(ident+'.json.gz')
            if not f.exists():
                y=gather(name,family(name,ident),selection,cross,guard)
                dump(f,dict(lock=hash0,digest=sha(encode(y)),rows=y))
            else:
                record=read(f);y=record['rows']
                assert record['lock']==hash0 and record['digest']==sha(encode(y))
            allrows+=y
            if time.monotonic()-start>60:
                print(stamp(),name,ident,len(allrows),'pairs',flush=True);start=time.monotonic()
    assert len(allrows)*(1 if name.endswith('_frames') else 2)==summary['n']
    dest=Path('analysis/nesting')/name
    save_csv(dest/'pairs.csv.gz',allrows)
    report(dest,allrows)
    dump(dest/'trace.json',dict(name=name,n=len(allrows),input=summary,version=code,
        table={p.name:digest(p) for p in dest.glob('*.csv*')}))
    print('PASS',stamp(),name,len(allrows),'paired cases',sum(t['sparse'] for t in allrows),'trajectories',
          sum(t['steps'] or 0 for t in allrows),'edges',sum(t['uncertain'] for t in allrows),'uncertified',flush=True)

def report(dest,rows,prefix=''):
    groups=collections.defaultdict(list)
    for row in rows:
        for f,w in [('all',0),(row['family'],0),(row['family'],row['width'])]:
            groups[(row['tag'],f,int(w),row['start'],row['end'])].append(row)
    summaries=[];effects=[]
    for (tag,f,w,n,k),sel in sorted(groups.items()):
        head=dict(tag=tag,family=f,width=w,start=n,end=k)
        vals=collections.defaultdict(list)
        for row in sel:
            vals[row['family'],row['id']].append([int(row[t]) for t in OUTCOMES])
        keys=sorted(vals)
        counts=collections.Counter(k[0] for k in keys)
        sizes=tuple(counts[f0] for f0 in sorted(counts))
        assert len(set(sizes))==1
        z=np.array([vals[k0] for k0 in keys])
        assert z.shape[1]==(1 if w else 3)
        total=z.sum(axis=(0,1))
        result=dict(**head,groups=len(vals),n=len(sel),**dict(zip(OUTCOMES,map(int,total))))
        result['cost_high']=result['cost']+result['uncertain']
        result['feedback_low']=result['feedback']-result['uncertain']
        assert result['cost_high']<=0 and result['cost_high']+result['feedback_low']==result['net']
        assert sum(result[u] for u in BUCKETS)==result['n']
        assert all(n-c-d==0 for n,c,d in zip(z[:,:,5].sum(axis=1),z[:,:,3].sum(axis=1),z[:,:,4].sum(axis=1)))
        summaries.append(result)
        if w:continue
        low,high=np.percentile(boot_weights(sizes)@z.mean(axis=1),[2.5,97.5],axis=0)
        for col,t in enumerate(OUTCOMES):
            effects.append(dict(**head,groups=len(vals),n=len(sel),outcome=t,value=float(total[col]/len(sel)),
                            lo=float(low[col]),hi=float(high[col])))
    save_csv(dest/(prefix+'totals.csv'),summaries)
    save_csv(dest/(prefix+'bounds.csv'),effects)
if __name__=='__main__':
    task=sys.argv[1]
    if task=='test':sample()
    else:run_added(task)

