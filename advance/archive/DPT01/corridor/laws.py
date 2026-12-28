#!/usr/bin/python3
"""Fixed distributions and unchanged base controls."""
from pathlib import Path
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('scripts','curve','stop')]
from base import *
algos=('Ray','Dense','Line','Arc','Cover')
controls=('Dual','TBSc','Contour','VisualWork')
Y='YLD01'
exe='corridor/choose'
def worlds(split):
    assert split in ('val','test')
    n,seed=(48,2300000) if split=='val' else (200,2330000)
    return {'curve_corridor_'+split:dict(version='CUR01',generator='curve/generator',design=design(seed-930000,n)),
            'curve_direct_'+split:dict(version='F01',generator='bin/unfiltered',design=[dict(type='plain',start=seed+20000,size=2*n)])}
def laws(chosen=None):
    w=read('workarc/controllers.json')
    assert w['selected']=='R2' and w['force']=='VisualWork'
    d=w['methods']
    m=dict(R2=d['Active'])
    for k in algos:
        m[k]=dict(m['R2'],rule=k.lower(),tolerance=11 if k=='Cover' else -1.5)
    assert m['Ray']==d['Ray']
    assert m['Cover']['tolerance']==read('analysis/stop_val/selection.json')['arc']['ArcCover']['tolerance']
    gates={k:'R2' for k in algos}
    if chosen is not None:
        assert chosen in algos[:-1]
        val=read('analysis/curve_val/selection.json')
        for k in controls:
            m[k]=val['methods'][k] if k=='Dual' else d[k]
            m['G'+k]=dict(m[k],rule=chosen.lower(),tolerance=-1.5)
            gates['G'+k]=k
    assert all(t['options']==m['R2']['options'] for t in m.values())
    return dict(methods=m,gates=gates,selected=chosen)
