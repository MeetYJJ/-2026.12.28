#!/usr/bin/python3
"""Analytical poses, loss of visibility, feasibility and counterexample reprobes."""
from world import *
from prove_arcs import trial
from math import dist
import controls
def state(frame):
    c=frame['state']['cam']
    return c['p'][0],c['p'][2],*c['f'],*c['up']
def match(x,y,strict=True):
    assert x['method']['picker']=='Lift' and y['method']['picker']=='Flat'
    for k in ('phase','tilt'):assert x['method'][k]==y['method'][k]
    a=x['steps'];b=y['steps'];limit=min(9,len(a),len(b));rows=[]
    for k in range(limit):
        if k:
            p=a[k-1]['plan']
            if p['chosen']<0:break
            h=p['terms']['shortening']
        else:h=0.
        ca,cb=(r[k]['state']['cam'] for r in [a,b])
        err=dist(state(a[k]),state(b[k]))
        offset=cb['p'][1]-ca['p'][1]
        err=max(err,abs(offset-h))
        assert err<1.e-7,(err,k)
        z=[r[k]['plan']['extra'] for r in (a,b)]
        rows.append(dict(frame=k,lens_gap=h,err=err,
                           x=ca['p'][0],z=ca['p'][2],ya=ca['p'][1],yb=cb['p'][1],
                           raw_lift=z[0]['near_frame'],raw_flat=z[1]['near_frame']))
    if strict:assert len(rows)==9
    return rows
def side_by_side():
    verify_lock('retreat-plan');verify_lock('hull-blind')
    src=read('data/hidden_rod/spec.json')
    data=[];summary=[]
    folder=Path('analysis/retreat_pilot')
    with Pipe(EXE) as sim,Pipe('audit/arc_guard') as guard:
        for j,scene in enumerate(src['scenes']):
            for i in range(8):
                prog={k:picker(k,i) for k in ('Lift','Flat')}
                out={k:sim(task_request(dict(methods=prog),k,'',dict(id='hull_982040'),6,scene)) for k in prog}
                for k,record in out.items():
                    validate(record)
                    stats=primary(record);s=record['summary']['status']
                    z=guard(dict(geom=scene['geom'],items=[trial(record)]))[0]
                    assert not z['unproved'] and z['contact']==int(s=='contact') and z['uncertified']==int(s=='uncertified')
                    if j==0:assert s=='success',(j,i,k,s)
                    seen=[u['plan']['extra']['near_frame'] for u in record['steps'][:9]]
                    item=dict(idx=j,number=i,tag=k,status=s,seen=sum(seen),frames=sum(r>0 for r in seen),
                               q=stats['q_motion'],cords=stats['sum_abs_spool'],maximum=stats['max_deg'],
                               feed=stats['feed'],lens=record['steps'][8]['plan']['extra'].get('axis',[]))
                    summary.append(item)
                    if j==4:print('JOINT',item,flush=True)
                f=match(out['Lift'],out['Flat'])
                data.extend(dict(idx=j,number=i,**z) for z in f)
                if j==0:
                    req=task_request(dict(methods=prog),'Lift','',dict(id='hull_982040'),6,src['scenes'][4])
                    clear_req=task_request(dict(methods=prog),'Lift','',dict(id='hull_982040'),6,scene)
                    def before(f):
                        # Only these three fields are execution-monitor probes.
                        y=without_time(f['steps'][0])
                        for command in y['execution']:
                            for code in ('lower','sample','queries'):del command[code]
                        return y
                    blocked=sim(dict(req,one=True,full=True))
                    clear=sim(dict(clear_req,one=True,full=True))
                    assert before(blocked)==before(clear) and len(before(clear)['range'])==3072
            print(stamp(),j,len(data),len(summary),flush=True)
    save_csv(folder/'probes.csv',data);save_csv(folder/'outcomes.csv',summary)
    print('PASS',stamp(),'RET01 80 checked trajectories, 8 hidden changes,',
          len(data),'poses, max residual',max(r['err'] for r in data),flush=True)
def compare():
    controls.sanity(EXE)
    spec=read('data/hidden_rod/spec.json')
    with Pipe(EXE) as sim:
        q=plan();seen=0
        for t,params in q.items():
            req=task_request(dict(methods=q),t,'',dict(id='hull_982040'),6,spec['scenes'][0])
            a=sim(req);validate(a)
            assert a['summary']['success']==1 and a['summary']['looks']==8
            c=sim(dict(req,policy=dict(req['policy'],mask_peek=True)));validate(c)
            assert c['summary']['success']==1 and all(x['masked'] for x in c['steps'][1:9])
            for x,y in zip(a['steps'][:9],c['steps'][:9]):assert x['state']==y['state']
            seen+=1
        print('PASS',stamp(),'RET01 all',seen,'open runs and 40 mask controls',flush=True)
if __name__=='__main__':
    os.chdir(root)
    side_by_side()
    compare()

