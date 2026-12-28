#!/usr/bin/python3
from geometry import *
from copy import deepcopy
LABEL='DSP01';EXE='dispatch/steer'
FACTOR=['D1','First','Half']
MORE=['Third','TwoThird','Cap6','Cap7','Equal7','Late7','Plus','Cache']
ROUTES=['Local','TBS','Contour','VisualWork']
def name(split):return 'curve_dispatch_'+split
def spec(selected=None):
    # The archived branch fixes all four rear steering arms *before* the
    # new validation. It is independent of the actual TRN01 selection.
    base=read('archive/TRN01/transit/design.json')['branches']['D1']['laws']
    def arm(when='fixed',limit=8,scans=8,fraction=0.):
        return dict(deepcopy(base['D1']),stop_when=when,max_scans=limit,scans=scans,fraction=fraction)
    d=dict(D1=arm(),First=arm('first'),Half=arm('bound',fraction=.5),Third=arm('bound',fraction=1./3),
            TwoThird=arm('bound',fraction=2./3),Cap6=arm(limit=6),Cap7=arm(limit=7),Equal7=arm(limit=7,scans=7),
            Late7=arm('late'),Plus=arm('plus'),Cache=arm('cache'))
    if selected is not None:
        assert selected in FACTOR
        for k in ROUTES:
            d[k]=dict(d[selected],controller=deepcopy(base['U1' if k=='Local' else k]['controller']))
    assert list(d)==FACTOR+MORE+(ROUTES if selected else [])
    assert len(set(map(encode,d.values())))==len(d)
    for k,r in d.items():
        if k not in ROUTES:assert r['controller']==d['D1']['controller']
        assert r['method']=='Transit' and r['thin'] and not r['brief'] and not r['reserve']
        assert r['ring']==30. and r['picker']=='Even' and r.get('center',True)
        assert r['phase']==0 and not r.get('try',False)
    return d
def primary(sel):
    assert sel in FACTOR
    return ['Cap7','Equal7','Late7']+ROUTES+[k for k in ['D1','First'] if k!=sel]
def select_path(values):
    x='D1';steps=[]
    for y in ['First','Half']:
        p,q=values[x],values[y]
        n=p['episodes'];assert n==q['episodes']==384
        s=q['success']-p['success'];r=q['risk']-p['risk']
        change=(100*s>=3*n and 100*r<=n) or (100*s>=-n and 100*r<=-n)
        steps.append(dict(incumbent=x,other=y,n=n,ds=int(s),dr=int(r),change=bool(change),kept=y if change else x))
        x=steps[-1]['kept']
    return dict(steps=steps,selection=x)
if __name__=='__main__':
    os.chdir(root)
    for k in FACTOR:
        assert len(spec(k))==15 and len(primary(k)) in [8,9]
    assert len(spec())==11
    v={k:dict(episodes=384,risk=0,success=200) for k in FACTOR}
    assert select_path(v)['selection']=='D1'
    v['First'].update(success=212,risk=3)
    assert select_path(v)['selection']=='First'
    v['Half'].update(success=224,risk=7)
    assert select_path(v)['selection']=='First'
    v['Half'].update(success=224,risk=6)
    assert select_path(v)['selection']=='Half'
    print('PASS',stamp(),'all three branches, 11 and 15 methods, integer thresholds')
