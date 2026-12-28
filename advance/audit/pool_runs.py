#!/usr/bin/python3
"""Cross-release identity check for the existing independent full width CUR01 cohorts.
One receipt per mother and controller. No changes to any trial, controller or task.
"""
import sys,time,threading,random,collections,os,copy,fcntl,math
import concurrent.futures as cf
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
from reproduce import strip
SET=['curve_test','workarc_test','curve_cross','curve_room','curve_area','curve_plane','curve_fov']
BASE=Path('analysis/pool');TEMP=Path('review/same_law')
METHODS='R2 TBSc Contour VisualWork Q8 Dual R4 Masked'.split()
CROSS=[('R2',k) for k in METHODS[1:]]+[('R4','Masked')]
def simplify(v):
    p=copy.deepcopy(v);a=p.get('options',{}).get('override',{})
    if 'sensor' in a:
        actual=read('config/arm.json')['sensor']
        for k,s in a['sensor'].items():assert s==actual[k]
        del a['sensor']
    return p
def registry():
    plan={k:read(Path('data',k,'run.json')) for k in SET}
    repeated=collections.defaultdict(lambda:collections.defaultdict(list))
    for name,v in plan.items():
        for tag,p in v['methods'].items():
            if name=='curve_fov' and not tag.startswith('W64__'):continue
            repeated[sha(encode(simplify(p)))][name].append(tag)
    repeated={k:v for k,v in repeated.items() if len(v)>1}
    hits={}
    for key,tags in repeated.items():
        u=[t for t in METHODS if any(t in vals for vals in tags.values())]
        assert len(u)==1,(key,tags)
        law=u[0];assert law not in hits
        hits[law]={}
        for name,values in tags.items():
            options=[v for v in [law,'W64__'+law,'Active' if law=='R2' else ''] if v in values]
            assert len(options)==1,(name,law)
            hits[law][name]=dict(tag=options[0],aliases=','.join(q for q in values if q!=options[0]),hash=key)
    assert set(hits)==set(METHODS) and set(hits['R2'])==set(SET)
    return plan,hits
def lockcheck():
    for line in Path('manifests/pool-plan.lock').read_text().splitlines():
        s,p=line.split('  ',1);assert digest(p)==s,(p,'drift')
def inspect():
    lockcheck()
    plan,hits=registry()
    values=[];all1=[];ids=set();seen=set();seeds=set()
    for name,v in plan.items():
        assert v['set']==name
        count=0
        for k,r in cases(v):
            i=r['id'];seed=int(i.split('_')[-1])
            assert i not in ids and seed not in seeds
            ids.add(i);seeds.add(seed)
            assert len(r['geometry'])==r['n']==6
            for j,h in enumerate(r['geometry']):
                assert h not in seen
                seen.add(h)
                all1.append(dict(batch=name,id=i,seed=seed,idx=j,hash=h,file=fpath(k,i)))
            count+=1
        assert count==(320 if name=='curve_fov' else 400)
        for tag in METHODS:
            if name not in hits[tag]:continue
            values.append(dict(batch=name,version=v['version'],law=tag,**hits[tag][name],mothers=count,
                        cases=count*6,program=v['program'],baseline=intrinsic(tag)[0]))
    assert len(seen)==16320 and len(ids)==2720
    save_csv(BASE/'registry.csv',values);save_csv(BASE/'geometry.csv.gz',all1)
    print('PASS',stamp(),'registered',len(ids),'mothers',len(seen),'variants',len(values),'entries',sum(x['cases'] for x in values),'runs')
def intrinsic(tag):
    if tag=='VisualWork':return 'WAC01','workarc/sim'
    return 'CUR03','look/sim'
def diff(a,b,p=''):
    if a==b:return
    if isinstance(a,dict) and isinstance(b,dict):
        for k in sorted(set(a)|set(b)):
            if k in a and k in b:yield from diff(a[k],b[k],p+'/'+k)
            else:yield p+'/'+k
    elif isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
        for q,v in zip(a,b):yield from diff(q,v,p+'/*')
    else:yield p
def physical(x):
    keys1='status success frames feed roi_init roi_after roi_total actions q_motion sum_abs_spool max_deg max_spool y max_y first_roi cam_motion tip_motion'.split()
    return dict(stream=x['stream'],summary={k:x['summary'][k] for k in keys1},steps=[{
        **{k:y.get(k) for k in ('state','seen','new','points','observation','dy')},
        'commands':[e['command'] for e in y.get('execution',[]) or []]} for y in x['steps']])
def checked_source(name):
    lockcheck()
    plan,reg=registry();cfg=plan[name]
    assert Path('analysis/results',name,'trace.json').is_file(),(name,'waiting for normal summary')
    checked(name)
    info,idx=check_all(name)
    assert info==cfg
    acts={v[name]['tag']:law for law,v in reg.items() if name in v}
    take=[a for a in idx if a['tag'] in acts]
    assert len(take)==(320 if name=='curve_fov' else 400)*len(acts)
    return cfg,acts,take
def validate_previous(i,tag,x):
    p=Path('review/curve_replay/curve_test/trials',i,tag+'.json.gz')
    h=digest(p);s=read(p);assert read(p.with_suffix('.ok'))['sha']==h and s['hash']==sha(encode(s['parts']))
    assert len(s['parts'])==6
    for j,r in enumerate(s['parts']):
        assert r['expected']==r['replay'] and r['idx']==j and r['source_sha']==x['hash'] and tag==r['tag']
    return s['parts']
def validate_batch(name,workers,smoke=False,readonly=False):
    cfg,acts,take=checked_source(name)
    versions={t:verify(t) for t in {intrinsic(t)[0] for t in acts.values()}}
    dir0=TEMP/name;dir0.mkdir(parents=True,exist_ok=True)
    guard=(dir0/'guard.lock').open('w');fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    program={t:(root/'archive'/t) for t in versions}
    key=sha(encode([digest(__file__),digest('scripts/batch.py'),digest('audit/reproduce.py'),digest('manifests/pool-plan.lock'),cfg,acts,
        {k:v[1] for k,v in versions.items()}]))
    local=threading.local();machines=[]
    if smoke:
        sm={}
        for a in take:sm.setdefault(a['tag'],a)
        take=list(sm.values())
    def part(x):
        label=x['tag'];tag=acts[label];v,exe=intrinsic(tag)
        i=x['id'];g=fpath(cfg['set'],i)
        lock=sha(encode([key,x,digest(g)]));chk=dir0/i/(tag+'.json.gz')
        assert digest(x['file'])==x['hash']
        if not chk.exists() or smoke:
            if readonly:raise ValueError(str(chk))
            use_old=name=='curve_test' and not smoke
            if use_old:done=validate_previous(i,label,x)
            else:
                if not hasattr(local,v):
                    ctl=Pipe(exe,cwd=program[v]);setattr(local,v,ctl);machines.append(ctl)
                ctl=getattr(local,v)
            raw=read(x['file']);world=read(g)
            assert len(raw)==len(world['scenes'])==6
            out=[]
            for j,(a,w) in enumerate(zip(raw,world['scenes'])):
                validate(a)
                z=strip(a);first=sha(encode(z))
                if use_old:
                    assert done[j]['replay']==first
                    u=z
                else:
                    b=ctl(task_request(cfg,label,cfg['set'],x,j,w));validate(b)
                    u=strip(b)
                h=sha(encode(u));fields=sorted(set(diff(z,u))) if first!=h else []
                same=physical(z)==physical(u)
                s=a['summary']
                assert a['stream']==stream(cfg.get('stream',44129),i,j)
                row=dict(batch=name,id=i,idx=j,tag=tag,logged=label,family=world['type'],n=w['n'],width=w['width'],
                   seed=world['seed'],rng=a['stream'],file=x['file'],sha=x['hash'],from_previous=int(use_old),
                   version=v,actual=first,canonical=h,same=int(same),full=int(first==h),diff=' '.join(fields),status=s['status'],
                   success=int(s['success']),risk=int(s['status'] in ('contact','uncertified')),contact=int(s['status']=='contact'),
                   gain=(s['roi_after']-s['roi_init'])/s['roi_total'],q=s['q_motion'],wire=s['sum_abs_spool'],y=s['y'],frames=s['frames'])
                out.append(row)
                if smoke:break
            if smoke:return out
            dump(chk,dict(key=lock,rows=out,result=sha(encode(out))))
        cur=read(chk)
        assert lock==cur['key'] and cur['result']==sha(encode(cur['rows'])) and len(cur['rows'])==6
        return cur['rows']
    random.Random(552653).shuffle(take);started=time.monotonic();last=started;rows=[]
    print('START',stamp(),name,len(take),'shards',len(acts),'controllers',workers,'workers',flush=True)
    try:
        with cf.ThreadPoolExecutor(max_workers=workers) as pool:
            for q in pool.map(part,take):
                rows.extend(q)
                if time.monotonic()-last>50:
                    last=time.monotonic();print(stamp(),name,len(rows),'/',6*len(take),flush=True);resource()
    finally:
        for u in machines:u.__exit__(None,None,None)
    mismatch=[v for v in rows if not v['full']]
    if mismatch:print('AUDIT',name,collections.Counter(t['diff'] for t in mismatch).most_common(3))
    if not smoke:
        rows.sort(key=lambda v:(v['id'],v['idx'],v['tag']))
        if not readonly:save_csv(BASE/(name+'.csv.gz'),rows)
        else:
            rerun=dir0/'recomputed.csv.gz'
            save_csv(rerun,rows)
            assert list(get_csv(rerun))==list(get_csv(BASE/(name+'.csv.gz')))
    assert all(x['same'] for x in rows),(name,'physical discrepancy',len(mismatch))
    print('PASS',stamp(),name,len(rows),'trials',len(mismatch),'metadata differences','in',round(time.monotonic()-started,1),'s',flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='registry':inspect()
    else:
        for k in sys.argv[3:]:
            assert k in SET and 1<=int(sys.argv[2])<=5
            validate_batch(k,int(sys.argv[2]),sys.argv[1]=='smoke',sys.argv[1]=='check')

