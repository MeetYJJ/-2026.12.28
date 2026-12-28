#!/usr/bin/python3
"""Public profiles for TRN01. Test profiles depend solely on the val winner."""
from geometry import *
from copy import deepcopy
LABEL='TRN01';EXE='transit/steer'
STEPS=['U5','U1','D5','D1']
FACTOR=STEPS+[k+'B' for k in STEPS]
def name(split):return 'curve_transit_'+split
def spec(selected=None):
    base=read('analysis/curve_hull_val/selection.json')['methods']
    follow=read('analysis/curve_val/selection.json')['methods']
    work=read('analysis/workarc_tune/selected.json')['VisualWork']
    com={'TBS':follow['TBSc'],'VisualWork':work,'Contour':follow['Contour']}
    def mode(tag,gate='EvenOpt',after=None,**kwargs):
        z=deepcopy(base[gate])
        assert tag in FACTOR
        a=deepcopy(follow['R2' if tag[0]=='U' else 'Dual'] if after is None else after)
        assert z['options']==a.pop('options')
        z['options']['override']['task']['fit']['anchor']=False
        z.update(method='Transit',thin=(tag[1]=='1'),brief=False,reserve=tag.endswith('B'),
                 controller=a)
        z.update(kwargs)
        return z
    d={tag:mode(tag) for tag in FACTOR}
    if selected is not None:
        assert selected in FACTOR
        d.update(Hand=mode('U5','Cycle'),MatchCycle=mode(selected,'Cycle',ring=30.),
                Rim=mode(selected,'RimOpt'),Fixed=mode(selected,center=False),
                Brief=mode(selected,brief=True),NoLook=mode(selected,'NoLook'),
                R2=follow['R2'])
        d['FixedTry']=dict(d['Fixed'],**{'try':True})
        d['DropTry']=dict(d['FixedTry'],mask_peek=True)
        d.update({k:mode(selected,after=v) for k,v in com.items()})
        assert len(d)==20
        for s in ['Rim','Fixed','MatchCycle','TBS','Contour','VisualWork']:
            for k in ['options','ring','phase','thin','brief','reserve','scans']:
                assert d[s][k]==d[selected][k],(s,k)
        for t in com:
            assert {k:v for k,v in d[t].items() if k!='controller'}=={k:v for k,v in d[selected].items() if k!='controller'}
        for t in ['Hand','U5']:
            old=cfg('curve_junction_dev')['Hand' if t=='Hand' else 'UniformHand']
            assert {k:v for k,v in d[t].items() if k not in ['method','reserve','thin','brief']}=={
                    k:v for k,v in old.items() if k not in ['method','early','save']}
    assert len(set(map(encode,d.values())))==len(d)
    for tag in STEPS:
        assert dict(d[tag],reserve=True)==d[tag+'B']
    for t in ['U','D']:
        assert dict(d[t+'5'],thin=True)==d[t+'1']
    return d
def primary(selected):
    return ['Hand','MatchCycle','Rim','Fixed','TBS','Contour','VisualWork']+(['U5'] if selected!='U5' else [])
def select_path(values):
    def step(a,b):
        x,y=values[a],values[b]
        n=x['episodes'];assert n==y['episodes']==384
        s=y['success']-x['success'];r=y['risk']-x['risk']
        change=(100*s>=3*n and 100*r<=n) or (100*s>=-n and 100*r<=-n)
        return dict(incumbent=a,other=b,n=n,ds=s,dr=r,change=change,kept=b if change else a)
    changes=[step('U5','U1')]
    x=changes[-1]['kept']
    changes.append(step(x,'D'+x[1]))
    if any(c['change'] for c in changes):
        x=changes[-1]['kept']
        changes.append(step(x,x+'B'))
    return dict(steps=changes,selection=changes[-1]['kept'])
if __name__=='__main__':
    os.chdir(root)
    for label in FACTOR:
        d=spec(label);assert len(d)==20 and len(primary(label)) in (7,8)
    print('PASS',stamp(),'8 choices, 8 shared and 20 full configurations')

