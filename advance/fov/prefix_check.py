#!/usr/bin/python3
"""Reconcile extra R4 endpoint evaluations in untriggered trajectories.
No simulation or endpoint computation. The original contrast code is untouched.
"""
from common_fov import *
import inspect,common_fov,report
DEST=report.DEST
def check_no_trigger(g,k):
    r=g['R4'];q=g[k]
    a,b=(without_time(v['summary']) for v in (r,q))
    assert len(r['steps'])==len(q['steps']) and r['stream']==q['stream']
    if k!='R2':return a==b
    # R4 can evaluate one or more zero-feed proposals after choosing an
    # R2 move and then decline to use any. Rebuild counters from every step.
    sums={z:0 for z in ('attempts','valid','paths')}
    inc=dict(sums)
    for x,y in zip(r['steps'],q['steps']):
        assert x.get('execution')==y.get('execution') and obs(x)==obs(y)
        u=x.get('plan',{});v=y.get('plan',{})
        assert bool(u)==bool(v)
        if not u:continue
        for f in ('chosen','first','map_gap','margin','status','u','rank','ds','score','origin','bridges'):
            assert u.get(f)==v.get(f),f
        inspected=(u.get('extra') or {}).get('inspected',0)
        for t,p,s in [('attempts','trials',0),('valid','ok',1),('paths','n_path',0)]:
            def get(z):return z['reasons'][p] if s else z[p]
            d=get(u)-get(v)
            assert 0<=d<=inspected and (t!='attempts' or d==inspected),(d,t,inspected)
            sums[t]+=get(v);inc[t]+=d
    for f in sums:
        assert sums[f]==b[f] and sums[f]+inc[f]==a[f],f
        a[f]-=inc[f]
    return a==b

def paired(g):
    t=peek(g['R4'])
    assert len(set(g))==10
    for z in g.values():
        validate(z)
        assert obs(z['steps'][0])==obs(g['R4']['steps'][0])
    r=g['R4']['steps'];d=[]
    for k,x in g.items():
        u=x['summary'];v=x['steps']
        assert peek(x)==(t if k in TRIG else -1)
        j=[m for m,f in enumerate(v) if f.get('masked',False)]
        assert j==([t+1] if k in ['Masked','Drop'] and t>=0 and t+1<len(v) else [])
        if k in TRIG+['R2']:
            n=t if t>=0 else len(r)
            assert len(v)>=n
            if t<0:assert len(v)==len(r) and check_no_trigger(g,k)
            for a,b in zip(r[:n],v[:n]):
                assert cmd(a)==cmd(b) and obs(a)==obs(b)
            if t>=0:
                assert t<len(v) and obs(v[t])==obs(r[t])
                assert (v[t]['plan']['ds']>0)==(k in ('Drop','R2'))
                if k in ('Drop','Masked'):
                    y=g['R2' if k=='Drop' else 'R4']['steps']
                    assert u['roi_init']==g['R4']['summary']['roi_init']
                    assert v[t]['execution']==y[t]['execution']
                    assert (t+1<len(v))==(t+1<len(y))
                    if t+1<len(v):
                        assert v[t+1]['state']==y[t+1]['state'] and v[t+1]['new']==0
                if k in TRIG:
                    z=v[t]['plan']['extra']
                    assert z['rim']==r[t]['plan']['extra']['rim']
                    if k in ('Align','Draw','Small'):
                        assert z['original_slot']==r[t]['plan']['extra']['slot'] and z['eligible']>0
        row=dict(tag=k,at=t,acted=int(t>=0 and k in TRIG+['R2']),masked=int(bool(j)),
            status=u['status'],success=u['success'],contact=int(u['status']=='contact'),
            risk=int(u['status'] in ('contact','uncertified')),roi_init=u['roi_init'],denom=u['roi_total'],
            gain=(u['roi_after']-u['roi_init'])/u['roi_total'],looks=u['looks'],q_motion=u['q_motion'],
            spool=u['sum_abs_spool'],online=u['decision_ms']+u['fusion_ms'],same='',exposure='',new_roi='',next_same='')
        if t>=0 and k in TRIG+['R2']:
            row.update(same=int(cmd(v[t])==cmd(r[t])),exposure=int(t+1<len(v)))
            if t+1<len(v):row['new_roi']=v[t+1]['new']
            if t+1<min(len(r),len(v)):row['next_same']=int(cmd(v[t+1])==cmd(r[t+1]))
        d.append(row)
    return d
def verify_actions():
    cfg,idx=check_all(NAME)
    assert cfg['methods']==config()['batches'][NAME]['methods']
    checked(NAME)
    tagset=sorted(cfg['methods'])
    mapping={(v['id'],v['tag']):v for v in idx}
    codes=[digest(__file__)]+[digest(Path('fov',z)) for z in ['common_fov.py','report.py','run']]
    all_rows=[];t0=time.monotonic()
    for i,(s,e) in enumerate(cases(cfg)):
        label=e['id'];assert s==NAME
        files={k:mapping[label,k] for k in tagset}
        for z in files.values():assert z['hash']==digest(z['file'])
        stamp0=sha(encode([codes,files]))
        file=Path('review/fov_reconciled',label+'.json.gz')
        if file.exists():
            q=read(file);assert q['input']==stamp0 and sha(encode(q['records']))==q['hash']
            result=q['records']
        else:
            group=family(s,label);result=[]
            for cond in SENSORS:
                raw={k:read(files[cond+'__'+k]['file']) for k in ALL}
                for j,w in enumerate(group['scenes']):
                    g={k:o[j] for k,o in raw.items()}
                    assert len({o['stream'] for o in g.values()})==1
                    for z in paired(g):
                        d=files[cond+'__'+z['tag']]
                        result.append(dict(id=label,family=group['type'],idx=j,count=w['n'],width=w['width'],sensor=cond,
                              file=d['file'],sha=d['hash'],stream=g[z['tag']]['stream'],**z))
            assert len(result)==240
            dump(file,dict(input=stamp0,records=result,hash=sha(encode(result))))
        all_rows.extend(result)
        if time.monotonic()-t0>=90:
            print(stamp(),i+1,'mothers',len(all_rows),'FOV prefixes',flush=True);t0=time.monotonic()
    assert len(all_rows)==76800
    save_csv(DEST/'actions.csv.gz',({k:x[k] for k in sorted(x)} for x in all_rows))
    totals=[]
    for s in SENSORS:
        for tag in ALL:
            data=[r for r in all_rows if r['sensor']==s and r['tag']==tag]
            assert len(data)==1920
            for group,fun in [('all',lambda x:True),('port',lambda x:x['family']=='port'),
                ('coil',lambda x:x['family']=='coil'),('trigger',lambda x:x['at']>=0),('no_trigger',lambda x:x['at']<0)]:
                sel=[r for r in data if fun(r)]
                if not sel:continue
                u=dict(sensor=s,tag=tag,group=group,n=len(sel))
                for k in 'success contact risk acted masked same exposure next_same'.split():
                    vals=[r[k] for r in sel if r[k]!='']
                    u[k]=int(sum(vals)) if vals else '';u[k+'_n']=len(vals)
                for k in 'q_motion spool looks gain online new_roi'.split():
                    vals=[r[k] for r in sel if r[k]!='']
                    u[k]=float(np.mean(vals)) if vals else ''
                totals.append(u)
    save_csv(DEST/'changes.csv',totals)
    print('PASS',stamp(),len(all_rows),'full controls and aligned histories')

def workload():
    # Export untriggered additional checks directly from the unmodified log.
    groups=collections.defaultdict(dict)
    actions={(r['id'],r['idx'],r['sensor']) for r in get_csv(DEST/'actions.csv.gz') if r['tag']=='R4' and int(r['at'])<0}
    for r in get_csv(DEST/'episodes.csv.gz'):
        s,k=r['tag'].split('__')
        i=(r['id'],r['idx'],s)
        if k in ['R2','R4'] and i in actions:groups[i][k]=r
    assert len(groups)==len(actions)
    out=[]
    for i,d in sorted(groups.items()):
        a,b=d['R4'],d['R2']
        delta={j:int(a[j])-int(b[j]) for j in ['attempts','valid','paths']}
        assert min(delta.values())>=0 and a['success']==b['success'] and a['status']==b['status']
        out.append(dict(id=i[0],idx=i[1],sensor=i[2],**delta,decision_diff=float(a['decision_ms'])-float(b['decision_ms'])))
    save_csv(DEST/'no_trigger.csv',out)
    print('PASS',stamp(),len(actions),'no switch, exact motion and outcomes, additional trials in',
          sum(r['attempts']>0 for r in out),'additional trials',sum(r['attempts'] for r in out),flush=True)
if __name__=='__main__':
    os.chdir(root)
    for x in ('fov','fov-held','fov-prefix'):verify_lock(x)
    assert inspect.getsource(paired)==inspect.getsource(common_fov.paired).replace(
        "without_time(u)==without_time(g['R4']['summary'])","check_no_trigger(g,k)")
    assert inspect.getsource(verify_actions)==inspect.getsource(report.verify_actions).replace(
        "codes=[digest(","codes=[digest(__file__)]+[digest(").replace("review/fov_prefix","review/fov_reconciled")
    verify_actions()
    workload()

