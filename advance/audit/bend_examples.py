#!/usr/bin/python3
"""Check the constructed counterexamples with explicit projections and polynomial extrema."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'corridor'))
from examples import *
from numpy.polynomial import Polynomial
def direct_minimum(x,y,z):
    d=(Polynomial([0,.00493*40,-.00493/2])-x)**2+Polynomial([-y,1])**2+z*z
    values=[(d(t),t) for t in (0.,80.)]
    for t in d.deriv().roots():
        if np.isreal(t) and 0<=float(t.real)<=80:
            values.append((d(t.real),float(t.real)))
    sq,t=min(values)
    return math.sqrt(sq),t
def inspect():
    rows=[];details=[]
    extra=[np.r_[r*math.cos(t),1.,r*math.sin(t)] for r in (.235,.47,.705,.94) for t in np.arange(64)*math.pi/32]
    with Pipe('corridor/fixture') as simulate:
        for case,(pts,axis) in natural_controls().items():
            if case not in ('misaligned','bend'):continue
            got=simulate(dict(cloud=pts.tolist(),echo=True,p=[0,0,0],h=80))
            cloud=np.array(got['cloud'])
            bank={'ray':rays(),'new':extra}
            if case=='misaligned':
                bank.update(known=[axis],discovered=[np.insert(got['line']['line']['open'],1,1.)])
            best={}
            for method,items in bank.items():
                records=[]
                for j,v in enumerate(items):
                    d=measure(cloud,v)
                    records.append(d)
                    rows.append(dict(case=case,method=method,i=j,vx=v[0],vz=v[2],returns=d,source=measure(pts,v)))
                best[method]=max(records)
            assert best['ray']<28.5 and best['new']<28.5
            if case=='misaligned':
                assert abs(best['known']-30.15)<1.e-10 and 28.5<best['discovered']<30.
                d=measure(pts,axis)
            else:
                first=min(direct_minimum(*q) for q in pts if q[1]==40.)
                last=min(direct_minimum(*q) for q in pts if q[1]==80.)
                assert abs(first[0]-30.02)<1.e-10
                assert last[0]>=30.61/math.hypot(1,40*.00493)>30.
                d,t=min(first,last)
            line=got['line']
            details.append(dict(case=case,raw=len(pts),pts=len(cloud),ray=best['ray'],more=best['new'],
              line=line['line']['reason'],arc=(got['arc'].get('arc') or got['arc']['line'])['reason'],
              nodes=line['line']['nodes'],found=best.get('discovered',''),max_bound=max([v['U'] for v in line.get('cells',[])],default=''),
              minimum=d,curve_at=t if case=='bend' else '',last=last[0] if case=='bend' else ''))
    save_csv('analysis/corridor/exact.csv',details)
    save_csv('analysis/corridor/angles.csv',rows)
    print('PASS',stamp(),len(rows),'sampled lines and path witnesses',flush=True)
if __name__=='__main__':
    os.chdir(root);inspect()
