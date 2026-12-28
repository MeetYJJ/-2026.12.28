#!/usr/bin/python3
"""Checks on smoke geometries only. Compare the exhaustive controller,
the old release and a Numpy reconstruction from native first returns."""
from pathlib import Path
import sys
import numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('curve','audit')]
from base import *
from check_fit import untime
from equivalence import compare
from depth import rays
def check(sim='look/sim'):
    ref=cfg('confirm')
    n=pruned=decisions=zero=near=cap=charged=0
    err=0.
    base=dict(method='R2',beta=2,feed=12,look=80)
    with Pipe(sim) as runner,Pipe('sight/sim') as prior:
        for b,k in [(930000,'port'),(940000,'coil')]:
            for i in range(4):
                w=read('data/curve_smoke/'+k+'_'+str(b+i)+'.json.gz')['scenes'][(5*i)%6]
                f=dict(curve=6,movement=25,passes=2)
                def trial(law,p=runner,**kw):
                    out=p(request(w,law,178601,override=dict(task=dict(fit=f)),**kw))
                    validate(out);return out
                for lab in ('R2','TBSc','R4','Contour','Sight'):
                    opt=ref[lab] if lab!='Sight' else dict(base,method=lab,far=False,weight=.5)
                    a=trial(opt);c=trial(opt,prior)
                    assert untime(a)==untime(c)
                    n+=1
                x=trial(base)
                def dual(d,loss,top=20):
                    return dict(base,method='Dual',long_mm=d,loss=loss,cap_mm=top)
                z=trial(dual(128,0))
                zero+=compare(x,z)['decisions']
                for d in (128,160):
                    law=dual(d,[.5,1.,2.,4.][i],30 if d==160 and i==2 else 20)
                    z=trial(law);y=trial(dict(law,brute=True))
                    info=compare(y,z);decisions+=info['decisions'];pruned+=info['deferred']
                    full=trial(law,full=True)
                    ledger={}
                    for l,(t,u) in enumerate(zip(z['steps'],y['steps'])):
                        detail=full['steps'][l]
                        o,dd=rays(detail)
                        rng=np.asarray(detail['range'])
                        for pt in o+rng[rng>0,None]*dd[rng>0]:
                            ledger.setdefault(tuple(np.floor(pt/2.6).astype(int)),pt)
                        if 'plan' not in t or t['plan']['status']!='ok':continue
                        v=t['plan'];p=v['terms']
                        assert len(ledger)==t['points']
                        assert all(p[g]==u['plan']['terms'][g] for g in ('near_capped','long_gap','long_cost'))
                        direction=np.array([v['u'][0],1.,v['u'][1]])
                        xyz=np.array(list(ledger.values()))-t['state']['tip']
                        for h,label,upper in [(80,'near_capped',20),(d,'long_gap',85)]:
                            mu=np.clip((xyz@direction)/(direction@direction),0,h)
                            q=np.linalg.norm(xyz-np.outer(mu,direction),axis=1)
                            gap=min(upper,float(min(q))-30.)
                            err=max(err,abs(gap-p[label]))
                            assert abs(gap-p[label])<1.e-8,(l,d,k,gap,p[label])
                            near+=1
                        assert p['near_score']-p['long_cost']==v['score']
                        assert p['long_cost']==law['loss']*min(max(0.,-p['long_gap']),law['cap_mm'])
                        charged+=int(p['long_cost']>0)
                        cap+=int(-p['long_gap']>law['cap_mm'])
                print(stamp(),k,i,n,zero,decisions,pruned,near,err,charged,cap,flush=True)
        w=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
        def first():
            return trial(dual(160,4),one=True,full=True)['steps'][0]
        s=first()
        w['geom'].append(dict(c=[0,280,0],h=[11,4,12],r=[[1,0,0],[0,1,0],[0,0,1]],tag='blind',radius=0))
        u=first()
        assert s['seen']==u['seen']==0 and s['range']==u['range'] and s['plan']==u['plan']
        assert near>100 and err<1e-8 and charged>0
        print('PASS',stamp(),n,'unchanged',zero,'zero-weight',decisions,'exhaustive',pruned,'deferred',near,
            'ray checks',err,'max gap error',charged,'positive costs',cap,'capped and hidden intervention',flush=True)
if __name__=='__main__':
    os.chdir(root);check(*sys.argv[1:])

