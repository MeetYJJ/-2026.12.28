#!/usr/bin/python3
"""Verify transparent controls, invisible geometry, and sensitivity to depth loss."""
from worlds import *
from paired_build import without_time
import numpy as np
def sanity(program):
    verify_lock('curve-final')
    params=bases()
    f=read('data/scenes/curve_hull_pilot/hull_982000.json.gz')
    count=0;edits=0;blanks=0
    with Pipe(program) as sim,Pipe('look/sim',cwd=verify('CUR03')[0]) as prior:
        for i,w in enumerate(f['scenes']):
            for name in ('Q8','R2','R4','TBSc','Contour'):
                a=task_request(dict(methods=params),name,'',dict(id='hull_982000'),i,w)
                u=sim(a);v=prior(a)
                validate(u);assert without_time(u)==without_time(v)
                count+=1
            if i>=3 and i!=6:continue
            for mode in ('Hull','Even','Rim'):
                k=setup(mode)
                b=task_request(dict(methods={'a':k}),'a','',dict(id='hull_982000'),0,w)
                y=without_time(sim(dict(b,one=True)))['steps'][0]
                other=without_time(sim(dict(b,one=True,scene=dict(geom=f['scenes'][6]['geom']))))['steps'][0]
                for k in ('state','plan','observation','points'):assert y.get(k)==other.get(k),k
                assert [u['command'] for u in y['execution']]==[u['command'] for u in other['execution']]
                edits+=1
                u=sim(dict(b,policy=dict(b['policy'],mask_peek=True)))
                validate(u)
                assert u['summary']['status']=='stuck' and u['steps'][-1]['plan']['extra']['gate_ok'] is False
                assert all(x['masked'] for x in u['steps'][1:])
                blanks+=1
    print('PASS',stamp(),count,'identical non-time control trajectories,',edits,'invisible replacements,',blanks,'masked no proofs')
if __name__=='__main__':
    os.chdir(root);sanity(sys.argv[1] if len(sys.argv)>1 else 'hull/sim')

