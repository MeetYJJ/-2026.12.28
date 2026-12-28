#!/usr/bin/python3
"""Recover and independently validate the complete time-limited candidate sets.
The original timing, attempt count, selected posture and measured outcomes are fixed.
"""
from pathlib import Path
import sys,math
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/p) for p in ('snapshot','scripts')]
from driver import *
import numpy as np
directory=Path('data/efficiency')
batches={'primary':'pose_frames','strong':'inverse'}
folder=Path('analysis/efficiency')
def select_records(group,mode):
    return [x for x in read('data/'+batches[group]+'/index.json') if x['mode']==mode]
def ask(row,sim):
    assert digest(row['file'])==row['hash']
    src=read(row['file']);x=src['output'];cfg=settings()
    f=read(fpath('poses',row['id']));k=stream(cfg['stream'],row['id'],0)
    p=inputs(f,cfg,None,row['slot'],src['history'],k,True)
    p['methods']=[]
    for t in src['order']:
        v=x['methods'][t]
        arr=[z['trials'] for z in v['timed']]
        assert arr==sorted(arr)
        spec=cfg['selectors'].get(t,dict(method=t))
        p['methods'].append(dict(spec,completed=arr))
    result=sim(p)
    for k in ('points','state','nroi','seen','stream','sigma','tick','prior'):assert result[k]==x[k],k
    assert set(result['methods'])==set(x['methods'])
    for k,v in result['methods'].items():
        c=v.get('candidates',[]);logged=x['methods'][k]['timed']
        assert len(c)==logged[-1]['legal']
        for slot,a in enumerate(logged):
            y=v['milestones'][slot]
            for h in ['trials','chosen','legal','solved','path_calls']:
                assert a[h]==y[h],(row['file'],k,slot,h,a[h],y[h])
            if a['chosen']>=0:
                z=c[a['chosen']]
                for h in ('ds','q','score'):assert z[h]==a[h],(h,row['file'],k)
                for h in ('gain','risk','status','visible','new','path','valid','dy'):
                    assert z[h]==a['check'][h],(h,row['file'],k)
        for key in ('ms','prepare'):v.pop(key,None)
    return dict(origin=row,output=result)
def group_points(c):
    def item(e):
        if 'check' in e:v=e['end']['cam'];a=e['check']
        else:v=e['cam'];a=e
        return [v['p'],v['f'],v['up'],a['status'],a['gain']]
    return [item(e) for e in c]
def counts(sim,c,stops):
    return sim(dict(points=group_points(c),stops=stops))
def smoke():
    from analyse import distinct
    with Pipe('efficiency/count') as sim,Pipe('efficiency/unique') as eq:
        rows=select_records('primary','timed')
        for i in (0,1,2,3,126,254,315,424,510):
            r=rows[i];o=ask(r,sim);n=0
            for tag,v in o['output']['methods'].items():
                c=v.get('candidates',[]);n+=len(c)
                u=[q['legal'] for q in v['milestones']]
                x=counts(eq,c,u)
                for z in x:
                    assert z['unique_legal']<=z['legal'] and z['unique_d1']<=z['arrived']
                    assert z['arrived']+z['failed']+z['contact']+z['uncertified']==z['legal']
                if len(c)<=300:
                    for j in (1,10,100,500):
                        y=distinct([dict(end=dict(cam=k['cam'])) for k in c if k['gain']>=j])
                        assert x[-1]['unique_d'+str(j)]==y
            print('PASS',r['id'],r['slot'],n,flush=True)
def lock():
    src=[str(p) for p in Path('efficiency').iterdir() if p.is_file()]+['snapshot/inputs.lock','manifests/inverse.lock',
        'docs/有效观测效率复核.md']
    fixed('manifests/efficiency.lock',''.join(digest(k)+'  '+k+'\n' for k in sorted(src)).encode())
def check():
    checklock()
    for p in ('manifests/inverse.lock','manifests/efficiency.lock'):
        for row in Path(p).read_text().splitlines():
            h,f=row.split('  ',1)
            assert digest(f)==h,f
def run(group,workers):
    check();b=directory/group;b.mkdir(parents=True,exist_ok=True)
    lock0=(b/'write.lck').open('w');fcntl.flock(lock0,fcntl.LOCK_EX|fcntl.LOCK_NB)
    cfg0=dict(code=digest('manifests/efficiency.lock'),input=digest('data/'+batches[group]+'/index.json'),group=group)
    fixed(b/'settings.json',encode(cfg0)+b'\n')
    x=select_records(group,'timed');random.Random(390911).shuffle(x)
    local=threading.local();p=[]
    def work(r):
        dest=b/'parts'/r['id']/(r['slot']+'.json.gz');ok=dest.with_suffix('.ok');key=sha(encode([cfg0,r]))
        if ok.exists():
            z=read(ok);assert z['key']==key and z['hash']==digest(dest)
            return z
        if not hasattr(local,'process'):
            local.process=Pipe('efficiency/count');p.append(local.process)
        v=ask(r,local.process)
        dump(dest,v);n=sum(len(u.get('candidates',[])) for u in v['output']['methods'].values())
        out=dict(id=r['id'],slot=r['slot'],key=key,file=str(dest),hash=digest(dest),n=n)
        dump(ok,out);return out
    out=[];last=0;total=0
    with (b/'events.jsonl').open('a',buffering=1) as log:
        try:
            with cf.ThreadPoolExecutor(max_workers=max(1,min(workers,5))) as pool:
                for r in pool.map(work,x):
                    total+=r['n'];out.append(r)
                    log.write(encode(dict(utc=stamp(),done=len(out),**r)).decode()+'\n')
                    if time.monotonic()-last>60:
                        last=time.monotonic();resource()
                        print(stamp(),group,len(out),'of',len(x),total,'offline outcomes',flush=True)
        finally:
            for h in p:h.__exit__(None,None,None)
    fixed(b/'index.json',encode(sorted(out,key=lambda z:z['file']))+b'\n')
    print('PASS recovered',group,len(out),'states',total,'candidates',flush=True)
def stats(group):
    check();rows=[];n=0
    timing=read(directory/group/'index.json');assert len(timing)==512
    time_index={(t['id'],t['slot']):t for t in timing}
    with Pipe('efficiency/unique') as sim:
        for no,t in enumerate(select_records(group,'count')):
            m=time_index[t['id'],t['slot']]
            for row in (t,m):
                assert digest(row['file'])==row['hash']
                v=read(row['file']);timed='origin' in v
                for tag,k in v['output']['methods'].items():
                    if timed:
                        cur=k.get('candidates',[])
                        args=[(t0,r['trials'],r['legal'],r['chosen']) for t0,r in zip((15,40,80),k['milestones'])]
                    else:
                        cur=k.get('options',[])
                        args=[(0,k['attempts'],len(cur),k['plan']['chosen'])]
                    result=counts(sim,cur,[u[2] for u in args]);n+=len(cur)
                    for (budget,attempts,size,idx),z in zip(args,result):
                        assert size==z['legal']==z['arrived']+z['failed']+z['contact']+z['uncertified']
                        for f in ('legal','d1','d10','d100','d500','fine','coarse'):
                            assert 0<=z['unique_'+f]<=z[f]
                        gain=0 if idx<0 else (cur[idx]['gain'] if timed else cur[idx]['check']['gain'])
                        out=dict(run=group,id=t['id'],type=t['id'].split('_')[0],slot=t['slot'],tag=tag,
                                 budget=budget,file=row['file'],hash=row['hash'],attempts=attempts,
                                 selected_gain=gain,selected_valid=int(gain>0),**z)
                        rows.append(out)
            if no%64==63:print(stamp(),group,'parsed',no+1,n,flush=True)
    save_csv(folder/(group+'.csv.gz'),rows)
    keys0=[k for k in rows[0] if k not in ('run','id','type','slot','tag','budget','file','hash')]
    tags=sorted({v['tag'] for v in rows})
    summaries=[];effects=[]
    rng=np.random.RandomState(147308)
    W=np.column_stack([rng.multinomial(64,[1/64]*64,20000) for _ in range(2)])/128
    for stamp0 in (0,15,40,80):
        arrays={};scl=1000/stamp0 if stamp0 else 1.
        for tag in tags:
            v=sorted([r for r in rows if r['tag']==tag and r['budget']==stamp0],key=lambda r:(r['id'],r['slot']))
            assert len(v)==512
            assert all(len({r['id'] for r in v[j:j+4]})==1 for j in range(0,512,4))
            mat=np.array([[r[k] for k in keys0] for r in v],dtype=np.float64)
            means=mat.reshape(128,4,-1).mean(axis=1)
            a=dict(run=group,tag=tag,budget=stamp0,n=len(v),**dict(zip(keys0,mat.mean(axis=0))))
            a['per_second']=a['unique_d1']*scl if stamp0 else ''
            a['distinct_total']=int(mat[:,keys0.index('unique_d1')].sum())
            a['had_valid']=np.mean(mat[:,keys0.index('unique_d1')]>0)
            a['unique_d1_lo'],a['unique_d1_hi']=np.percentile(W@means[:,keys0.index('unique_d1')],[2.5,97.5])
            summaries.append(a);arrays[tag]=means
        for ref in ['P0','R2']:
            for tag,a in arrays.items():
                if tag==ref:continue
                delta=arrays[ref]-a
                keys=['unique_d1','unique_d10','unique_d100','unique_d500','unique_fine','unique_coarse','selected_valid','selected_gain']
                change=delta[:,[keys0.index(k) for k in keys]]
                bounds=np.percentile(W@change,[2.5,97.5],axis=0)
                z=dict(run=group,ref=ref,other=tag,budget=stamp0,n=512,groups=128)
                for j,k in enumerate(keys):
                    z[k+'_d']=change[:,j].mean();z[k+'_lo'],z[k+'_hi']=bounds[:,j]
                effects.append(z)
    save_csv(folder/(group+'_summary.csv'),summaries);save_csv(folder/(group+'_effects.csv'),effects)
    print('PASS',group,len(rows),'decisions',n,'options with every case retained',flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='smoke':smoke()
    elif sys.argv[1]=='freeze':lock()
    elif sys.argv[1]=='run':run(sys.argv[2],int(sys.argv[3]))
    elif sys.argv[1]=='stats':stats(sys.argv[2])
    else:raise ValueError('smoke, freeze, run <primary|strong> [workers], stats <primary|strong>')

