#!/usr/bin/python3
"""Replay complete and selected closed-loop groups without touching the study.
Use archived geometry, release executable, policies and original streams. Rebuild
every command and observation. Compare every logged field except CPU timers.
"""
from metrics import *
from progress import status
from pathlib import Path
import math,os,random
def untimed(x):
    if isinstance(x,dict):return {k:untimed(v) for k,v in x.items() if not k.endswith('_ms')}
    if isinstance(x,list):return [untimed(v) for v in x]
    return x
def ready():
    for p in sorted(Path('data').glob('*/run.json')):
        name=p.parent.name;z=read(p)
        if 'methods' not in z or z['version']=='HG00':continue
        if status(name).get('state')=='有汇总':yield name
def section(options,folder):
    run=safe(options.batch)
    if run not in set(ready()):raise ValueError('未完成、已作废或不属于标准闭环批次。请查看 --list')
    cfg,index=check_all(run)
    where,lock=verify(cfg['version'])
    assert cfg['lock']==lock
    exe=cfg.get('program','bin/sim')
    spec=read(Path('analysis',run,'summary.lock.json'))
    assert spec['index']==digest(Path('data',run,'index.json')) and spec['overall']==digest(Path('analysis',run,'overall.csv'))
    tags=options.methods or sorted(cfg['methods'])
    if set(tags)-set(cfg['methods']) or len(tags)!=len(set(tags)):raise ValueError('方法未知或重复，可用 '+' '.join(sorted(cfg['methods'])))
    regions=list(cases(cfg));assert sha(encode(regions))==cfg['worlds']
    sample=[];fams=collections.Counter()
    selected=set(options.ids or [])
    version=digest(Path('data',run,'run.json'))
    for n,p in regions:
        group=read(fpath(n,p['id']))
        assert [sha(encode(w['geom'])) for w in group['scenes']]==p['geometry']
        fam=n,group['type']
        if selected and p['id'] not in selected:continue
        if not selected and not options.all and fams[fam]>=options.take:continue
        fams[fam]+=1
        variants=tuple(options.variants if options.variants is not None else range(p['n']))
        if not variants or len(variants)!=len(set(variants)) or min(variants)<0 or max(variants)>=p['n']:
            raise ValueError('变体号从 0 起且不可重复，'+p['id']+' 共 %d 个变体'%p['n'])
        sample.append((n,p,variants))
    if selected and {p['id'] for _,p,_ in sample}!=selected:raise ValueError('缺少指定母场景。请查看 --describe')
    assert sample
    table={(r['set'],r['id'],r['tag']):r for r in index}
    calls=[]
    for n,p,variants in sample:
        for t in tags:
            r=table[n,p['id'],t]
            assert path(run,n,p['id'],t)==Path(r['file']) and r['key']==sha(encode([version,n,p['hash'],t]))
            calls.append((r,variants))
    full=len(sample)==len(regions) and all(r['n']==len(k) for r,k in calls)
    expected=sum(len(k) for r,k in calls)
    inputs=dict(batch=run,release=cfg['version'],lock=lock,geometry=cfg['worlds'],program=exe,
       source_sha=version,index=spec['index'],overall=spec['overall'],code={f:digest(f) for f in
       ['scripts/repeat_run.py','scripts/batch.py','scripts/metrics.py','scripts/common.py']},
       methods=tags,groups=[dict(dataset=n,id=f['id'],which=list(u)) for n,f,u in sample],all_cells=full,total=expected)
    key=sha(encode(inputs))
    out=Path('review/repeat',folder,run+'-'+key[:18]);print(stamp(),out,flush=True)
    if options.check and not (out/'complete.json').is_file():raise FileNotFoundError('没有匹配的完整重算目录')
    out.mkdir(parents=True,exist_ok=True)
    handle=(out/'guard.lck').open('a')
    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
    def immutable(p,raw):
        if options.check:assert p.read_bytes()==raw,p
        else:fixed(p,raw)
    immutable(out/'inputs.json',encode(inputs)+b'\n')
    random.Random(111303).shuffle(calls)
    local=threading.local();sims=[]
    def execute(item):
        r,v=item;n=r['set'];label=r['id'];t=r['tag'];name=r['file']
        assert digest(name)==r['hash'] and read(Path(name).with_suffix('.ok'))==r
        w=read(fpath(n,label))
        seed=sha(encode([key,r,v]))
        trial=out/'replay'/n/label/(t+'.json.gz')
        stampf=trial.with_suffix('.ok')
        cached=stampf.is_file()
        if not cached:
            assert not options.check
            if not hasattr(local,'sim'):
                local.sim=Pipe(exe,cwd=where);sims.append(local.sim)
            fresh=[]
            for j in v:
                q=task_request(cfg,t,n,r,j,w['scenes'][j])
                assert set(q['scene'])=={'geom'}
                o=local.sim(q)
                assert o['stream']==q['stream']
                fresh.append(o)
            dump(trial,fresh)
        replay=read(trial);source=read(name)
        assert len(source)==r['n'] and len(replay)==len(v)
        logs=[]
        for j,x in zip(v,replay):
            a=source[j];validate(x);validate(a)
            canonical=sha(encode(untimed(x)))
            old=sha(encode(untimed(a)))
            if old!=canonical:
                raise RuntimeError('%s %s %s %d 轨迹不一致 %s %s'%(run,label,t,j,old,canonical))
            s=x['summary'];state=s['status'];contact=int(state=='contact')
            logs.append(dict(batch=run,tag=t,partition=n,family=w['type'],id=label,idx=j,stream=x['stream'],status=state,
                  success=int(state=='success'),contact=contact,risk=int(state in ('contact','uncertified')),
                  y=s['y'],first=s['roi_init'],final=s['roi_after'],denom=s['roi_total'],gain=(s['roi_after']-s['roi_init'])/s['roi_total'],
                  frames=s['frames'],q_motion=s['q_motion'],sum_abs_spool=s['sum_abs_spool'],
                  original_ms=a['summary']['decision_ms'],replay_ms=s['decision_ms'],source=name,source_sha=r['hash'],
                  replay=trial.as_posix(),trajectory_sha=canonical))
        marker=dict(file=trial.as_posix(),hash=digest(trial),key=seed,n=len(logs))
        immutable(stampf,encode(marker)+b'\n')
        return marker,logs,cached
    def csv_write(path,vals):
        if options.check:assert list(get_csv(path))==[{k:str(v) for k,v in r.items()} for r in vals]
        else:save_csv(path,vals)
    markers=[];records=[];reused=0;last=0
    log=None if options.check else (out/'events.jsonl').open('a',buffering=1)
    try:
        with cf.ThreadPoolExecutor(max_workers=max(1,min(options.jobs,6))) as pool:
            for check,part,already in pool.map(execute,calls):
                markers.append(check);records.extend(part)
                if already:reused+=len(part)
                elif log:log.write(encode(dict(time=stamp(),**check)).decode()+'\n')
                if time.monotonic()-last>=60:
                    print(stamp(),run,len(records),'/',expected,flush=True);resource();last=time.monotonic()
    finally:
        if log:log.close()
        for machine in sims:machine.__exit__(None,None,None)
    assert len(records)==expected
    immutable(out/'index.json',encode(sorted(markers,key=lambda r:r['file']))+b'\n')
    records.sort(key=lambda x:(x['tag'],x['partition'],x['id'],x['idx']))
    csv_write(out/'episodes.csv.gz',records)
    control={r['tag']:r for r in get_csv(Path('analysis',run,'overall.csv'))}
    by=collections.defaultdict(list)
    for v in records:by[v['tag']].append(v)
    assert set(by)==set(tags)
    results=[];master=None
    for method in tags:
        z=by[method]
        u=[(r['partition'],r['id'],r['idx'],r['stream']) for r in z]
        if master is None:master=u
        assert master==u and len(set(u))==len(u)
        row=dict(tag=method,episodes=len(z))
        row.update({k:sum(x[k] for x in z) for k in ['success','contact','risk']})
        row.update({k:math.fsum(x[k] for x in z)/len(z) for k in ['gain','y','frames','q_motion','sum_abs_spool','original_ms','replay_ms']})
        results.append(row)
        if full:
            orig=control[method]
            assert int(orig['successes'])==row['success'] and int(orig['episodes'])==row['episodes']
            assert int(orig['fail_contact'])==row['contact'] and row['risk']==row['contact']+int(orig['fail_uncertified'])
            for k in ['gain','y','q_motion','sum_abs_spool']:
                assert abs(float(orig[k])-row[k])<1.e-8,(method,k)
        print(method,'抵达',row['success'],'/',row['episodes'],'风险',row['risk'],'新增 %.3f%%'%(100*row['gain']))
    csv_write(out/'summary.csv',results)
    immutable(out/'complete.json',encode(dict(n=expected,request=key,files={k:digest(out/k) for k in
               ['inputs.json','index.json','episodes.csv.gz','summary.csv']}))+b'\n')
    print('PASS',stamp(),run,expected,'replayed,',reused,'from identical checkpoints',
          'all cells and official totals' if full else 'subset only',flush=True)
def main():
    os.chdir(root)
    p=argparse.ArgumentParser(description='用归档控制器与几何重算闭环，核对计时外全部日志。输出仅写 review/repeat。')
    p.add_argument('batch',nargs='?');p.add_argument('--list',action='store_true',help='仅列出已完成且未作废的标准批次')
    p.add_argument('--describe',action='store_true',help='列出所选批次的方法、母场景和变体数')
    p.add_argument('-j','--jobs',type=int,choices=range(1,7),default=2)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--take',type=int,default=1,help='每个分区每族前若干母场景，默认 1')
    g.add_argument('--all',action='store_true',help='全部母场景，默认方法和变体全选')
    g.add_argument('--ids',nargs='+',help='指定完整母场景标识，可多选')
    p.add_argument('--methods',nargs='+',help='只复算指定的算法，可多选')
    p.add_argument('--variants',type=int,nargs='+',help='只复算指定的变体，从零起')
    p.add_argument('--label',default='default',help='独立运行名，同名同输入可续跑')
    p.add_argument('--check',action='store_true',help='只读重核给定输入已有的完整结果')
    a=p.parse_args()
    if not __debug__:p.error('需要启用断言')
    if a.list:
        for b in ready():
            z=status(b);print('%-26s %-8s %3d %8d'%(b,z['version'],z['nmethods'],z['total']))
    elif not a.batch:p.error('请选择批次或使用 --list')
    elif a.describe:
        if a.batch not in set(ready()):p.error('只能查看有效且已完成的标准闭环批次')
        cfg=read(Path('data',a.batch,'run.json'))
        print('批次',a.batch,'版本',cfg['version'],'方法',' '.join(sorted(cfg['methods'])))
        for group,r in cases(cfg):print(group,r['id'],'0 …',r['n']-1)
    else:
        if a.take<1:p.error('--take 应为正数')
        section(a,safe(a.label))
if __name__=='__main__':main()

