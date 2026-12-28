#!/usr/bin/python3
"""Independent motion audit for the actuator sweeps and the later PCC adapters.
No reference to an online score. Reuse the unmodified audit/arc_guard and
select, per trial, the documented nominal limits of the rigid-body auditor.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
import sweep_build
import prove_arcs as arc
from inference import checked
programs={'variation':('F01','bin/sim'),'workarc_plain':('WAC01','workarc/sim'),'workarc_test':('WAC01','workarc/sim')}
def arm(setting):
    opt=setting.get('options',{}).get('override',{}) if isinstance(setting,dict) else {}
    a=opt.get('arm',{});t=opt.get('task',{})
    assert not set(a)-{'bend_deg','spool_mm','spool_move_mm'}
    assert not set(t)-{'cloud_spacing','bridges','map_margin','step_mm'}
    return dict(angle=a.get('bend_deg',25),movement=a.get('spool_move_mm',7),total=a.get('spool_mm',16),step=t.get('step_mm',22))
def compare():
    assert sweep_build.generate()==Path('audit/sweep.cpp').read_bytes()
    cfg,_=check_all('confirm')
    assert read('config/arm.json')==read('archive/F01/config/arm.json')
    n=0
    with Pipe('audit/guard') as standard,Pipe('audit/sweep') as advanced:
        for x in ['matrix_510000','duct_520000']:
            all0={k:read(path('confirm','test',x,k)) for k in cfg['methods']}
            for i,w in enumerate(family('test',x)['scenes']):
                trials=[arc.trial(v[i]) for v in all0.values()]
                a=standard(dict(geom=w['geom'],items=trials))
                b=advanced(dict(geom=w['geom'],items=[dict(t,arm=arm({})) for t in trials]))
                assert a==b,(x,i)
                n+=len(a)
    print('PASS',stamp(),n,'default variants including impact checks, identical results',flush=True)
def stats(name,d,rows,pcc):
    save_csv(d/'episodes.csv.gz',rows)
    save_csv(d/'exceptions.csv',[r for r in rows if r['unproved']])
    totals=[]
    limits=list(arm({}))
    for method in sorted({r['tag'] for r in rows}):
        group=[r for r in rows if r['tag']==method]
        out=dict(tag=method,n=len(group))
        if not pcc:
            for k in limits:
                a={r[k] for r in group}
                assert len(a)==1
                out['limit_'+k]=next(iter(a))
        for k in ['steps','via','contact','uncertified','unproved','probes' if pcc else 'evaluations']:out[k]=sum(v[k] for v in group)
        out['unresolved_good']=sum(r['unproved'] for r in group if r['status'] in ('success','reference'))
        out['min_bound']=min(r['lower_mm'] for r in group)
        for k in (['center_error','axis_error','eye_error','bend_error','wire_error','bend_deg'] if pcc else ['residual','max_deg'])+['wire','depth']:
            out[k]=max(r[k] for r in group)
        out['max_hit_gap']=max((r['hit_gap'] for r in group if r['contact']),default='')
        totals.append(out)
    save_csv(d/'totals.csv',totals)
    assert all(not r['unresolved_good'] for r in totals)
    print('PASS',stamp(),name,len(rows),'traces',sum(t['steps'] for t in totals),'edges',sum(t['unproved'] for t in totals),'unresolved',flush=True)
def verify_series(name):
    pcc=name!='variation'
    cfg,index=check_all(name);checked(name)
    assert (cfg['version'],cfg.get('program','bin/sim'))==programs[name]
    assert read(Path('archive',cfg['version'],'config/arm.json'))==read('config/arm.json')
    assert not cfg.get('options')
    if pcc:
        for a in cfg['methods'].values():
            assert a['options']=={'override':{'task':{'fit':{'curve':6,'movement':25,'passes':2}}}}
    else:
        assert len(cfg['methods'])==76 and Path('audit/sweep.cpp').read_bytes()==sweep_build.generate()
    folder='arc_guard' if pcc else 'sweep_guard'
    cli='audit/arc_guard' if pcc else 'audit/sweep'
    codes=[digest(p) for p in (cli,cli+'.cpp',__file__,'audit/prove_arcs.py')]
    roster={(r['set'],r['id'],r['tag']):r for r in index}
    tags=sorted(cfg['methods']);out=[];new=0
    with Pipe(cli) as guard:
        for step,(ds,x) in enumerate(cases(cfg),1):
            ident=x['id'];file=Path('data',folder,name,ident+'.json.gz')
            raw=[roster[ds,ident,tag] for tag in tags]
            for r in raw:assert digest(r['file'])==r['hash']
            key=sha(encode([codes,x,raw]))
            if file.exists():
                record=read(file);assert record['lock']==key and record['hash']==sha(encode(record['results']))
                out.extend(record['results'])
            else:
                fam=family(ds,ident)
                raw0=[read(j['file']) for j in raw]
                part=[]
                for i,scene in enumerate(fam['scenes']):
                    trials=[];labels=[];sources=[]
                    for tag,trace,z in zip(tags,raw0,raw):
                        u=arc.trial(trace[i])
                        if not pcc:u['arm']=arm(cfg['methods'][tag])
                        trials.append(u);labels.append(tag);sources.append(z['hash'])
                    if pcc and fam['type'] in ('port','coil') and 'witness' in fam:
                        labels.append('reference');sources.append(x['hash']);trials.append(dict(path=fam['witness']))
                    try:v=guard(dict(geom=scene['geom'],items=trials))
                    except Exception:
                        print('ERROR',name,ident,i,flush=True)
                        raise
                    assert len(v)==len(labels)
                    for u,t,res,h in zip(trials,labels,v,sources):
                        status=u.get('summary',{}).get('status','reference')
                        assert res['contact']==int(status=='contact') and res['uncertified']==int(status=='uncertified')
                        part.append(dict(run=name,split=ds,id=ident,idx=i,tag=t,status=status,source=h,**u.get('arm',{}),**res))
                dump(file,dict(lock=key,results=part,hash=sha(encode(part))))
                out.extend(part);new+=len(part)
            if step%10==0:print(stamp(),name,step,len(out),new,'new',flush=True)
    assert sum(u['tag']!='reference' for u in out)==sum(x['n'] for x in index)
    stats(name,Path('analysis',folder,name),out,pcc)
if __name__=='__main__':
    os.chdir(root)
    for k in sys.argv[1:]:
        if k=='compare':compare()
        else:verify_series(k)

