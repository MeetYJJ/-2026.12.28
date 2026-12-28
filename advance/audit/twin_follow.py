#!/usr/bin/python3
from twins import *
root2=Path('data/twin_follow')
def verify_lattice(v):
    u=np.array(v['extra']['speed'])
    d=v['extra']['step']
    choices=[np.zeros(2)]
    for speed in ((.16,.32,.51,.78) if d else (.32,.78)):
        for k in range(12):
            phi=2*math.pi*k/12
            choices.append(speed*np.array([math.cos(phi),math.sin(phi)]))
    assert min(np.linalg.norm(u-c) for c in choices)<1e-12
def run():
    table=[];history=[]
    with Pipe('audit/twin_follow') as ops,Pipe('audit/guard') as guard:
        for active,blank in [(False,False),(True,True),(True,False)]:
            for side in [1,-1]:
                key=('mask' if blank else 'peek' if active else 'fixed')+('_pos' if side>0 else '_neg')
                p=dict(method=key,active=active,mask_peek=blank,side=side)
                world=[]
                for name,q in [('right',1),('left',-1)]:
                    scene=wall(q)
                    ask=request(scene,p,t0,full=True)
                    obs=ops(ask);world.append(obs)
                    file=root2/key/(name+'.json.gz')
                    if file.exists():
                        saved=read(file);assert ask==saved['input']
                        subset(obs,saved['episode']);subset(saved['episode'],obs)
                    else:dump(file,dict(input=ask,episode=obs))
                    s=obs['summary'];r=obs['steps'];reason=''
                    a=guard(dict(geom=scene['geom'],items=[dict(summary=s,steps=[
                        dict(state=t['state'],execution=t.get('execution',[])) for t in r])]))[0]
                    assert a['unproved']==0 and a['contact']==int(s['status']=='contact')
                    for tick,t in enumerate(r):
                        v=t['state'];validate_state(v,False)
                        plan=t.get('plan')
                        if plan:
                            verify_lattice(plan)
                            if plan['chosen']==-1:reason=','.join(k for k,z in plan['reasons'].items() if z)
                        history.append(dict(key=key,wall=name,tick=tick,feed=v['feed'],x=v['tip'][0],y=v['tip'][1],z=v['tip'][2],
                            max_deg=v['max_deg'],spool=v['peak_mm'],step=plan['extra']['step'] if plan else '',
                            u=plan['extra']['speed'][0] if plan else '',v=plan['extra']['speed'][1] if plan else '',
                            near=sum(d>0 and d<30 for d in t['range']),seen=t['seen'],reason=reason))
                    outcome=dict(key=key,wall=name,status=s['status'],why=reason,frames=s['frames'],looks=s['looks'],
                        y=s['y'],peak_mm=a['wire'],max_deg=a['max_deg'],lower=a['lower_mm'],file=str(file),sha=digest(file))
                    table.append(outcome)
                    print(key,name,s['status'],reason,s['frames'],r[-1]['state']['feed'],round(s['y'],3),flush=True)
                assert actions(world[0])==actions(world[1])
                assert world[0]['steps'][0]['range']==world[1]['steps'][0]['range']
    save_csv('analysis/mechanisms/twin_follow.csv',table)
    save_csv('analysis/mechanisms/twin_poses.csv',history)
    print('PASS attempted',len(table),'interventions')
if __name__=='__main__':os.chdir(root);run()

