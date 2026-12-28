#!/usr/bin/python3
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
where=Path('analysis/guard')
def selected(run,labels):
    cfg,_=check_all(run)
    assert not cfg.get('options') and cfg.get('program','bin/sim')=='bin/sim'
    if labels=='all':labels=list(cfg['methods'])
    return cfg,sorted(labels)
def validate_run(run,labels,max_groups=None):
    cfg,tags=selected(run,labels)
    d=Path('data/guard')/(run+'__'+'_'.join(tags));d.mkdir(parents=True,exist_ok=True)
    code=digest('audit/guard')
    rows=[];fail=0;start=time.monotonic()
    with Pipe('audit/guard') as check:
        for group,(key,x) in enumerate(cases(cfg)):
            if max_groups and group>=max_groups:break
            ident=x['id'];famil=family(key,ident);out=d/(ident+'.json.gz')
            files={t:path(run,key,ident,t) for t in tags}
            hashes={t:digest(p) for t,p in files.items()}
            for t,p in files.items():
                assert hashes[t]==read(p.with_suffix('.ok'))['hash']
            h=sha(encode([x['hash'],hashes,code]))
            if out.exists():
                z=read(out);assert h==z['key']
                fragment=z['part']
            else:
                obs={t:read(p) for t,p in files.items()};fragment=[]
                for k,w in enumerate(famil['scenes']):
                    items=[];keys0=[]
                    if 'witness' in famil:
                        items=[dict(path=famil['witness'])];keys0=['feasibility']
                    for t in tags:
                        o=obs[t][k];items.append(dict(summary=o['summary'],steps=[
                            dict(state=a['state'],execution=a.get('execution',[])) for a in o['steps']]))
                        keys0.append(t)
                    try:result=check(dict(geom=w['geom'],items=items))
                    except Exception:print('FAIL',run,key,ident,k,flush=True);raise
                    assert len(result)==len(items)
                    for t,u,a in zip(keys0,items,result):
                        s=u.get('summary',{}).get('status','support')
                        assert a['contact']==int(s=='contact') and a['uncertified']==int(s=='uncertified')
                        fragment.append(dict(run=run,split=key,id=ident,idx=k,method=t,status=s,
                                       hash=hashes.get(t,x['hash']),**a))
                dump(out,dict(part=fragment,key=h))
            rows.extend(fragment)
            if (group+1)%30==0:print(stamp(),run,group+1,'groups',len(rows),'elapsed',round(time.monotonic()-start,1),flush=True)
    data=[]
    for t in sorted(set(r['method'] for r in rows)):
        r=[x for x in rows if x['method']==t]
        hits=[x for x in r if x['contact']]
        a=dict(method=t,n=len(r),edges=sum(v['steps'] for v in r),via=sum(v['via'] for v in r),
               risk=sum(v['contact']+v['uncertified'] for v in r),contacts=len(hits),unproved=sum(v['unproved'] for v in r),
               unproved_success=sum(v['unproved'] for v in r if v['status'] in ('success','support')),
               min_cert=min(v['lower_mm'] for v in r),peak_deg=max(v['max_deg'] for v in r),
               max_spool=max(v['wire'] for v in r),fk_max=max(v['residual'] for v in r),
               evals=sum(v['evaluations'] for v in r),high_hit=max((v['hit_gap'] for v in hits),default=''),
               min_pre=min((v['stop_gap'] for v in hits),default=''))
        data.append(a);print(a,flush=True)
    p=where/d.name
    if max_groups is None:
        save_csv(p/'episodes.csv.gz',rows)
        save_csv(p/'summary.csv',data)
        save_csv(p/'unresolved.csv',[v for v in rows if v['unproved']])
    assert all(s['unproved_success']==0 for s in data)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='smoke':
        validate_run('limiting',['R2','P0','Straight','Masked','Contour','LPax'])
        validate_run('r4dev','all',max_groups=4)
    else:validate_run(sys.argv[1],sys.argv[2:] or 'all')

