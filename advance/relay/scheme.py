#!/usr/bin/python3
"""RLY01. Only the camera history may distinguish near-plus-far from far only."""
from pathlib import Path
import sys,os,math,copy,time,statistics
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('scripts','curve','audit')]
from base import *
from inference import *
from copy import deepcopy
os.chdir(root)
LABEL='RLY01'
PROGRAM='relay/steer'
GENERATOR='relay/generator'
ORDER='pairport pairslot pairrod port coil'.split()
NAMES=dict(val='curve_relay_val',test='curve_relay_test',plain='curve_relay_plain',pin='curve_relay_pin')
SIZES=dict(sample=(2600000,3),val=(2610000,24),test=(2620000,120))
TAGS=['D1','Order','Serial','Relay']
CHASE=['R2','TBSc','Contour','VisualWork']
def distributions(k):
    if k=='plain':
        return dict(version='F01',generator='bin/unfiltered',design=[dict(type='plain',start=2630000,size=160)])
    if k=='pin':
        return dict(version=LABEL,generator=GENERATOR,design=[dict(type=t,start=2640000+1000*i,size=80) for i,t in enumerate(('slotpin','rodpin'))])
    s,n=SIZES[k]
    rows=[dict(type=t,start=s+1000*i,size=n) for i,t in enumerate(ORDER)]
    rows[3].update(counts=[2,5],widths=[68,76,84,94])
    rows[4].update(counts=[2,8],widths=[82,92,100,110])
    return dict(version=LABEL,generator=GENERATOR,design=rows)
def profiles(name=None,short=False):
    assert read('analysis/curve_transit_val/choice.json')['selection']=='D1'
    assert read('analysis/corridor/selection.json')['chosen']=='Dense'
    d=cfg('curve_transit_val')['D1']
    v=read('analysis/curve_val/selection.json')['methods']
    w=read('workarc/controllers.json')['methods']
    assert d['controller']=={k:x for k,x in v['Dual'].items() if k!='options'} and v['R2']==w['Active']
    assert d['method']=='Transit' and d['thin'] and d['ring']==30 and d['phase']==0
    def gate(auto,stagger,four=False):
        return dict(d,relay=dict(auto=auto,stagger=stagger,four=four))
    p=dict(D1=d,Order=gate(False,True),Serial=gate(True,False),Relay=gate(True,True),
           Dual=v['Dual'],R2=w['Active'])
    if name is None:return p
    assert name in ('Serial','Relay')
    if short:p={k:p[k] for k in ('D1',name,'Dual','R2')}
    else:p['Four']=gate(False,True,True)
    for k in CHASE:
        x=w['Active' if k=='R2' else k]
        p[k]=x
        ctl=deepcopy(x);assert ctl.pop('options')==v['Dual']['options']
        p['S'+k]=dict(p[name],controller=ctl)
    p['Dense']=cfg('curve_corridor_val')['Dense']
    p['SDense']=dict(p[name],controller=dict(d['controller'],rule='dense',tolerance=-1.5))
    assert len(set(map(encode,p.values())))==len(p)==(13 if short else 16)
    return p
def select_automatic(values):
    a,b=values['Serial'],values['Relay']
    n=a['episodes']
    assert n==b['episodes']==960
    gain=b['success']-a['success'];dr=b['risk']-a['risk']
    take=(gain*100>=n*3 and dr*100<=n) or (gain*100>=-n and dr*100<=-n)
    ref='Relay' if take else 'Serial'
    qualified={k:100*(values[ref]['success']-values[k]['success'])>=3*n and
                  100*(values[ref]['risk']-values[k]['risk'])<=n for k in ['D1','Dual']}
    return dict(choice=ref,validation=values,order_gain=gain,order_risk=dr,qualification=qualified,
                qualified=all(qualified.values()),methods=profiles(ref),edge=profiles(ref,True),
                primary=primary_keys(ref))
def primary_keys(ref):
    assert ref in ['Relay','Serial']
    alt=['D1','Dual']+(['Order'] if ref=='Relay' else [])
    return alt+['S'+k for k in CHASE]
def original(f):
    return dict(version=LABEL,program=PROGRAM,methods=f,set='curve_relay_sample')
def choices():
    return read('analysis/curve_relay_val/decision.json')
def setup(k):
    if k=='val':p=profiles()
    else:
        x=choices()
        p=profiles(x['choice'],k!='test')
        assert p==x['methods' if k=='test' else 'edge']
    return experiment(p,vers=LABEL,split=NAMES[k],program=PROGRAM)

