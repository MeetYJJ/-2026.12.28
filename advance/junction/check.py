#!/usr/bin/python3
"""Test public inputs, paired interventions, old release identity, and handoff timing."""
from methods import *
from paired_build import without_time
def actions(f):return [e['command'] for e in f.get('execution',[])]
def aligned(x,y,at):
    for a,b in zip(x['steps'][:at],y['steps'][:at]):
        for key in ('state','seen','new','observation','points'):
            assert a[key]==b[key]
        assert actions(a)==actions(b)
    assert len(x['steps'])>=at and len(y['steps'])>=at
def details(episode):
    mode=episode['method']['method']
    row=episode['steps']
    result=episode['summary']
    steps=[u for u in row if 'plan' in u]
    end=steps[-1]['plan']
    stage=lambda x:x['plan']['extra'].get('phase','other')
    pos=[i for i,z in enumerate(steps) if stage(z)=='commit']
    starts=[i for i,z in enumerate(steps) if stage(z)=='steer']
    out=dict(status=result['status'],success=int(result['success']),risk=int(result['status'] in ('contact','uncertified')),
             gate=-1,first_ok=-1,commit=-1,release=-1,remaining=-1,axis0='',axis1='',n_scan=0,axial_end=-1,
             first_steer=-1,terminal_stage=stage(steps[-1]),changes=0,intermediate=0,midangle=0.,extra_scans=0)
    if mode!='Transfer':return out
    assert len(pos)<=1
    for k,x in enumerate(steps):
        v=x['plan']['extra']
        if v.get('found') and out['first_ok']<0:out['first_ok']=k
        if 'first_ok' in v:assert out['first_ok']==v['first_ok']
        if stage(x)=='scan':
            assert k<episode['method']['scans'] and x['state']['feed']==0.
            out['n_scan']+=1
    if not pos:
        assert not starts and len(steps)==out['n_scan']
        return out
    t=pos[0];v=steps[t]['plan']['extra']
    out.update(commit=t,gate=int(v['gate_ok']))
    if v['gate_ok']:
        assert 0<=out['first_ok']<=t
        out['extra_scans']=t-out['first_ok']
    if episode['method']['early'] and out['first_ok']>=0:assert t==out['first_ok']
    else:assert t==episode['method']['scans']
    if 'axis' not in v:
        assert not v['gate_ok'] and result['status']=='stuck'
        return out
    if v['gate_ok']:
        id0=out['first_ok'] if episode['method']['save'] else t
        assert steps[id0]['plan']['extra']['certified_d']==v['axis']
    out['axis0'],out['axis1']=v['axis']
    if not starts:return out
    k=starts[0]
    assert k==t+6,(k,t)
    assert starts==list(range(k,len(steps)))
    pos=steps[k]['state']
    assert pos['tip'][1]>=66. and steps[k-1]['state']['tip'][1]<66.
    assert pos['feed']==112.
    out.update(release=k,remaining=25-k,axial_end=pos['tip'][1],first_steer=steps[k]['plan']['extra']['slot'])
    for f in steps[k:]:
        h=f['plan']['extra']['held'];cmd=actions(f)
        if not cmd:continue
        if len(cmd)>1:
            out['intermediate']+=len(cmd)-1
            for u in cmd[:-1]:
                out['midangle']=max(out['midangle'],max(abs(a-b) for a,b in zip(u['q'][:4],pos['q'][:4])))
        if cmd[-1]['q'][:4]!=pos['q'][:4]:
            out['changes']+=1
            assert not h or np.linalg.norm(np.array(cmd[-1]['q'][:4])-pos['q'][:4])<1.e-10
    return out
def paired(group):
    rows={t:details(o) for t,o in group.items()}
    for held,other in [('Keep','Hand'),('Ready','HandEarly'),('UniformKeep','UniformHand'),('UniformReady','UniformHandEarly')]:
        if held not in rows:continue
        x,y=rows[held],rows[other]
        for key in ('first_ok','commit','gate','release','axis0','axis1'):
            assert x[key]==y[key],(held,key)
        at=x['release'] if x['release']>=0 else len(group[held]['steps'])
        aligned(group[held],group[other],at)
    for e,b in [('Ready','Keep'),('HandEarly','Hand'),('UniformReady','UniformKeep'),('UniformHandEarly','UniformHand')]:
        if e not in rows:continue
        f=rows[e]['first_ok'];assert f==rows[b]['first_ok']
        t=rows[e]['commit']
        if t>=0:aligned(group[e],group[b],t)
    if 'Saved' in rows:
        a,b=rows['Ready'],rows['Saved']
        assert a['first_ok']==b['first_ok']
        if a['axis0']!='' and b['axis0']!='':
            assert (a['axis0'],a['axis1'])==(b['axis0'],b['axis1'])
        c=min(len(group[t]['steps']) for t in ['FixedTry','DropTry'])
        mask=all(actions(x)==actions(y) for x,y in zip(group['FixedTry']['steps'][:min(8,c)],group['DropTry']['steps'][:min(8,c)]))
        for k in rows:rows[k]['mask_same']=int(mask)
    return rows
def normalize(out):
    a=without_time(out)
    for e in a['steps']:
        if 'plan' in e and e['plan']['extra'] is None:e['plan']['extra']={}
    return a
def samples():
    interventions()
    weights=policies(True,'Ready')
    rows=[];matched=angles=hidden=bound=0
    path=Path('review/junction_smoke')
    h=[digest(f) for f in (EXE,'hull/cycle','look/sim','config/arm.json','baseline/config/p0.json','baseline/config/comparison.json')]
    with Pipe(EXE) as current,Pipe('look/sim') as old,Pipe('hull/cycle') as proof:
        def ask(world,p,mode='current',**kw):
            inst=dict(p)
            x=inst.pop('options')
            req=request(world,inst,5030001,**x,**kw)
            fingerprint=sha(encode([h,mode,req]))
            filename=path/(fingerprint+'.json.gz')
            if filename.is_file():
                data=read(filename)
                assert data['id']==fingerprint and sha(encode(data['val']))==data['sha']
                a=data['val']
            else:
                a=dict(current=current,old=old,proof=proof)[mode](req)
                dump(filename,dict(id=fingerprint,sha=sha(encode(a)),val=a))
            validate(a)
            return a
        for i in range(12):
            name0='elbow_'+str(1820000+i)
            w=read('data/junction_sample/'+name0+'.json.gz')['scenes'][i]
            answers={k:ask(w,law) for k,law in weights.items()}
            for tag in ['Cycle','R2','TBSc','Dual','Contour']:
                ref=ask(w,weights[tag],'proof' if tag=='Cycle' else 'old')
                assert normalize(answers[tag])==normalize(ref)
                matched+=1
            if i==11:
                assert not any(q['summary']['roi_after'] for q in answers.values())
            for k,r in paired(answers).items():
                rows.append(dict(id=name0,idx=i,tag=k,**r))
                if r['release']>=0:bound+=1
                if r['changes']>0:angles+=1
            print(stamp(),i,len(rows),matched,bound,angles,flush=True)
        cases=read('data/junction_sample/elbow_1820000.json.gz')['scenes']
        for tag,method in weights.items():
            a=ask(cases[2],method,one=True,full=True)
            b=ask(cases[9],method,one=True,full=True)
            x,y=a['steps'][0],b['steps'][0]
            assert x['range']==y['range'] and without_time(x['plan'])==without_time(y['plan'])
            hidden+=1
    assert matched==60 and hidden==19 and angles>0 and bound>0
    save_csv('analysis/junction_sample/policies.csv',rows)
    print('PASS',stamp(),len(rows),'runs',matched,'prior implementations',hidden,'invisible pairs',bound,'handoffs',angles,'free updates')
if __name__=='__main__':os.chdir(root);samples()

