#!/usr/bin/python3
"""Reconstruct the fitting rule independently with constrained elimination and SVD."""
from pathlib import Path
import sys,math,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from equivalence import *
import numpy as np
from scipy.spatial.transform import Rotation
I=np.eye(5)
# Direct integral of the product of rotations on each material interval.
def points(q,s):
    y0=np.array([0.,-470+s,0.]);R=np.eye(3);a=[]
    for alpha,beta in np.reshape(q,(5,2)):
        w=np.array([beta,0.,alpha]);ang=np.linalg.norm(w)
        M=Rotation.from_rotvec(w).apply(np.eye(3)).T
        h=np.arange(1,5,dtype=float)[:,None]/4
        p=88*h*np.sinc(ang*h/np.pi)
        b=(44*h*h)*np.sinc(ang*h/(2*np.pi))**2
        v=y0 + p*R[:,1]+b*(R@np.cross(w,np.array([0.,1.,0.])))
        y0=v[-1].copy();R=R@M;a.extend(v)
    return np.array(a)
def matrix():
    z=np.zeros((20,5))
    for row in range(20):
        for j in range(5):
            # Integral of angular slope 0, then linear, then constant.
            a=(row+1)/4.-j
            if a>0:z[row,j]=88*(a*a/2 if a<=1 else a-.5)
    return z
A=matrix()
def independent(tick,history,target,s,fit):
    q0=np.asarray(tick['q']).reshape(5,2)*[-1.,1.]
    z=q0.copy();x=np.asarray(history)
    h=np.r_[A[:19],fit['curve']*I,fit['movement']*I]
    mat=h[:,:4]-h[:,4:]*A[19,:4]/A[19,4]
    for k in range(fit['passes']):
        p=points(z*[-1.,1.],s)
        ref=np.stack([np.interp(p[:-1,1],x[:,1],x[:,j]) for j in [0,2]],axis=1)
        Y=np.r_[ref-p[:-1][:,[0,2]]+A[:19]@z,np.zeros_like(q0),fit['movement']*q0]
        tip=target-p[-1,[0,2]]+A[19]@z
        q=np.linalg.lstsq(mat,Y-h[:,4:]*tip/A[19,4],rcond=None)[0]
        z=np.r_[q,((tip-A[19,:4]@q)/A[19,4])[None,:]]
    return (z*[-1.,1.]).ravel()[:8]
def untime(x):
    if type(x)==dict:return {k:untime(v) for k,v in x.items() if not k.endswith('_ms')}
    if type(x)==list:return [untime(v) for v in x]
    return x
def run(program='curve/select',extended=False):
    rules=read('config/confirm.json')['batches']['confirm']['methods']
    cases0=[]
    for base in (930000,940000):
        for j in range(4):
            g=read('data/curve_smoke/'+('port' if base==930000 else 'coil')+'_'+str(base+j)+'.json.gz')
            cases0.append(g['scenes'][(j*5)%6])
    n=trials=pairs=0;dmax=qmax=0.
    with Pipe(program) as runner,Pipe('continuum/pcc') as original:
        for i,w in enumerate(cases0):
            for label in ['R2','TBSc','Contour','R4']:
                opt=request(w,rules[label],117871,override=dict(task=dict(smooth_follow=bool(i%2))))
                a=runner(opt);b=original(opt)
                assert untime(a)==untime(b)
                n+=1
            fit=dict(curve=[6,16,26,36][i%4],movement=[10,25][i//4],passes=2)
            def make(label):
                return runner(request(w,rules[label],117871,full=True,override=dict(task=dict(fit=fit))))
            a=make('R2');b=make('H0')
            validate(a);validate(b);pairs+=compare(b,a)['decisions']
            history=[[0,-30,0]]
            for k,t in enumerate(b['steps']):
                h=t['state']
                entries=t.get('plan',{}).get('candidates') or []
                # Validate every result, solve the independent 4-column
                # optimization for a deterministic subset of the endpoints.
                for j,r in enumerate(entries):
                    goal=np.asarray(h['tip'])[::2]+np.array(r['u'])*(r['ds'] or 22)
                    position=np.array(r['end']['tip'])[::2]
                    assert 0<=r['end']['max_deg']<=25.000001
                    dmax=max(dmax,max(abs(goal-position)))
                    if j%7 and j!=t['plan']['chosen']:continue
                    q=independent(h,history,goal,r['end']['feed'],fit)
                    error=np.max(abs(q-r['end']['q'][:8]))
                    qmax=max(error,qmax);trials+=1
                if t.get('execution') and t['plan']['ds']>0:
                    end=t['execution'][-1]
                    if 'stop' not in end:
                        p=end['command']['tip']
                        while history and history[-1][1]>=p[1]-1e-6:history.pop()
                        history.append(p)
            print(stamp(),i,n,pairs,trials,dmax,qmax,flush=True)
        assert qmax<1.e-9 and dmax<1.01e-6 and trials>50
        closed=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
        for label in ('R2','H0','R4','TBSc','Q8','Deep','Contour'):
            w=copy.deepcopy(closed)
            def first():return runner(request(w,rules[label],117871,full=True,one=True,override=dict(task=dict(fit=fit))))['steps'][0]
            t=first()
            w['geom'].append(dict(c=[0,280,0],h=[11,4,12],r=np.eye(3).tolist(),tag='blind',radius=0))
            y=first()
            assert t['seen']==y['seen']==0 and t['range']==y['range'] and t['plan']==y['plan']
        print('PASS',stamp(),n,'baseline trials',pairs,'H0/R2 decisions',trials,'KKT checks, max mm/rad',dmax,qmax,'and hidden-wall checks')
if __name__=='__main__':
    os.chdir(root);run(*sys.argv[1:])

