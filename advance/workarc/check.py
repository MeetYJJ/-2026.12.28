#!/usr/bin/python3
"""F01 vs PCC adapters, mathematical checks and smoke geometries only."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'curve')]
from base import *
import numpy as np
from scipy.optimize import linprog
from check_fit import untime
def linear(trial='workarc/trial'):
    errors=[];force=0
    with Pipe(trial) as test:
        for i in range(180):
            out=test(dict(curved=(i%8>0),limit=bool(i%3)))
            assert out['optimal'] and out['dual_res']<1.e-7 and out['primal_dual_gap']<1.e-7
            H,y,t=map(np.asarray,(out['lhs'],out['rhs'],out['target']))
            x=np.asarray(out['x'])
            ref=linprog(-t,A_ub=H,b_ub=y,bounds=[(None,None)]*10+[(0,None)],method='revised simplex',options={'tol':1.e-10})
            assert ref.success,(i,ref.message)
            e=[abs(ref.fun+out['v'])/(1+abs(ref.fun)),max(0,-x[10],(H@x-y).max()),out['err']]
            assert max(e[:2])<1.e-6 and e[2]<5.e-6,(i,e)
            errors.append(e);force+=int(out['active']>0)
    assert force>20
    print('PASS',stamp(),len(errors),'LPs,',force,'with active repulsion. Max relative objective, residual, work error',np.max(errors,axis=0),flush=True)
def smoke(exe='workarc/sim'):
    settings=read('look/validation.json')
    P=[cfg('tune')[k+'_00'] for k in ['Work','VisualWork']]
    P+=[cfg('lp_tune')[k+'_03'] for k in ['LPax','LPvis','LPmix']]+[dict(method=k) for k in ['P0','P0F']]
    X=['R2','Dual','Sight','TBSc','Q8','Contour','R4']
    base=[{k:v for k,v in settings[key].items() if k!='options'} for key in X]
    fit=settings['R2']['options']['override']
    assert all(fit==settings[k]['options']['override'] for k in X)
    nt=steps=unchanged=hidden=0
    with Pipe(exe) as test,Pipe('look/sim') as ref:
        def process0(w,d,**kw):
            x=request(w,d,843771,override=fit,**kw)
            a=test(x);validate(a)
            return untime(a),x
        for b,k in [(930000,'port'),(940000,'coil')]:
            for i in range(4):
                w=read('data/curve_smoke/'+k+'_'+str(b+i)+'.json.gz')['scenes'][(i*5)%6]
                for law in base+P:
                    if law in base:
                        a,x=process0(w,law,one=i>0)
                        assert a==untime(ref(x)),(law,k,i)
                        unchanged+=1
                    else:
                        a,_=process0(w,law,one=i>0,full=True)
                        if 'lp' in a['steps'][0]['plan'].get('extra',{}):
                            assert a['steps'][0]['plan']['extra']['lp']['optimal']
                    steps+=len(a['steps']);nt+=1
                print(stamp(),k,i,nt,steps,unchanged,flush=True)
        w=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
        other=copy.deepcopy(w)
        other['geom'].append(dict(c=[0,280,0],h=[11,4,12],r=[[1,0,0],[0,1,0],[0,0,1]],tag='blind',radius=0))
        for law in P+base+[dict(l,rule='ray',tolerance=-1.5) for l in (base[0],P[0],P[3])]:
            s,u=[process0(z,law,one=True,full=True)[0]['steps'][0] for z in (w,other)]
            assert s['seen']==u['seen']==0 and s['range']==u['range'] and s['plan']==u['plan'],law
            hidden+=1
    print('PASS',stamp(),nt,'smoke trajectories',steps,'frames',unchanged,'unchanged vs CUR03',hidden,'hidden geometry checks',flush=True)
if __name__=='__main__':
    os.chdir(root);linear();smoke()

