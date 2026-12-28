#!/usr/bin/python3
"""Check continuous switch against a closed form expression and repeat at 3 densities."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
import math
from scipy.optimize import brentq
base=Path('analysis/mechanisms')
def truth(t):
    a=abs(.125*(2*t-1))
    # The final cap centre is the point furthest into the plate in y.
    # The closest centreline point occurs where the x-distance to the
    # box is smallest under the y-constraint, or just before it.
    # Independent minimization by clipping each coordinate breakpoint.
    # In the previous four links y<=80 (p4.y=80).
    dx=math.sin(a);dy=math.cos(a)
    pieces={0.,88.,86./dy}
    if dx>0:pieces.add(.8/dx)
    pieces.add((.8*dx+86*dy)/(dx**2+dy**2))
    def f(l):
        return math.sqrt(max(0,l*dx-.8)**2+max(0,86-l*dy)**2+29.3**2)-30
    return min(f(l) for l in pieces if 0<=l<=88)
def table():
    assert read('config/arm.json')['arm']['base']==[0,-470,0]
    assert 80==-470+198+4*88
    records=[];vis=[];raw=[];sweeps=[]
    origin=brentq(truth,0,.5,xtol=1.e-15)
    for density in [1,2,4]:
        print(stamp(),'density',density,flush=True)
        p=Path('data/extensions')/('switch_%d.json.gz'%density)
        obs=json.loads(subprocess.check_output(['audit/edge_probe',str(density),'128']))
        # All trials are deterministic. A mismatch is a hard error.
        if p.exists():assert read(p)==obs
        else:dump(p,obs)
        if density==1 and Path('review/switch.json').exists():assert read('review/switch.json')==obs
        assert abs(obs['history'][-1]['gap']-truth(0))<1.e-10
        assert obs['drive']=='ok' and obs['endpoint_slew']<=7
        assert len(obs['history'])==10
        assert all(x['lower']>0 for x in obs['history'])
        err=max(abs(v['real']-truth(v['t'])) for v in obs['linear'])
        assert err<1.e-10
        assert len(obs['linear'])==1001
        raw.extend(dict(scale=density,**r) for r in obs['linear'])
        for v in obs['sweep']:
            assert v['previous']<origin<=v['hit'] and not v['uncertain']
            sweeps.append(dict(scale=density,analytic=origin,**v))
        for j,v in enumerate(obs['history']):
            vis.append(dict(scale=density,j=j,hits=v['hits'],known=v['known'],gap=v['gap'],cert=v['lower']))
        for mode in ['full','single']:
            o=obs[mode];c=o['counts']
            rec=dict(scale=density,mode=mode,n=len(o['trials']),direct=sum(x['direct'] for x in o['trials']),
                 **{k:c.get(k,0) for k in ['arrived','contact','uncertified','no_endpoint','path_budget']})
            assert sum(rec[k] for k in c)==128==rec['n']
            assert all(z.get('lower_mm',1)>0 for z in o['trials'] if z['status']=='arrived')
            e=o['examples'][o['trials'][0]['status']]
            rec.update(points=e['map_size'],margin=e['margin'],left=e['G0'],middle=e['Gmid'],right=e['G1'],
                       first=o['trials'][0]['status'],known_rays=sum(t['hits'] for t in obs['history'][(-1 if mode=='single' else 0):]),
                       max_abs_error=err,file=p.as_posix(),sha=digest(p))
            print(rec,flush=True);records.append(rec)
    save_csv(base/'edge_cases.csv',records);save_csv(base/'edge_frames.csv',vis)
    save_csv(base/'edge_profile.csv',raw);save_csv(base/'edge_resolution.csv',sweeps)
    print('PASS independent analytic envelope',origin)
if __name__=='__main__':
    os.chdir(root);table()

