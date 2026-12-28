#!/usr/bin/python3
"""SIL01, one immutable entry profile per comparison."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('curve','scripts','audit')]
from base import *
from inference import checked,Paired,boot_weights,holm,permutations,B,P,BOOT,SIGN
import numpy as np
os.chdir(root)
LABEL='SIL01'
PROGRAM='sil/controller'
NAME={k:'curve_sil_'+k for k in ('dev','val','test','frames','usual')}
PHASES=['Vertical','Pair','Adjust']
CHASE=['R2','TBSc','Contour','VisualWork']
STOCK=CHASE+['R4','Dual']
def design_sil(k):
    if k=='usual':return dict(version='CUR01',generator='curve/generator',design=[
        dict(type='port',start=2850000,size=80,counts=[2,5],widths=[68,76,94]),
        dict(type='coil',start=2851000,size=80,counts=[2,8],widths=[82,92,110])])
    if k in ('frames','debug'):
        b,m=(2840000,96) if k=='frames' else (2800000,6)
        return dict(version=LABEL,generator='sil/generator',design=[
           dict(type=h,start=b+1000*i,size=m,counts=[1,4,8],widths=[66,74,86])
           for i,h in enumerate(('frame','barred'))])
    b,m={'dev':(2810000,12),'val':(2820000,48),'test':(2830000,200),'original':(2802000,3)}[k]
    return dict(version='CLR01',generator='area/generator',design=[
           dict(type=h,start=b+1000*i,size=m,counts=[2,6],widths=[66,72,84]) for i,h in enumerate(('slot','rail'))])
def profiles(k,ref=None):
    v=read('analysis/curve_val/selection.json')['methods']
    a=cfg('curve_slots')
    for name in STOCK:
        if name in a and name in v:assert a[name]==v[name]
    stock={tag:copy.deepcopy(a.get(tag,v.get(tag))) for tag in STOCK}
    assert stock['R4']['method']=='R4' and stock['Dual']['long_mm']==128
    opt=stock['Dual']['options']
    assert all(t['options']==opt for t in stock.values())
    def compact(tag):return {a:x for a,x in stock[tag].items() if a!='options'}
    def initial(scan,rear='Dual',**kw):
        return dict(method='Survey',options=opt,scan=scan,advice=compact('Dual'),rear=compact(rear),**kw)
    bank={t:initial(t) for t in PHASES+['Horizontal','Reset']}
    bank.update(Dual=stock['Dual'],VMute=initial('Vertical',mask_peek=True),PMute=initial('Pair',mask_peek=True))
    if k=='val':return bank
    bank.update(stock)
    bank.update({t:initial(t) for t in ['FixedAim','Draw','One','Four']})
    assert len(bank)==17
    if k=='dev':return bank
    assert ref in PHASES
    bank['Masked']=initial(ref,mask_peek=True,last_only=True)
    bank.update({'S'+t:initial(ref,t) for t in CHASE})
    assert len(bank)==len(set(map(encode,bank.values())))==22
    return bank
def selected():
    return read('analysis/'+NAME['val']+'/decision.json')
def contrasts(ref):
    assert ref in PHASES
    keys={k:'risk' for k in ['Dual','Reset','Masked','R4','TBSc']+(['Vertical'] if ref!='Vertical' else [])}
    keys.update({'S'+k:'success' for k in CHASE[1:]})
    return keys
def scheme(k):
    ref=None if k in ['dev','val'] else selected()['choice']
    p=profiles(k,ref)
    if ref:assert p==selected()['methods']
    return experiment(p,vers=LABEL,split=NAME[k],program=PROGRAM)
def pref(a,b,n):
    x=a['success']-b['success'];r=a['risk']-b['risk']
    return dict(new_success=x,new_risk=r,replace=((100*x>=3*n and r*100<=n) or (r*100<=-n and x*100>=-n)))
def decide_sil(nums):
    n=576
    assert all(v['episodes']==n for v in nums.values())
    incumbent=PHASES[0];journal=[]
    for target in PHASES[1:]:
        rule=pref(nums[target],nums[incumbent],n)
        journal.append(dict(ref=incumbent,candidate=target,**rule))
        if rule['replace']:incumbent=target
    d=pref(nums[incumbent],nums['Dual'],n)
    return dict(choice=incumbent,order=journal,numbers=nums,methods=profiles('test',incumbent),
        primary=contrasts(incumbent),qualified=(100*d['new_success']>=-n and 100*d['new_risk']<=-n))
def ledger():
    return dict(splits={k:design_sil(k) for k in NAME},dev=profiles('dev'),validation=profiles('val'),
        final={r:dict(methods=profiles('test',r),contrasts=contrasts(r)) for r in PHASES})

