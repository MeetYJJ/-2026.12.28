#!/usr/bin/python3
"""Source-to-paper replay for selected CUR03 sets. Stores independent
per-episode rows, checks all non-clock fields and recomputes primary inference."""
import argparse,sys,fcntl,time,random,threading,math,collections
from pathlib import Path
import concurrent.futures as cf
import numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/s) for s in ('curve','scripts')]
import base
from metrics import *
from inference import checked
from reproduce import strip
build=root/'review/curve_build'
def terms(name,tiny):
    for s in ('look','look-plan','curve-base','scenes-curve_'+('dev' if name=='curve_look_dev' else name[6:])):
        base.verify_lock(s)
    if name in ('curve_test','curve_transfer'):
        for s in ('look-validation','curve-final','curve-held'):base.verify_lock(s)
    st=checked(name)
    cfg,idx=check_all(name)
    assert cfg['version']=='CUR03' and cfg['program']=='look/sim'
    spec=read('config/'+name+'.json')['batches'][name]
    assert all(spec[k]==cfg[k] for k in spec)
    if name in ('curve_test','curve_transfer'):
        assert cfg['methods']==read('analysis/curve_val/selection.json')['methods']
    world=read('curve/early.json')['worlds'][cfg['set']]
    map0={v['type']+'_'+str(v['seed']):v for v in expand(world)}
    families={x['id']:x for x in keys(cfg['set'])}
    assert sorted(map0)==sorted(families)
    if tiny:
        subset={next(i for i in sorted(map0) if map0[i]['type']==k) for k in sorted(set(d['type'] for d in map0.values()))}
        map0={i:map0[i] for i in subset}
        idx=[v for v in idx if v['id'] in subset]
    genname='transfer' if name=='curve_transfer' else 'generator'
    lock=dict(sources=digest('archive/CUR03/code.lock'),scenes=digest('data/scenes/'+cfg['set']+'/worlds.json'),
              world_spec=sha(encode(world)),table=st['overall'],index=st['index'],program=digest(build/'sim'),
              generator=digest(build/genname),instructions=digest('config/'+name+'.json'),
              analysis=digest('audit/recheck_curve.py'),tiny=tiny,n=sum(k['n'] for k in idx))
    return cfg,idx,genname,lock,families,map0
def build_trials(name,out,j,tiny=False,check=False):
    cfg,idx,genname,lock,families,map0=terms(name,tiny)
    folder=out/(name+('_demo' if tiny else ''))
    folder.mkdir(parents=True,exist_ok=True)
    held=(folder/'guard.lck').open('w')
    fcntl.flock(held,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if check:assert (folder/'count.json').is_file()
    fixed(folder/'inputs.json',encode(lock)+b'\n')
    print(stamp(),'REPLAY',name,len(map0),'geometries',lock['n'],'episodes',flush=True)
    where=verify('CUR03')[0]
    with Pipe(build/genname,cwd=where) as gen:
        for i,req in sorted(map0.items()):
            f=folder/'worlds'/(i+'.json.gz')
            if not f.is_file():
                assert not check;dump(f,gen(req))
            z=read(f)
            assert z==read(fpath(cfg['set'],i))
            assert families[i]['geometry']==[sha(encode(w['geom'])) for w in z['scenes']]
    print(stamp(),'PASS',name,'procedural geometry, witnesses, clearances, and input groups',flush=True)
    local=threading.local();machines=[]
    def execute(x):
        i=x['id'];k=x['tag'];key=sha(encode([lock,x]))
        f=folder/'trials'/i/(k+'.json.gz')
        assert digest(x['file'])==x['hash']
        if not f.exists():
            assert not check
            if not hasattr(local,'sim'):
                local.sim=Pipe(build/'sim',cwd=where);machines.append(local.sim)
            sims=read(x['file']);g=read(folder/'worlds'/(i+'.json.gz'));ledger=[]
            assert len(sims)==len(g['scenes'])==x['n']
            for t,(a,w) in enumerate(zip(sims,g['scenes'])):
                y=local.sim(task_request(cfg,k,cfg['set'],x,t,w))
                validate(y)
                left=sha(encode(strip(a)));right=sha(encode(strip(y)))
                assert left==right,(name,k,i,t,'trajectory mismatch',left,right)
                s=y['summary']
                ledger.append(dict(tag=k,id=i,idx=t,stream=y['stream'],family=g['type'],status=s['status'],success=s['success'],
                  risk=int(s['status'] in ('contact','uncertified')),roi0=s['roi_init'],final=s['roi_after'],den=s['roi_total'],
                  gain=(s['roi_after']-s['roi_init'])/s['roi_total'],y=s['y'],q=s['q_motion'],wire=s['sum_abs_spool'],
                  decisions=sum('plan' in r for r in y['steps']),frames=s['frames'],new_decision=s['decision_ms'],
                  old_decision=a['summary']['decision_ms'],source_file=x['file'],source_sha=x['hash'],expected=left,replay=right))
            dump(f,dict(lock=key,parts=ledger,hash=sha(encode(ledger))))
        z=read(f);a=z['parts']
        assert z['lock']==key and z['hash']==sha(encode(a)) and len(a)==x['n']
        assert all(q['expected']==q['replay'] and q['source_sha']==x['hash'] and q['id']==i and q['idx']==k0 and q['tag']==k for k0,q in enumerate(a))
        pointer=dict(file=f.as_posix(),sha=digest(f),n=len(a))
        if check:assert f.with_suffix('.ok').is_file()
        fixed(f.with_suffix('.ok'),encode(pointer)+b'\n')
        return pointer,a
    random.Random(92432).shuffle(idx)
    done=0;last=0;rows=[];res=[]
    try:
        with cf.ThreadPoolExecutor(max_workers=min(6,max(1,j))) as pool,(folder/'events.jsonl').open('a',buffering=1) as log:
            for p,part in pool.map(execute,idx):
                rows.extend(part);res.append(p);done+=len(part)
                if not check:log.write(encode(dict(time=stamp(),done=done,**p)).decode()+'\n')
                if time.monotonic()-last>60:
                    print(stamp(),name,done,'/',lock['n'],flush=True);resource();last=time.monotonic()
    finally:
        for x in machines:x.__exit__(None,None,None)
    assert done==lock['n']
    fixed(folder/'index.json',encode(sorted(res,key=lambda r:r['file']))+b'\n')
    rows.sort(key=lambda z:(z['tag'],z['family'],z['id'],z['idx']))
    save_csv(folder/'episodes.csv.gz',rows)
    verify_table(name,folder,rows,tiny)
    fixed(folder/'count.json',encode(dict(n=done,geometry=len(map0),index=digest(folder/'index.json'),
                  inputs=digest(folder/'inputs.json'),table=digest(folder/'recomputed_table.csv')))+b'\n')
    print('PASS',stamp(),name,done,'complete repeated trajectories and cell checks',flush=True)


def verify_table(name,folder,rows,tiny):
    book=collections.defaultdict(list)
    for v in rows:book[v['tag']].append(v)
    allrows={x['tag']:x for x in get_csv('analysis/'+name+'/overall.csv')}
    assert set(book)==set(allrows)
    sums=[];first=None
    for k,items in book.items():
        if first is None:first=[(z['id'],z['idx'],z['stream']) for z in items]
        assert first==[(z['id'],z['idx'],z['stream']) for z in items]
        n=len(items);r=allrows[k]
        count=lambda key:sum(z[key] for z in items)
        mean=lambda key:math.fsum(z[key] for z in items)/n
        rec=dict(tag=k,episodes=n,successes=count('success'),risks=count('risk'),success=mean('success'),risk=mean('risk'),
          gain=mean('gain'),y=mean('y'),q_motion=mean('q'),sum_abs_spool=mean('wire'),
          time_mean_decision=count('old_decision')/count('decisions'),repeat_mean_decision=count('new_decision')/count('decisions'))
        if not tiny:
            for key,x in rec.items():
                if key in ('tag','repeat_mean_decision'):continue
                if key=='risks':
                    assert int(r['fail_contact'])+int(r['fail_uncertified'])==x
                else:assert abs(float(r[key])-x)<1.e-8,(name,k,key,r[key],x)
            for status,num in collections.Counter(t['status'] for t in items).items():
                assert int(r['successes' if status=='success' else 'fail_'+status])==num
        sums.append(rec)
    save_csv(folder/'recomputed_table.csv',sums)
    if tiny or name!='curve_test':return
    assert len(first)==2400 and len({x[0] for x in first})==400
    assert all(len(set(t[0] for t in first[j:j+6]))==1 for j in range(0,len(first),6))
    z=read('analysis/curve_val/selection.json');pairs=list(map(tuple,z['primary']))
    assert len(pairs) in (6,7)
    orig={(x['ref'],x['other']):x for x in get_csv('analysis/results/curve_test/effects.csv') if x['confirmatory']=='1'}
    assert set(pairs)==set(orig)
    index={k:np.array([[t['success'],t['risk']] for t in v],dtype=int).reshape(400,6,2) for k,v in book.items()}
    d=np.stack([index[i]-index[j] for i,j in pairs],axis=-1)
    tot=d.sum(axis=1)
    gen=np.random.RandomState(733108)
    weight=np.column_stack([gen.multinomial(200,np.ones(200)/200,20000) for k in range(2)]).astype(float)
    a=np.percentile(weight@tot[:,0]/2400,[2.5,97.5],axis=0)
    u=np.percentile(weight@tot[:,1]/2400,95,axis=0)
    rng=np.random.RandomState(941703)
    signs=rng.randint(2,size=(100000,400),dtype=np.int8)*2.-1.
    x=tot[:,0]
    prob=(1+(np.abs(signs@x)>=abs(x.sum(axis=0))).sum(axis=0))/100001.
    order=np.argsort(prob);adj=np.ones_like(prob)
    adj[order]=np.minimum(1.,np.maximum.accumulate(prob[order]*np.arange(len(prob),0,-1)))
    estimates=[]
    for idx,(i,j) in enumerate(pairs):
        upper=float(u[idx])
        if not (d[:,:,1,idx]>0).any():upper=max(upper,1-.05**(1/400))
        ok=int(100*x[:,idx].sum()>=3*2400 and a[0,idx]>0 and adj[idx]<.05 and upper<=.01+1e-12)
        checked_stats=dict(success_d=x[:,idx].sum()/2400,success_lo=a[0,idx],success_hi=a[1,idx],
             risk_d=tot[:,1,idx].sum()/2400,risk_upper95=upper,p_sign=prob[idx],p_holm=adj[idx],passes=ok)
        for key,v in checked_stats.items():
            assert abs(float(orig[i,j][key])-v)<1.e-10,(i,j,key,orig[i,j][key],v)
        estimates.append(dict(ref=i,other=j,**checked_stats))
    save_csv(folder/'recomputed_effects.csv',estimates)
    print('PASS',stamp(),len(pairs),'success, risk constraints, bootstrap, permutation and Holm decisions',flush=True)
if __name__=='__main__':
    os.chdir(root)
    parser=argparse.ArgumentParser()
    parser.add_argument('run',choices=['curve_look_dev','curve_val','curve_test','curve_transfer'])
    parser.add_argument('-j',type=int,default=2)
    parser.add_argument('--out',type=Path,default=Path('review/curve_replay'))
    parser.add_argument('--tiny',action='store_true')
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    build_trials(args.run,args.out,args.j,args.tiny,args.check)

