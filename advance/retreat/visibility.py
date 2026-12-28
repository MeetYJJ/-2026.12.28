#!/usr/bin/python3
"""RET01 geometric diagnosis. A rod can be outside a cone, between pixels,
hidden by another object, measured too far out, or inadequately avoided."""
from world import *
from collections import defaultdict
from statistics import mean
import fcntl
import numpy as np

def margin(h,d,r):
    p=np.asarray(h['c'])[::2]
    v=np.asarray(h['h'])[::2]-p
    u=max(0.,min(1.,np.dot(d-p,v)/np.dot(v,v)))
    return float(np.linalg.norm(p+u*v-d)-r-h['radius'])

def survey(child,scene,tag,o,key):
    f=[]
    for j,frame in enumerate(o['steps'][:9]):
        if frame['state']['feed']>0:break
        c=frame['state']['cam']
        f.append(dict(q=frame['state']['q'],p=c['p'],axis=c['f'],raw=frame['plan']['extra']['near_frame']))
    assert f and len(f)<=9 and not any(t.get('masked') for t in o['steps'])
    data=child(dict(scene=dict(geom=scene['geom']),frames=f))
    assert len(data)==len(f) and all(len(k)==scene['n'] for k in data)
    segments=[]
    stats=o['summary'];risk=stats['status'] in ('contact','uncertified')
    hit=o['steps'][-1]['execution'][-1]['obj'] if risk else -1
    axis=o['steps'][len(f)-1]['plan']['extra'].get('axis')
    if axis is not None:d=np.asarray(axis)
    common=dict(**key,tag=tag,frames=len(f),risk=int(risk),hit=hit,status=stats['status'],success=stats['success'])
    for i,all_views in enumerate(zip(*data)):
        obj=all_views[0]['id'];h=scene['geom'][obj]
        assert all(v['id']==obj for v in all_views) and h['tag'] in ('spoke','hidden')
        vis=sum(v['visible'] for v in all_views);support=sum(v['inside'] for v in all_views)
        samples=sum(v['sampled'] for v in all_views)
        lo=min(v['lower'] for v in all_views);hi=min(v['upper'] for v in all_views)
        if vis:outcome='measured'
        elif samples:outcome='occluded'
        elif lo>1.e-7:outcome='outside'
        elif hi<-1.e-7:outcome='pixel'
        else:outcome='ambiguous'
        clips=sum(v['sampled']-v['visible'] for v in all_views)
        assert 0<=support<=vis<=samples and (vis==0 or lo<1.e-7)
        first=min((a for a,r in enumerate(all_views) if r['visible']),default=-1)
        nearest=min((v['miss'] for v in all_views if v['visible']),default='')
        zi=margin(h,np.zeros(2),30.)
        rec=dict(**common,position=i,obj=obj,radius=h['radius'],y=h['c'][1],zero_clearance=zi,obstructs=int(zi<=0),
                 contact_source=int(hit==obj),visible=vis,retained=support,sampled=samples,occluded=clips,first=first,
                 gap_upper=hi,gap_lower=lo,exposure=outcome,miss=nearest,disc='',parallel='',
                 region='front' if i==0 else 'side')
        if axis is not None:
            rec.update(disc=margin(h,d,30.02+.11*np.linalg.norm(d)),parallel=margin(h,d/.91,30.))
        segments.append(rec)
    assert sum(r['retained'] for r in segments)==sum(x['raw'] for x in f)
    if risk:assert any(s['contact_source'] for s in segments)
    def count(prop):return sum(int(s['exposure']==prop) for s in segments)
    bad=[s for s in segments if s['obstructs']]
    worst=next((r for r in segments if r['contact_source']),{})
    entry=dict(**common,n_seen=count('measured'),n_hidden=count('outside'),n_pixel=count('pixel'),
       n_occluded=count('occluded'),n_other=count('ambiguous'),obstacles=len(segments),axis_blocked=len(bad),
       seen_all=int(all(x['visible'] for x in segments)),all_blockers=int(all(x['visible'] for x in bad)),
       missed_blockers=sum(int(not x['visible']) for x in bad),lost_near=sum(int(not x['retained']) for x in bad),
       missed_front=int(segments[0]['visible']==0),contacts_unseen=int(risk and worst.get('visible')==0),
       reason=worst.get('exposure',''),miss=worst.get('miss',''))
    return entry,segments

def aggregate(records,segments):
    for k in sorted({t['tag'] for t in records}):
        a=[t for t in records if t['tag']==k]
        b=[t for t in segments if t['tag']==k]
        for label in ('all',1,3,7):
            rows=[r for r in a if label=='all' or r['n']==label]
            if not rows:continue
            rods=[r for r in b if label=='all' or r['n']==label]
            critical=[z for z in rods if z['obstructs']]
            sums='success risk n_seen n_hidden n_pixel n_occluded n_other seen_all missed_blockers lost_near missed_front contacts_unseen'.split()
            exposures=['measured','outside','pixel','occluded','ambiguous']
            r=dict(tag=k,level=label,n=len(rows),rods=len(rods),blockers=len(critical),
                   **{t:sum(x[t] for x in rows) for t in sums})
            for t in exposures:
                r['hit_'+t]=sum(x['reason']==t for x in rows)
                r['blocked_'+t]=sum(x['exposure']==t for x in critical)
            visible=[x['miss'] for x in critical if x['miss']!='']
            r['miss_mm']=mean(visible) if visible else ''
            yield r

def analyze(name):
    cfg,index=check_all(name)
    dest=Path('analysis',name)
    files=['retreat/'+v for v in ('appear.cpp','appear','check.mk','visibility.py','world.py')]
    files+=['audit/arc_guard',str(dest/'summary.lock.json'),'data/'+name+'/index.json','config/arm.json']
    hashes={v:digest(v) for v in files}
    fingerprint=sha(encode(hashes));base=Path('review/exposure',name,fingerprint)
    base.mkdir(exist_ok=True,parents=True)
    lock=(base/'lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    batches=defaultdict(list);rods=[];rows=[]
    for item in index:
        t=item['tag']
        if cfg['methods'][t]['method']=='Retreat' and t!='Masked':batches[item['id']].append(item)
    with Pipe('retreat/appear') as worker:
        for counter,(group,items) in enumerate(sorted(batches.items())):
            file=base/(group+'.json.gz')
            for e in items:assert digest(e['file'])==e['hash']
            w=family(items[0]['set'],group)['scenes']
            verified=sha(encode([fingerprint,items,w]))
            if file.exists():
                x=read(file);assert x['check']==verified and sha(encode(x['body']))==x['hash']
                a,b=x['body']
            else:
                a=[];b=[]
                for e in sorted(items,key=lambda d:d['tag']):
                    obs=read(e['file'])
                    assert len(obs)==len(w)==11
                    for i in range(9):
                        k=dict(id=group,idx=i,n=w[i]['n'],width=w[i]['width'])
                        entry,details=survey(worker,w[i],e['tag'],obs[i],k)
                        b.extend(details);a.append(entry)
                dump(file,dict(check=verified,body=[a,b],hash=sha(encode([a,b]))))
            rows.extend(a);rods.extend(b)
            if counter%4==0:print(stamp(),name,counter+1,'of',len(batches),len(rows),len(rods),flush=True)
    save_csv(dest/'visibility.csv.gz',rows);save_csv(dest/'rods.csv.gz',rods)
    save_csv(dest/'exposure.csv',aggregate(rows,rods))
    dump(dest/'optical_audit.json',dict(inputs=hashes,outputs={k:digest(dest/k) for k in ['visibility.csv.gz','rods.csv.gz','exposure.csv']},
                    episodes=len(rows),frames=sum(v['frames'] for v in rows),rods=len(rods)))
    print('PASS',stamp(),name,len(rows),'trajectories and',len(rods),'rod/trajectory pairs',flush=True)

def small():
    source=read('data/hidden_rod/spec.json')
    ab=plan();rows=[];records=[]
    with Pipe(EXE) as sim,Pipe('retreat/appear') as probe:
        for i,world in enumerate(source['scenes']):
            if not i:continue
            for a in ('Lift','Flat'):
                for j in range(8):
                    k=a+'_%02d'%j
                    req=task_request(dict(methods=ab),k,'',dict(id='hull_982040'),6,world)
                    record=sim(req);validate(record)
                    t,u=survey(probe,world,k,record,dict(id='hull_982040',idx=i,n=1,width=-1))
                    rows.append(t);records.extend(u)
            print(stamp(),i,len(records),flush=True)
    dest=Path('analysis/retreat_pilot')
    save_csv(dest/'optical.csv',records)
    print('PASS',stamp(),'RET01 optics',len(records),flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='small':small()
    else:
        for k in sys.argv[1:]:
            assert k in ['curve_retreat_test','curve_retreat_val'];analyze(k)

