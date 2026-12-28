#!/usr/bin/python3
"""Interventions only. None are used to select a parameter."""
from common import *
def ablations():
    a={'Diag':{},'NoGap':dict(weight=0),'Now':dict(single=True),
       'NoTurn':dict(beta=0),'NoGoal':dict(axis=0),'NoFeed':dict(feed=0),
       'Ray20':dict(score_radius=0),'Ray50':dict(score_radius=0,clip=50),
       'Unlimited':dict(clip=9970),'Positive':dict(positive=True),'Full':dict(only_full=True),'NoTrail':dict(distribute=True),
       'Near40':dict(look=40),'Far140':dict(look=140),'Sparse6':dict(angles=6),'Dense24':dict(angles=24)}
    return {k:dict(method='Diagnostic',**v) for k,v in a.items()}
def variants():
    return dict(base={},
             lowres=dict(sensor=dict(width=32,height=24)),
             hires=dict(sensor=dict(width=128,height=96)),
             thin=dict(sensor=dict(tan_x=.68,tan_z=.51)),
             wide=dict(sensor=dict(tan_x=1.4,tan_z=1.05)),
             pt08=dict(task=dict(cloud_spacing=.8)),pt50=dict(task=dict(cloud_spacing=5.)),
             grid4=dict(sensor=dict(voxel=4)),grid12=dict(sensor=dict(voxel=12)),
             strict=dict(task=dict(map_margin=1.6)),loose=dict(task=dict(map_margin=.2)),
             direct=dict(task=dict(bridges=0)),stroke10=dict(arm=dict(spool_mm=10)),
             stroke12=dict(arm=dict(spool_mm=12)),stroke32=dict(arm=dict(spool_mm=32)),
             move4=dict(arm=dict(spool_move_mm=4)),move12=dict(arm=dict(spool_move_mm=12)),
             turn18=dict(arm=dict(bend_deg=18)),feed16=dict(task=dict(step_mm=16)))
def smoke():
    from equivalence import compare
    with Pipe() as sim,Pipe('bin/generate') as gen:
        h=read('analysis/tune/selected.json')['H0']
        m=ablations()
        totals=dict(pairs=0,decisions=0)
        for key in ('free','sealed','small','mislead','matrix','duct'):
            q=dict(type=key,seed=8009,counts=[1,2,4,6],widths=[70,80,94,112])
            if key=='duct':q.update(seed=9007,counts=[0,3,6,10],widths=[86,96,108,126])
            for w in gen(q)['scenes']:
                b=sim(request(w,dict(h,method='R2')))
                for k in ['Diag','Ray50']:
                    a=sim(request(w,m[k]))
                    c=compare(a,b);totals['pairs']+=1;totals['decisions']+=c['decisions']
            print('equal',key,totals,flush=True)
        for k,p in m.items():
            x=sim(request(w,p,one=True))
            assert x['summary']['attempts']>0
        print('PASS ablations',len(m))
        for k,p in variants().items():
            x=sim(request(w,dict(h,method='R2'),one=True,override=p))
            assert x['summary']['attempts']>0
        print('PASS sensitivity',len(variants()))
if __name__=='__main__':os.chdir(root);smoke()

