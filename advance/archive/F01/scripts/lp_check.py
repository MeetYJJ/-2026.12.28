#!/usr/bin/python3
import os,sys
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
from common import *
import numpy as np
from scipy.optimize import linprog
def main():
    os.chdir(root);rand=np.random.RandomState(2200402)
    a,b,c,p=[],[],[],[]
    with Pipe('bin/test_lp') as test:
        for i in range(512):
            if i<80:
                t=rand.normal(size=11)
                H=np.vstack([np.eye(11),-np.eye(11),rand.normal(size=(18,11))])
                y=rand.uniform(.15,1.,len(H))
                if i%3==0:y[22:28]=0
                item=dict(target=t.tolist(),rows=[[h.tolist(),d] for h,d in zip(H,y)])
            else:item=dict(type=int(i>=90))
            d=test(item)
            H,y,t=map(np.array,[d['lhs'],d['rhs'],d['target']])
            x=np.array(d['x']);assert d['optimal'] and d['rc']<1e-7, (i,d['res'],d['dual_res'],d['primal_dual_gap'],d['pivots'])
            high=H.dot(x)-y
            assert d["dual_res"]<1e-7 and d["primal_dual_gap"]<1e-7
            ref=linprog(-t,A_ub=H,b_ub=y,bounds=[(None,None)]*10+[(0,None)],method='revised simplex',options={'tol':1.e-10})
            if not ref.success:raise ValueError((i,ref.message))
            a.append(max(0.,high.max(),-x[10]));b.append(abs(d['v']+ref.fun))
            c.append(b[-1]/(1+abs(ref.fun)));p.append(d['pivots'])
    print('random, degenerate, posture-dependent LPs',len(a),'max infeasibility',max(a),
          'max abs. objective error',max(b),'scaled error',max(c),'pivots',min(p),max(p))
    assert max(a)<1e-6 and max(c)<1e-5
    print('PASS independent scipy revised simplex comparison')
if __name__=='__main__':main()
