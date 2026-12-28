#!/usr/bin/python3
"""Design and validation changes, independent of any held-out data."""
from pathlib import Path
import os,sys,copy
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('swing','relay','scripts','curve','audit/accurate','audit')]
from base import *
from inference import checked,Paired,boot_weights,holm,permutations,B,P,BOOT,SIGN
import numpy as np
os.chdir(root)
sys.path.insert(0,str(root))
LABEL='SWP01'
PROGRAM='swing/pilot'
GENERATOR='swing/generator'
ORDER='pairport pairslot pairrod port coil slot rail'.split()
NAMES={k:'curve_swing_'+k for k in ('dev','val','test','twin','pin')}
SIZES=dict(sample=(3000000,2),dev=(3010000,8),val=(3020000,24),test=(3030000,96))
GATES=['Serial','Relay','Fan','FanR','Slide','SlideR','Bend','BendR']
CHASE=['R2','TBSc','Contour','VisualWork']
BASIC=['D1','Dual']
def distributions(k):
    if k in ['twin','pin']:
        start,n,f=(3040000,40,['doubleSlot','doubleRod']) if k=='twin' else (3050000,80,['slotpin','rodpin'])
        rows=[dict(type=t,start=start+1000*i,size=n) for i,t in enumerate(f)]
    else:
        s,n=SIZES[k]
        rows=[dict(type=t,start=s+1000*i,size=n) for i,t in enumerate(ORDER)]
        rows[3].update(counts=[2,5],widths=[68,76,84,94])
        rows[4].update(counts=[2,8],widths=[82,92,100,110])
        for i in [5,6]:rows[i].update(counts=[2,6],widths=[66,72,78,84])
        if k=='sample':
            rows += [dict(type=t,start=3007000+1000*i,size=n) for i,t in enumerate(('doubleSlot','doubleRod','slotpin','rodpin'))]
    return dict(version=LABEL,generator=GENERATOR,design=rows)
def sil():
    return read('analysis/curve_sil_val/decision.json')['choice']
def state(g):
    i=GATES.index(g)
    return dict(fan=bool(i&2),slide=bool(i&4),stagger=bool(i&1),open=False,revoke=False)
def fleet(ref=None,small=False,look=None):
    a=cfg('curve_relay_val')
    d=a['D1']
    assert d['method']=='Transit' and d['thin'] and not d['reserve']
    p={g:a[g] if g in ['Serial','Relay'] else dict(d,swing=state(g)) for g in GATES}
    p.update({k:a[k] for k in BASIC})
    if ref is not None:
        x=state(ref)
        p['Open']=dict(d,swing=dict(x,slide=True,open=True))
        p['Revoke']=dict(d,swing=dict(x,revoke=True))
        u=cfg('curve_sil_dev')
        for tag in CHASE+['R4']:
            p[tag]=u[tag]
        for tag in CHASE:
            controller=copy.deepcopy(p[tag])
            opt=controller.pop('options')
            opt['override']['task']['fit'].setdefault('anchor',False)
            assert opt==d['options']
            p['S'+tag]=dict(p[ref],controller=controller)
        scan=sil() if look is None else look
        assert scan in ['Vertical','Pair','Adjust']
        p['SIL']=cfg('curve_sil_val')[scan]
        assert len(p)==22
        if small:p={k:p[k] for k in dict.fromkeys(['D1','Serial',ref,'Fan','Bend','Revoke','Open','Dual','R2','SIL']+['S'+c for c in CHASE])}
    assert len(set(map(encode,p.values())))==len(p)
    return p
def primary_keys(ref):
    return (['Serial'] if ref!='Serial' else [])+['D1','Dual','SIL']+['S'+tag for tag in CHASE]
def choose(values,look=None):
    assert set(values)==set(GATES+BASIC)
    n=1344
    assert all(u['episodes']==n for u in values.values())
    i=0;fail=0;changes=[]
    def dif(t,r,field):return values[t][field]-values[r][field]
    for feature,b in zip(['fan','slide','stagger'],[2,4,1]):
        if fail==2:break
        ref=GATES[i];proposed=GATES[i+b]
        s=dif(proposed,ref,'success');r=dif(proposed,ref,'risk')
        take=(s*100>=3*n and r*100<=n) or (r*100<=-n and s*100>=-n)
        changes.append(dict(current=ref,test=proposed,feature=feature,success=s,risk=r,replace=take))
        if take:i+=b;fail=0
        else:fail+=1
    ref=GATES[i]
    qual={t:100*dif(ref,t,'success')>=3*n and 100*dif(ref,t,'risk')<=n for t in BASIC}
    view=sil() if look is None else look
    return dict(choice=ref,validation=values,changes=changes,qualification=qual,qualified=all(qual.values()),
        sil=view,methods=fleet(ref,look=view),edge=fleet(ref,True,view),primary=primary_keys(ref))
def registry():
    return dict(spec={k:distributions(k) for k in NAMES},development=fleet(),validation=fleet(),sil=sil(),
                options={k:dict(test=fleet(k),edge=fleet(k,True),primary=primary_keys(k)) for k in GATES})
def choices():
    return read('analysis/curve_swing_val/decision.json')
def setup(k):
    if k in ['dev','val']:p=fleet()
    else:
        x=choices()
        p=fleet(x['choice'],k!='test')
        assert p==x['methods' if k=='test' else 'edge']
    return experiment(p,vers=LABEL,split=NAMES[k],program=PROGRAM)

