#!/usr/bin/python3
"""Single-core randomized crossover. Every row must replay its own F01 trajectory."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
from paired_build import without_time
import json,random
directory=Path('data/timing')
folder=Path('analysis/timing')
labels='R2 H0 R1 R4 Contour Q8 P3F Work VisualWork TBSc TBSwarm'.split()
def build():
    jobs=[];rng=random.Random(13485)
    for prefix,start in [('duct',520000),('matrix',510000)]:
        # Choosing three different mothers per cell, no duplication across cells.
        values=rng.sample(range(start,start+200),48)
        for j,seed in enumerate(values):
            ident=prefix+'_'+str(seed)
            jobs.append(dict(id=ident,idx=j%16,family=prefix))
    items=[]
    for round_ in range(3):
        keys=jobs.copy();rng.shuffle(keys)
        for k in keys:
            order=labels.copy();rng.shuffle(order)
            items.append(dict(order=order,repetition=round_,**k))
    return items
def pin():
    core=max(os.sched_getaffinity(0));os.sched_setaffinity(0,[core])
    assert os.sched_getaffinity(0)=={core}
    return core
def extra(cpu):
    loc=Path('/sys/devices/system/cpu/cpu%d/cpufreq/scaling_cur_freq'%cpu)
    return dict(cpu=cpu,khz=int(loc.read_text()) if loc.exists() else -1,
                load1=float(Path('/proc/loadavg').read_text().split()[0]),utc=stamp())
def req(spec,id_,index,method):
    k='TBSc' if method=='TBSwarm' else method
    w=family(spec['set'],id_)['scenes'][index]
    x=task_request(spec,k,spec['set'],dict(id=id_),index,w)
    x['warm']=method=='TBSwarm'
    return x
def trial():
    specs=read('config/confirm.json')['batches']['confirm']
    c=pin()
    with Pipe('audit/pinned') as run,Pipe(cwd=verify('F01')[0]) as baseline,Pipe('bin/generate') as gen:
        for fam,seed,w in [('duct',9322,86),('matrix',8390,70)]:
            q=gen(dict(type=fam,seed=seed,counts=[4],widths=[w]))['scenes'][0]
            for k in labels:
                p=request(q,specs['methods']['TBSc' if k=='TBSwarm' else k],8304,warm=k=='TBSwarm')
                u=run(p);v=baseline(p)
                assert without_time(u)==without_time(v)
                print('PASS',fam,k,'core',c,u['summary']['actions'],flush=True)
def lock():
    fixed('audit/timing.json',encode(build())+b'\n')
    src='audit/timing.py audit/pinned.cpp audit/pinned audit/timing.json manifests/final-inputs.lock config/confirm.json docs/计时复核方案.md'.split()
    fixed('manifests/timing.lock',''.join(digest(p)+'  '+p+'\n' for p in src).encode())
def check():
    for s in Path('manifests/timing.lock').read_text().splitlines():
        h,p=s.split('  ',1)
        assert digest(p)==h,p
def measure():
    check();cpu=pin();cfg,index=check_all('confirm')
    assert all(cfg[k]==v for k,v in read('config/confirm.json')['batches']['confirm'].items())
    directory.mkdir(parents=True,exist_ok=True)
    f=(directory/'write.lck').open('w');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    lockval=digest('manifests/timing.lock')
    fixed(directory/'settings.json',encode(dict(cpu=cpu,lock=lockval,index=digest('data/confirm/index.json')))+b'\n')
    groups=[];jset=read('audit/timing.json');assert jset==build()
    start=time.monotonic();last=0.
    print(stamp(),'core',cpu,'cycles',len(jset),flush=True)
    with Pipe('audit/pinned') as run,(directory/'events.jsonl').open('a',buffering=1) as log:
        for i,k in enumerate(jset):
            dst=directory/'parts'/('%04d.json.gz'%i);ok=dst.with_suffix('.ok')
            u=k['id'];j=k['idx']
            key=sha(encode([lockval,k,digest(directory/'settings.json')]))
            if ok.exists():
                mark=read(ok);assert mark['key']==key and mark['hash']==digest(dst)
            else:
                results=[]
                for z,tag in enumerate(k['order']):
                    p=path('confirm','test',u,('TBSc' if tag=='TBSwarm' else tag))
                    h=digest(p);assert h==read(p.with_suffix('.ok'))['hash']
                    task=req(cfg,u,j,tag)
                    begin=extra(cpu);t=time.monotonic()
                    o=run(task)
                    elapsed=(time.monotonic()-t)*1000.
                    end=extra(cpu)
                    ref=read(p)[j]
                    got=sha(encode(without_time(o)))
                    assert got==sha(encode(without_time(ref))),(k,tag)
                    s=o['summary'];frames=o['steps'];ds=[q['decision_ms'] for q in frames if 'plan' in q]
                    assert abs(sum(ds)-s['decision_ms'])<1.e-8
                    results.append(dict(tag=tag,order=z,decision_ms=ds,fusion_ms=s['fusion_ms'],sensor_ms=s['sensor_ms'],
                             monitor_ms=s['monitor_ms'],episode_ms=s['episode_ms'],wall_ms=elapsed,status=s['status'],
                             path=str(p),sha=h,check=got,begin=begin,end=end))
                dump(dst,dict(input=k,order=i,rows=results))
                mark=dict(key=key,hash=digest(dst),file=str(dst),index=i)
                dump(ok,mark);log.write(encode(dict(utc=stamp(),**mark)).decode()+'\n')
            groups.append(mark)
            if time.monotonic()-last>=45:
                last=time.monotonic();resource();print(stamp(),len(groups),'/',len(jset),'elapsed',int(last-start),flush=True)
    fixed(directory/'index.json',encode(groups)+b'\n')
    print('PASS',stamp(),'complete matching including cache-warm',len(groups)*len(labels))
def stats():
    check();rows=[];ids=[];times=[];costs=collections.defaultdict(list)
    obs=read(directory/'index.json');assert len(obs)==288
    for k in obs:
        assert digest(k['file'])==k['hash']
        d=read(k['file']);a=d['input'];assert d['order']==k['index']
        for r in d['rows']:
            x=r['decision_ms'];tag=r['tag'];total=sum(x)
            row=dict(tag=tag,id=a['id'],idx=a['idx'],family=a['family'],order=r['order'],repetition=a['repetition'],
                 count=len(x),decision_ms=total,ms_per_decision=total/len(x),first=x[0],fusion_ms=r['fusion_ms'],
                 online_ms=total+r['fusion_ms'],episode_ms=r['episode_ms'],wall_ms=r['wall_ms'],
                 cpu=r['begin']['cpu'],frequency=r['begin']['khz'],load=r['begin']['load1'],
                 utc=r['begin']['utc'],raw=r['path'],sha=r['sha'],trajectory=r['check'])
            rows.append(row);costs[tag].extend(x)
    save_csv(folder/'repetitions.csv',rows)
    # A block is one underlying scene across all methods and repetitions.
    index=sorted({r['id'] for r in rows});assert len(index)==96
    gen=np.random.RandomState(514906)
    W=np.hstack([gen.multinomial(48,[1/48]*48,20000) for _ in range(2)])/96
    estimates={}
    for tag in labels:
        group=sorted([r for r in rows if r['tag']==tag],key=lambda z:(z['id'],z['repetition']))
        assert len(group)==96*3 and all(r['id']==index[i//3] for i,r in enumerate(group))
        assert len({(r['id'],r['trajectory']) for r in group})==96
        keys0='count decision_ms first online_ms fusion_ms'.split()
        v=np.array([[r[k] for k in keys0] for r in group]).reshape(96,3,-1)
        assert np.ptp(v[:,:,0],axis=1).max()==0
        # median per scene across repeats, count per scene once
        v=np.median(v,axis=1)
        y=np.vstack([v.mean(axis=0),W@v])
        y=np.column_stack([y[:,1]/y[:,0],y[:,2],y[:,3],y[:,4]])
        estimates[tag]=y
        ids.append(dict(tag=tag,n=96,decisions=int(v[:,0].sum()),samples=len(costs[tag]),
             median=float(np.median(costs[tag])),p95=float(np.percentile(costs[tag],95)),p99=float(np.percentile(costs[tag],99))))
    for r in ids:
        x=estimates[r['tag']];ref=estimates['R2']
        for i,key in enumerate(['per_decision','first','online','fusion']):
            for label,v in [(key,x[:,i]),(key+'_vs_R2',x[:,i]-ref[:,i]),(key+'_R2_saving',1-ref[:,i]/x[:,i])]:
                r[label]=v[0];r[label+'_lo'],r[label+'_hi']=np.percentile(v[1:],[2.5,97.5])
    save_csv(folder/'summary.csv',ids)
    print('PASS',len(rows),'calls',sum(len(x) for x in costs.values()),'decisions',len(index),'independent geometries',flush=True)
if __name__=='__main__':
    os.chdir(root)
    {'smoke':trial,'freeze':lock,'run':measure,'stats':stats}[sys.argv[1]]()

