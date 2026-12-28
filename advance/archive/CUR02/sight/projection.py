#!/usr/bin/python3
"""Recover the first divergence from the same prefixes. Uses offline rays only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
def result_of(u,tick):
    s=u['steps'][tick]
    if 'execution' not in s:return dict(command=None,arrived=False)
    end=s['execution'][-1]
    arrived=tick+1<len(u['steps'])
    assert arrived==('stop' not in end)
    if arrived:assert u['steps'][tick+1]['state']==end['command']
    return dict(command=end['command'],arrived=arrived)
def loc(a,z):
    order=('q','feed')
    for k,(t,u) in enumerate(zip(a['steps'],z['steps'])):
        for key in ('state','seen','new','observation','points'):assert t[key]==u[key]
        def flight(t):
            return [tuple(x['command'][k] if k!='q' else tuple(x['command']['q']) for k in order) for x in t.get('execution',[])]
        if flight(t)!=flight(u):return k
        assert t.get('execution')==u.get('execution')
    assert len(a['steps'])==len(z['steps'])
    assert a['summary']['status']==z['summary']['status']
    return -1
def inspect(run,alternative=None,out=None):
    direct=alternative or run
    for name in set([run,direct]):checked(name)
    spec,h=check_all(run)
    spec0,x=check_all(direct)
    initial=spec0['methods']['R2']
    active=spec['methods']['Sight']
    assert {k:v for k,v in initial.items() if k!='method'}=={k:v for k,v in active.items() if k not in ('method','weight','far')}
    pairs={(v['set'],v['id']):v for v in x if v['tag']=='R2'}
    checklist={(v['set'],v['id']):v for v in h if v['tag']=='Sight'}
    assert set(pairs)==set(checklist)
    folder=Path('analysis')/run
    receipts=Path('data/sight_check')/run
    exe='sight/audit'
    code=digest(exe);file=digest('sight/projection.py')
    allrows=[];last=time.monotonic()
    with Pipe(exe) as measure:
        for ident,left in sorted(checklist.items()):
            s,i=ident;right=pairs[ident]
            for z in (left,right):assert z['hash']==digest(z['file'])
            h0=digest(fpath(s,i))
            d=sha(encode([code,file,left,right,h0]))
            path0=receipts/(i+'.json.gz')
            if path0.exists():
                previous=read(path0)
                assert d==previous['lock'] and sha(encode(previous['part']))==previous['hash']
                allrows+=previous['part'];continue
            a,z=read(left['file']),read(right['file'])
            g=family(s,i)
            assert len(a)==len(z)==len(g['scenes'])
            part=[]
            for j,(y,x,world) in enumerate(zip(a,z,g['scenes'])):
                assert y['stream']==x['stream']
                k=loc(y,x)
                record=dict(run=run,direct=direct,split=s,family=g['type'],id=i,idx=j,n=world['n'],width=world['width'],different=int(k>=0),tick=k,
                            active_file=left['file'],zero_file=right['file'],active_hash=left['hash'],zero_hash=right['hash'])
                for tag,o in [('active',y),('zero',x)]:
                    r=o['summary']
                    record.update({tag+'_status':r['status'],tag+'_success':r['success'],tag+'_y':r['y'],
                                   tag+'_risk':int(r['status'] in ('contact','uncertified')),tag+'_roi':r['roi_after']})
                record.update(both='',size='',active_ds='',zero_ds='',active_arrived='',zero_arrived='',
                              active_hit='',active_free='',active_actual='',active_predicted='',active_both='',
                              zero_hit='',zero_free='',zero_actual='',zero_predicted='',zero_both='',
                              gain_actual='',gain_predicted='',gain_hit='',gain_free='')
                if k>=0:
                    u=y['steps'][k];v=x['steps'][k]
                    assert 'plan' in u and 'plan' in v
                    p=u['plan'];q=v['plan'];cells=p['extra'].get('shell') or []
                    assert cells and len(cells)==len(set(cells))
                    commands=[result_of(o,k) for o in (y,x)]
                    for key,step,a0 in zip(('active','zero'),(p,q),commands):
                        record[key+'_ds']=step.get('ds','')
                        record[key+'_arrived']=int(a0['arrived'])
                    record['both']=int(all(e['arrived'] for e in commands))
                    record['size']=len(cells)
                    data=measure(dict(scene={'geom':world['geom']},shell=cells,states=[s0['state'] for s0 in y['steps'][:k+1]],
                                      seen=u['seen'],active=commands[0],zero=commands[1]))
                    if commands[0]['command'] is not None:
                        assert data['active_predicted']==p['terms']['presumed']
                        if p['rank']==0 and q.get('rank')==0:
                            assert data['active_predicted']>data['zero_predicted']
                    record.update(data)
                    for name in ['actual','predicted','hit','free']:record['gain_'+name]=data['active_'+name]-data['zero_'+name]
                part.append(record)
            dump(path0,dict(lock=d,part=part,hash=sha(encode(part))))
            allrows+=part
            if time.monotonic()-last>60:
                print(stamp(),run,len(allrows),'verified trajectories',flush=True);last=time.monotonic()
    save_csv(folder/'first_change.csv.gz',allrows)
    totals=[]
    for key in ['all']+sorted(set(t['family'] for t in allrows)):
        cases=[t for t in allrows if key=='all' or t['family']==key]
        for condition in ('changed','reached'):
            r=[t for t in cases if t['different'] and (condition=='changed' or t['both'])]
            row=dict(family=key,population=condition,all=len(cases),different=sum(t['different'] for t in cases),episodes=len(r))
            for name in ['size']+[k+'_'+j for k in ('active','zero') for j in ['hit','free','actual','predicted','both','arrived','success','risk']]:
                row[name]=sum(t[name] for t in r)
            for name in ['actual','predicted','hit','free','success','risk']:
                row['more_'+name]=sum(t['active_'+name]>t['zero_'+name] for t in r)
                row['less_'+name]=sum(t['active_'+name]<t['zero_'+name] for t in r)
            totals.append(row)
    save_csv(folder/'projection.csv',totals)
    print('PASS',stamp(),run,totals[0],flush=True)
if __name__=='__main__':
    os.chdir(root);inspect(*sys.argv[1:])

