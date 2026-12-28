#!/usr/bin/python3
"""TRN01 prefix, sensor blindness, horizon feasibility, and release identity tests."""
from laws import *
from paired_build import without_time
def action(row):
    return [v['command'] for v in row.get('execution',[])]
def meaning(row):
    return {k:row[k] for k in ['state','seen','points','observation','new']}
def same(a,b,n):
    assert len(a['steps'])>=n and len(b['steps'])>=n
    for x,y in zip(a['steps'][:n],b['steps'][:n]):
        assert meaning(x)==meaning(y) and action(x)==action(y)
def oldtrace(o):
    out=without_time(o)
    out.pop('method')
    for row in out['steps']:
        x=row.get('plan',{}).get('extra') or {}
        for k in ('first_ok','held','expired'):x.pop(k,None)
    return out
def slack(cmd,k):
    return (cmd['tip'][1] if k==24 else min(394.,cmd['feed']+22*(24-k))-30.)-310.
def arm(o):
    validate(o)
    m=o['method'];s=o['summary']
    d=dict(success=s['success'],status=s['status'],risk=int(s['status'] in ('contact','uncertified')),gate=-1,axis_x='',axis_z='',
        scans=0,proved=-1,shift='',slack='',hands=0,start=-1,expired=0,first_late=-1,first_slack='',stop='',masked=0,
        feed=s['feed'],looks=s['looks'],half=s['half'],q_motion=s['q_motion'],spool=s['sum_abs_spool'],elapsed=s['decision_ms']+s['fusion_ms'],
        gain=(s['roi_after']-s['roi_init'])/s['roi_total'],min_slack='',max_bend=s['max_deg'])
    if m['method']!='Transit':return d
    for k,f in enumerate(o['steps']):
        d['masked']+=bool(f.get('masked'))
        if 'plan' not in f:continue
        p=f['plan'];z=p['extra'];mode=z['phase']
        if z.get('found') and d['proved']<0:d['proved']=k
        if mode=='scan':
            assert f['state']['feed']==0 and k<m['scans']
            d['scans']+=1
        elif mode=='commit':
            assert f['state']['feed']==0 and k==d['scans']==m['scans']
            d['gate']=int(z['gate_ok']);d['slack']=z['surplus']
            assert d['gate']==int(d['slack']>1e-6)
            if not d['gate'] and not m['try']:
                assert s['status']=='stuck' and p['chosen']<0 and z['stop']=='missing_support'
            else:
                if d['gate']:assert z['axis']==z['certified_d']
                d['axis_x'],d['axis_z']=z['axis'];d['shift']=np.linalg.norm(z['axis'])
        elif mode=='steer':
            if d['start']<0:
                d['start']=k;d['hands']=1
                assert k==d['scans']+6 and f['state']['feed']==112 and f['state']['tip'][1]>=66
            if z['expired']:
                assert m['reserve'] and z['first_slack']< -1.e-7
                d['expired']+=z['expired']
                if d['first_late']<0:d.update(first_late=k,first_slack=z['first_slack'])
                if p['chosen']<0:assert z['stop']=='deadline' and s['status']=='stuck'
            if action(f):
                upper=slack(action(f)[-1],k)
                if m['reserve']:assert upper>=-1.e-7
                if d['min_slack']=='' or d['min_slack']>upper:d['min_slack']=upper
        else:assert mode=='insert' and k<d['scans']+6
        if 'stop' in z:d['stop']=z['stop']
    return d
def pair(out,chosen=None):
    v={t:arm(o) for t,o in out.items()}
    assert len({o['stream'] for o in out.values()})==1
    for t in STEPS:
        x=out[t];y=out[t+'B']
        k=v[t+'B']['first_late']
        if k<0:
            assert without_time(x['steps'])==without_time(y['steps'])
            assert without_time(x['summary'])==without_time(y['summary'])
        else:
            u=x['steps'][k];w=y['steps'][k];same(x,y,k)
            assert meaning(u)==meaning(w)
            a=slack(action(u)[-1],k)
            assert a< -1.e-7 and not x['summary']['success'] and abs(v[t+'B']['first_slack']-a)<1.e-7
            assert u['plan']['extra']['slot']==w['plan']['extra']['first_late']
        assert v[t]['success']<=v[t+'B']['success']
    for t in FACTOR:
        x=out['U5'];y=out[t];n=min(v[t]['scans'],v['U5']['scans'])
        assert n==v[t]['scans']==v['U5']['scans']
        same(x,y,n)
        if n==8:assert meaning(x['steps'][8])==meaning(y['steps'][8])
        a=out['U'+t[1]];c=v[t]['start']
        same(a,y,c if c>=0 else len(a['steps']))
        assert all(v[t][k]==v['U'+t[1]][k] for k in ('gate','axis_x','axis_z','start','slack'))
    if chosen:
        x=out[chosen]
        for t in ('Contour','TBS','VisualWork'):
            k=v[t]['start']
            same(x,out[t],k if k>=0 else len(x['steps']))
            assert k==v[chosen]['start']
        assert v['Brief']['gate']>=v[chosen]['gate']
        same(x,out['Brief'],v[chosen]['scans'])
        for t in ('Fixed','FixedTry','DropTry'):
            v[t]['mask_match']=int([action(f) for f in out['FixedTry']['steps'][:8]]==[action(f) for f in out['DropTry']['steps'][:8]])
            assert v[t]['masked']==(sum(f['plan']['chosen']>=0 for f in out[t]['steps'][:min(8,v[t]['scans'])]) if t=='DropTry' else 0)
        same(out['FixedTry'],out['Fixed'],v['Fixed']['scans'])
    return v
def pilot():
    files=[EXE,'junction/steer','workarc/sim','config/arm.json','baseline/config/comparison.json','baseline/config/p0.json']
    stamp0=[digest(f) for f in files]
    path=Path('review/transit_pilot')
    matched=hidden=0;records=[]
    prior=cfg('curve_junction_dev')
    opt=spec('D1B')
    with Pipe(EXE) as test,Pipe('junction/steer') as old,Pipe('workarc/sim') as work:
        def ask(w,law,engine=test,**args):
            m=dict(law);j=request(w,m,54087,**m.pop('options'),**args)
            h=sha(encode([stamp0,engine.exe,j]));f=path/(h+'.json.gz')
            if f.exists():
                a=read(f);assert a['id']==h and sha(encode(a['data']))==a['sha']
            else:
                b=engine(j);a=dict(id=h,data=b,sha=sha(encode(b)));dump(f,a)
            validate(a['data'])
            return a['data']
        for i in range(12):
            identity='elbow_'+str(1900000+i%6)
            w=read('data/transit_sample/'+identity+'.json.gz')['scenes'][i]
            out={t:ask(w,z) for t,z in opt.items()}
            if i==11:assert not any(o['summary']['roi_after'] for o in out.values())
            for x,y in [('U5','UniformHand'),('Hand','Hand'),('R2','R2')]:
                assert oldtrace(out[x])==oldtrace(ask(w,prior[y],old)),(x,y,i)
                matched+=1
            for t in ['TBS','Contour','VisualWork','D1']:
                q=opt[t];m=dict(q['controller'],options=q['options'])
                assert oldtrace(ask(w,m))==oldtrace(ask(w,m,work))
                matched+=1
            a=pair(out,'D1B')
            for t,x in a.items():
                records.append(dict(tag=t,id=identity,idx=i,**x))
            print(stamp(),i,len(records),matched,flush=True)
        a=read('data/transit_sample/elbow_1900000.json.gz')['scenes']
        for method in opt.values():
            x=ask(a[2],method,one=True,full=True)['steps'][0]
            y=ask(a[9],method,one=True,full=True)['steps'][0]
            assert x['range']==y['range'] and without_time(x['plan'])==without_time(y['plan'])
            hidden+=1
    assert hidden==20 and len(records)==240 and matched==84
    save_csv('analysis/transit_sample/check.csv',({**{'mask_match':''},**r} for r in records))
    print('PASS',stamp(),len(records),'pilot trials',matched,'identities',hidden,'blind pairs')
if __name__=='__main__':os.chdir(root);pilot()

