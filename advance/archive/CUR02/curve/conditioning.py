#!/usr/bin/python3
"""Independent, planar near-axis counterexample. No access to scene or strategy data."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import save_csv,root,read
import numpy as np
def run():
    cfg=read('config/arm.json')['arm']
    L=cfg['length'];u=math.pi/180
    def x(h,b):
        return L*(math.sin(h+b*.5)*(math.sin(.5*b)/(.5*b) if b else 1.))
    output=[]
    for j in (1,2,3,4):
        for amplitude in (.001,.125,.25,.5,1.,2.,3.,4.,4.5,4.75,5.,5.5,6.,7.):
            tip=[amplitude*int(no==j) for no in range(6)]
            for law in ('bar','arc'):
                tang=pos=tan0=0.
                for i,goal in enumerate(tip[1:],1):
                    slope=(goal-tip[i-1])/L
                    linear=slope if law=='bar' else 2*slope-tan0
                    dq=linear-tan0
                    tan0=linear
                    if law=='bar':
                        q=math.asin(slope)-tang
                        pos+=L*math.sin(tang+q)
                    else:
                        a,b=-1.,1.
                        assert x(tang,a)<goal-pos<x(tang,b)
                        for _ in range(70):
                            mid=(a+b)*.5
                            if x(tang,mid)>goal-pos:b=mid
                            else:a=mid
                        q=(a+b)*.5;pos+=x(tang,q)
                    assert abs(pos-goal)<1e-10
                    if amplitude==.001:assert abs(q-dq)<1e-9
                    tang+=q
                    output.append(dict(station=j,amplitude=amplitude,law=law,section=i,target=goal,
                                       angle=q/u,limit=int(abs(q/u)>cfg['bend_deg']),linear=dq/u,
                                       recovered=pos,tangent=tang/u))
    save_csv('analysis/mechanisms/curvature_propagation.csv',output)
    for law in ('bar','arc'):
        v=[k['angle'] for k in output if k['station']==1 and k['law']==law and k['amplitude']==5]
        print(law,*v)
        assert (max(map(abs,v))>25)==(law=='arc')
    def build(t,j):
        return L*.5*((np.maximum(0,t-j))**2-(np.maximum(0,t-j-1))**2)
    a=build(np.arange(1.,6.)[:,None],np.arange(0.,5.))
    b=np.maximum(0,(np.arange(1.,6.)[:,None]-np.arange(0.,5.))*L)
    for k,mat in [('arc',a),('bar',b)]:
        for j in range(1,5):
            target=.001*(np.arange(1,6)==j)
            recovered=np.array([r['linear']*u for r in output if r['law']==k and r['station']==j and r['amplitude']==.001])
            assert np.max(abs(mat@recovered-target))<1.e-12
        print(k,'condition number',np.linalg.cond(mat),'singular values',np.linalg.svd(mat,compute_uv=False))
    print('PASS',len(output),'planar inversions with known targets')
if __name__=='__main__':
    import os
    os.chdir(root)
    run()

