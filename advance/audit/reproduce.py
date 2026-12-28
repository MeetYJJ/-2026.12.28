#!/usr/bin/python3
"""From V1 input parameters and seeds to a second simulation and the thesis cells."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
def strip(x):
    if isinstance(x,dict):return {k:strip(v) for k,v in x.items() if not k.endswith('_ms')}
    if isinstance(x,list):return [strip(t) for t in x]
    return x
def build(name,mode,j,folder):
    assert name in ('val','confirm','comparison')
    cfg,idx=check_all(name)
    spec=read('config/'+name+'.json')['batches'][name]
    for k,v in spec.items():assert cfg[k]==v
    maps=read('config/'+('val' if name=='val' else 'geometry')+'.json')['worlds'][cfg['set']]
    where=verify('F01')[0]
    versions={'source':digest('archive/F01/code.lock'),'worlds':digest('data/scenes/'+cfg['set']+'/worlds.json'),
              'plans':digest('data/'+name+'/run.json'),'index':digest('data/'+name+'/index.json')}
    folder=Path(folder)/name
    for exe in ('sim','generate'):
        path0=Path('review/build')/exe
        versions[exe]=digest(path0)
    group=[t for k,t in cases(cfg)]
    jobs=dict(zip((x['id'] for x in group),expand(maps)))
    assert len(jobs)==len(group)
    if mode=='small':
        tiny=[next(x for x in group if x['id'].startswith(p)) for p in ['duct_','matrix_']]
        group=tiny
    keys0={x['id'] for x in group}
    pick=[k for k in idx if k['id'] in keys0]
    if mode=='core':
        take=set([selected()]+prespecified+['TBSc','R4','Masked','R3','P0','P3'])
        pick=[x for x in pick if x['tag'] in take]
    if mode=='small':pick=[x for x in pick if x['tag'] in ['R2','H0','TBSc','Contour','R4']]
    assert pick
    folder.mkdir(parents=True,exist_ok=True)
    lockfile=(folder/'guard.lck').open('w');fcntl.flock(lockfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    plan=dict(versions=versions,mode=mode,tags=sorted({t['tag'] for t in pick}),count=sum(int(x['n']) for x in pick))
    fixed(folder/'inputs.json',encode(plan)+b'\n')
    print('REPLAY',stamp(),name,plan['tags'],plan['count'],flush=True)
    calcs=folder/'worlds'
    with Pipe(root/'review/build/generate',cwd=where) as gen:
        for z in group:
            p=calcs/(z['id']+'.json.gz')
            if not p.exists():dump(p,gen(jobs[z['id']]))
            assert read(p)==read(fpath(cfg['set'],z['id']))
            assert z['geometry']==[sha(encode(w['geom'])) for w in read(p)['scenes']]
    print('PASS world synthesis',len(group),'whole families',flush=True)
    local=threading.local();live=[]
    random.Random(60985).shuffle(pick)
    def work(x):
        tag=x['tag'];ident=x['id'];value=sha(encode([x,versions]))
        orig=Path(x['file']);dest=folder/'parts'/ident/(tag+'.json.gz')
        if digest(orig)!=x['hash']:raise RuntimeError('official raw shard changed')
        if dest.exists():
            a=read(dest)
            assert a['input']==value and a['source']==x['hash'] and a['n']==x['n']
            assert digest(dest)==read(dest.with_suffix('.ok'))['hash'] if dest.with_suffix('.ok').exists() else True
        else:
            if not hasattr(local,'sim'):
                local.sim=Pipe(root/'review/build/sim',cwd=where);live.append(local.sim)
            source=read(orig);world=read(calcs/(ident+'.json.gz'))
            trials=[]
            for i,(w,ref) in enumerate(zip(world['scenes'],source)):
                a=task_request(cfg,tag,cfg['set'],x,i,w);o=local.sim(a)
                validate(o)
                h=sha(encode(strip(o)));want=sha(encode(strip(ref)))
                if h!=want:raise AssertionError((name,tag,ident,i,'trajectory drift',h,want))
                s=o['summary'];r=ref['summary']
                trial=dict(tag=tag,id=ident,index=i,family=world['type'],stream=o['stream'],
                           success=s['success'],status=s['status'],risk=int(s['status'] in ('contact','uncertified')),
                           roi0=s['roi_init'],roi=s['roi_after'],den=s['roi_total'],y=s['y'],
                           gain=(s['roi_after']-s['roi_init'])/s['roi_total'],q=s['q_motion'],frames=s['frames'],
                           decisions=sum('plan' in x for x in o['steps']),decision_ms=s['decision_ms'],fusion_ms=s['fusion_ms'],
                           old_decision=r['decision_ms'],old_fusion=r['fusion_ms'],equivalent_hash=h,
                           expected_hash=want,file=x['file'],file_sha=x['hash'])
                trials.append(trial)
            assert len(trials)==x['n']
            dump(dest,dict(input=value,source=x['hash'],n=len(trials),rows=trials))
        stampval=dict(file=str(dest),hash=digest(dest),n=x['n'])
        fixed(dest.with_suffix('.ok'),encode(stampval)+b'\n')
        return stampval
    result=[];last=0;done=0
    with open(folder/'events.jsonl','a',buffering=1) as log:
        try:
            with cf.ThreadPoolExecutor(max_workers=min(7,max(1,j))) as pool:
                for a in pool.map(work,pick):
                    result.append(a);done+=a['n']
                    log.write(encode(dict(time=stamp(),done=done,**a)).decode()+'\n')
                    if time.monotonic()-last>60:print(stamp(),name,done,flush=True);last=time.monotonic();resource()
        finally:
            for proc in live:proc.__exit__(None,None,None)
    result.sort(key=lambda x:x['file'])
    fixed(folder/'index.json',encode(result)+b'\n')
    check(folder,name,mode)
def check(folder,name,mode):
    folder=Path(folder);z=read(folder/'inputs.json')
    items=read(folder/'index.json')
    out=collections.defaultdict(list)
    for v in items:
        assert digest(v['file'])==v['hash']
        r=read(v['file'])['rows']
        for t in r:
            assert t['expected_hash']==t['equivalent_hash']
            out[t['tag']].append(t)
    assert sum(map(len,out.values()))==z['count']
    assert len({len(v) for v in out.values()})==1 and sorted(out)==z['tags']
    origin={r['tag']:r for r in get_csv('analysis/'+name+'/overall.csv')}
    if mode!='small':
        for tag in out:
            table=sorted(out[tag],key=lambda k:(k['id'],k['index']))
            out[tag]=table
            assert len(table)==int(origin[tag]['episodes'])
    save_csv(folder/'paired_rebuild.csv.gz',(x for k in sorted(out) for x in out[k]))
    result=[]
    for tag,items in sorted(out.items()):
        def total(field):return sum(c[field] for c in items)
        n=len(items)
        row=dict(tag=tag,n=n,successes=total('success'),risk=total('risk'),mean_y=total('y')/n,
                 delta_roi=total('gain')/n,decisions=total('decisions'),
                 source_step=total('old_decision')/max(total('decisions'),1),
                 source_online=(total('old_decision')+total('old_fusion'))/n,
                 rerun_step=total('decision_ms')/max(total('decisions'),1),
                 rerun_online=(total('decision_ms')+total('fusion_ms'))/n)
        result.append(row)
        if mode!='small':
            ref=origin[tag]
            assert int(ref['successes'])==row['successes']
            assert int(ref['fail_contact'])+int(ref['fail_uncertified'])==row['risk']
            assert abs(float(ref['time_mean_decision'])-row['source_step'])<1.e-8
            assert abs(float(ref['y'])-row['mean_y'])<1.e-8
            assert abs(float(ref['gain'])-row['delta_roi'])<1.e-10
    save_csv(folder/'recomputed_table.csv',result)
    if name=='confirm' and mode!='small':
        independent_success(folder,out)
    print('PASS',stamp(),folder,z['count'],'complete trajectory equivalences and table counts',flush=True)
def independent_success(folder,groups):
    # Recalculate the group differences without the Paired class.
    reference=selected()
    keys0=sorted(groups[reference],key=lambda r:(r['id'],r['index']))
    order=[(t['id'],t['index'],t['stream']) for t in keys0]
    assert len(order)==6400==len(set(order))
    assert all(len({t['id'] for t in keys0[j:j+16]})==1 for j in range(0,6400,16))
    assert len({t['id'] for t in keys0})==400
    effects={r['other']:r for r in get_csv('analysis/results/confirm/effects.csv')}
    tags=[k for k in prespecified if k!=reference]
    def values(method,field):
        t=sorted(groups[method],key=lambda r:(r['id'],r['index']))
        assert order==[(r['id'],r['index'],r['stream']) for r in t]
        return np.array([r[field] for r in t]).reshape(400,16)
    def diff(field):
        return np.stack([values(reference,field)-values(t,field) for t in tags],axis=-1)
    sr=diff('success');risk=diff('risk')
    x=sr.sum(axis=1)
    r=np.random.RandomState(733108);w=np.hstack([r.multinomial(200,np.full(200,.005),20000) for _ in range(2)])
    a=np.percentile((w@x.astype(float))/6400,[2.5,97.5],axis=0)
    upper=np.percentile(w@risk.sum(axis=1).astype(float)/6400,95,axis=0)
    gen=np.random.RandomState(941703)
    extreme=(np.abs((gen.randint(2,size=(100000,400),dtype=np.int8)*2.-1.)@x)>=abs(x.sum(0))).sum(axis=0)
    raw=(1+extreme)/100001
    rank=np.argsort(raw);adjusted=np.ones_like(raw)
    adjusted[rank]=np.minimum(1,np.maximum.accumulate(raw[rank]*np.arange(len(raw),0,-1)))
    table=[]
    for i,k in enumerate(tags):
        u=upper[i]
        if not (risk[:,:,i]>0).any():u=max(u,1-.05**(1/400))
        row=dict(success_d=x[:,i].sum()/6400,success_lo=a[0,i],success_hi=a[1,i],
             risk_d=risk[:,:,i].sum()/6400,risk_upper95=u,p_sign=raw[i],p_holm=adjusted[i],
             passes=int(x[:,i].sum()/6400>=.03 and a[0,i]>0 and adjusted[i]<.05 and u<=.01))
        for f,v in row.items():assert abs(float(effects[k][f])-v)<1.e-10,(k,f,v,effects[k][f])
        table.append(dict(ref=reference,other=k,**row))
    save_csv(folder/'recomputed_effects.csv',table)
    print('PASS recomputed all primary effects incl. p, Holm and risk limits')
if __name__=='__main__':
    os.chdir(root);a=argparse.ArgumentParser()
    a.add_argument('mode',choices=['small','core','all','check'])
    a.add_argument('--out',default='review/replay')
    a.add_argument('-j',type=int,default=6)
    args=a.parse_args()
    if args.mode=='check':
        for file in Path(args.out).glob('*/inputs.json'):
            name=file.parent.name;check(file.parent,name,read(file)['mode'])
    elif args.mode=='small':build('val','small',args.j,args.out)
    else:
        for key in ('confirm','comparison'):build(key,args.mode,args.j,args.out)

