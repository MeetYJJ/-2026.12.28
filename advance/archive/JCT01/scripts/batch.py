#!/usr/bin/python3
"""Paired grouped experiment runner.  A committed shard is one method × geometry family."""
from common import *
from freeze import verify
import argparse,fcntl,shutil,concurrent.futures as cf,threading,random,sys,re
def safe(s):
    if not re.fullmatch(r'[\w.-]+',s) or s in ('.','..'): raise ValueError(s)
    return s
def fixed(p,b):
    p=Path(p)
    if p.exists():
        if p.read_bytes()!=b:raise RuntimeError('immutable input differs '+str(p))
    else:atomic(p,b)
def resource():
    free=shutil.disk_usage('.').free
    available=int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])
    if free<8*(1<<30) or available<4*(1<<20):raise RuntimeError('disk or RAM safety floor')
def expand(spec):
    for cell in spec['design']:
        k=cell.copy();start=k.pop('start');size=k.pop('size')
        for i in range(size):yield dict(k,seed=start+i)
def scenes(name,spec):
    folder=Path('data/scenes')/safe(name)
    where,hash0=verify(spec['version'])
    jobs=list(expand(spec))
    if len({(t["type"],t["seed"]) for t in jobs})!=len(jobs):raise ValueError('reused family')
    folder.mkdir(parents=True,exist_ok=True)
    fixed(folder/'spec.json',encode(dict(spec,lock=hash0))+b'\n')
    log=[]
    resource()
    with Pipe(spec.get('generator','bin/generate'),cwd=where) as make:
        for k,job in enumerate(jobs):
            identity='%s_%d'%(safe(job['type']),job['seed'])
            p=folder/(identity+'.json.gz')
            if not p.exists():dump(p,make(job))
            f=read(p)
            if f['seed']!=job['seed'] or f['type']!=job['type']:raise RuntimeError('world mismatch')
            if f['type']=='matrix':
                assert f['cert']['ok'] and len(f['scenes'])==len(job['counts'])*len(job['widths'])
            log.append(dict(id=identity,hash=digest(p),n=len(f['scenes']),
                       geometry=[sha(encode(w['geom'])) for w in f['scenes']]))
    fixed(folder/'worlds.json',encode(log)+b'\n')
    print('SCENES',stamp(),name,len(log),sum(x['n'] for x in log),digest(folder/'worlds.json'),flush=True)
def keys(name):
    folder=Path('data/scenes')/safe(name)
    rows=read(folder/'worlds.json')
    for x in rows:
        if digest(folder/(x['id']+'.json.gz'))!=x['hash']:raise RuntimeError('world modified '+x['id'])
    return rows
def fpath(name,identity):
    return Path('data/scenes')/safe(name)/(safe(identity)+'.json.gz')
def stream(start,identity,index):
    # A public PRNG stream independent of geometry construction.
    return int(sha(encode([int(start),identity,index]))[:12],16)
def cases(spec,verifyworld=True):
    sets=[spec['set']] if isinstance(spec['set'],str) else spec['set']
    if len(set(sets))!=len(sets):raise ValueError('reused set')
    for name in sets:
        rows=keys(name) if verifyworld else read(Path('data/scenes')/safe(name)/'worlds.json')
        for x in rows:
            yield name,x
def path(run,name,ident,tag):
    return Path('data')/safe(run)/'parts'/safe(name)/safe(ident)/(safe(tag)+'.json.gz')
def validate(o):
    s=o['summary'];v=o['steps'];st=s['status']
    if st not in ['success','contact','uncertified','budget','feed_cap','no_direction','no_endpoint','no_reference','path_budget','one','timeout','stuck','lp_failure']:
        raise ValueError(st)
    assert 1<=s['frames']==len(v) and int(st=='success')==s['success']
    assert 0<=s['roi_init']<=s['roi_after']<=s['roi_total'] and s['roi_after']==sum(t['new'] for t in v)
    assert s['max_deg']<=25.000001 and (-1000<s['y']<1000)
    if st=='success':assert s['min_lower']>0
    assert s['actions']<=s['frames']
    for t in v:
        if 'execution' in t:
            assert 'plan' in t and t['plan']['status']=='ok' and t['plan']['chosen']>=0
            for p in t['execution']:
                assert p['command']['max_deg']<=25.000001
                if 'stop' not in p:assert p['lower']>0
def task_request(spec,tag,name,x,idx,w):
    item=spec['methods'][tag]
    k=stream(spec.get('stream',44129),x['id'],idx)
    opt=dict(spec.get('options',{}))
    if isinstance(item,dict) and 'options' in item:
        item=item.copy();opt.update(item.pop('options'))
    return request(w,item,k,**opt)
def run(name,spec,workers=6):
    where,lock=verify(spec['version'])
    entries=list(cases(spec));batch=Path('data')/safe(name)
    if not entries or not spec['methods']:raise RuntimeError('empty experiment')
    batch.mkdir(parents=True,exist_ok=True)
    guard=(batch/'run.lck').open('w')
    fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    resource()
    workers=max(1,min(workers,8,max(1,len(os.sched_getaffinity(0))-2)))
    cfg=encode(dict(spec,lock=lock,worlds=sha(encode(entries))))+b'\n'
    fixed(batch/'run.json',cfg)
    version=sha(cfg)
    log=(batch/'events.jsonl').open('a',buffering=1)
    todo=[];done=0;count=0;rows=[];started=time.monotonic()
    for n,x in entries:
        for tag in spec['methods']:
            p=path(name,n,x['id'],tag);ok=p.with_suffix('.ok')
            key=sha(encode([version,n,x['hash'],tag]))
            count+=x['n']
            if ok.exists():
                line=read(ok)
                if line['key']!=key or digest(p)!=line['hash']:raise RuntimeError('committed shard differs '+str(p))
                done+=x['n'];rows.append(line)
            else:todo.append((n,x,tag,p,ok,key))
    random.Random(7361).shuffle(todo)
    def info(event,**kw):
        rec=dict(utc=stamp(),event=event,**kw);log.write(encode(rec).decode()+'\n')
        return rec['utc']
    print('RUN',info('start',version=version,workers=workers,done=done,total=count),name,'workers',workers,'committed',done,'/',count,'lock',version,flush=True)
    local=threading.local()
    streams=[]
    def work(task):
        n,x,tag,p,ok,key=task
        if not hasattr(local,'sim'):
            local.sim=Pipe(spec.get('program','bin/sim'),cwd=where)
            streams.append(local.sim)
        f=read(fpath(n,x['id']))
        out=[]
        for i,w in enumerate(f['scenes']):
            req=task_request(spec,tag,n,x,i,w)
            o=local.sim(req)
            if spec.get('program','bin/sim')=='bin/sim':validate(o)
            out.append(o)
        dump(p,out)
        line=dict(key=key,hash=digest(p),n=len(out),id=x['id'],tag=tag,set=n,file=str(p))
        dump(ok,line);return line
    try:
        with cf.ThreadPoolExecutor(max_workers=workers) as pool:
            tasks=iter(todo);active={}
            def put():
                task=next(tasks,None)
                if task is not None:active[pool.submit(work,task)]=task
            for _ in range(workers):put()
            last=0.
            while active:
                for ft in cf.wait(active,return_when=cf.FIRST_COMPLETED)[0]:
                    task=active.pop(ft)
                    try:line=ft.result()
                    except Exception as e:
                        info('failed',file=str(task[3]),why=str(e));raise
                    rows.append(line);done+=line['n']
                    utc=info('commit',done=done,total=count,**line)
                    now=time.monotonic()
                    if now-last>45:
                        resource()
                        print('AT',utc,done,'/',count,'elapsed',round(now-started,1),'s',flush=True);last=now
                    put()
    finally:
        for worker in streams:worker.__exit__(None,None,None)
    if done!=count:raise RuntimeError('incomplete')
    rows.sort(key=lambda x:x['file'])
    fixed(batch/'index.json',encode(rows)+b'\n')
    print('DONE',info('complete',count=count,sha=digest(batch/'index.json')),name,done,'elapsed',round(time.monotonic()-started,2),'s',flush=True)
    guard.close();log.close()
def observations(name,check=False,select=None):
    folder=Path('data')/safe(name);cfg=read(folder/'run.json')
    for item in read(folder/'index.json'):
        n,identity,tag=item['set'],item['id'],item['tag']
        if select is not None and tag not in select:continue
        p=Path(item['file'])
        if check and digest(p)!=item['hash']:raise ValueError('invalid data hash '+str(p))
        values=read(p);group=read(fpath(n,identity))
        assert len(values)==item['n']==len(group['scenes'])
        for i,(scene,res) in enumerate(zip(group['scenes'],values)):
            if check and cfg.get('program','bin/sim')=='bin/sim':validate(res)
            yield dict(run=name,set=n,id=identity,type=group['type'],seed=group['seed'],idx=i,tag=tag,
                       n=scene.get('n',-1),width=scene.get('width',-1),file=str(p)),res
if __name__=='__main__':
    os.chdir(root);ap=argparse.ArgumentParser()
    ap.add_argument('spec');ap.add_argument('-j',type=int,default=6)
    arg=ap.parse_args();s=read(arg.spec)
    for name,spec in s.get('worlds',{}).items():scenes(name,spec)
    for name,spec in s.get('batches',{}).items():run(name,spec,arg.j)

