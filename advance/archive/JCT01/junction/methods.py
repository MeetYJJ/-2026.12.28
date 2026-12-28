#!/usr/bin/python3
"""Profiles fixed before generating development scenes."""
from geometry import *
from copy import deepcopy
LABEL='JCT01'
EXE='junction/steer'
FACTORS={'Hand':(False,False),'Keep':(True,False),'Ready':(True,True),'HandEarly':(False,True)}
def policies(full=False,selected=''):
    seq=read('analysis/curve_hull_val/selection.json')['methods']
    follow=read('analysis/curve_val/selection.json')['methods']
    base=follow['R2']
    law={k:v for k,v in base.items() if k!='options'}
    assert law==dict(method='R2',beta=2,feed=12,look=80)
    def branch(label,held,early,save=False):
        r=deepcopy(seq[label])
        assert r['options']==base['options']
        r['options']['override']['task']['fit']['anchor']=held
        r.update(controller=law,method='Transfer',early=early,save=save)
        return r
    p={'Cycle':seq['Cycle'],'R2':base}
    for key,(held,early) in FACTORS.items():
        p[key]=branch('Cycle',held,early)
        p['Uniform'+key]=branch('EvenOpt',held,early)
    if full:
        p['Saved']=branch('Cycle',True,False,True)
        held,early=FACTORS[selected]
        for s in ['Even','RimOpt']:
            p[s]=branch(s,held,early)
        for s in ['NoLook','FixedTry','DropTry']:p[s]=branch(s,held,False)
        for s in ['TBSc','Contour','Dual']:p[s]=follow[s]
    assert len(set(map(encode,p.values())))==len(p)==(19 if full else 10)
    return p
def primary(winner):return ['R2','TBSc','Cycle','Even','Uniform'+winner,'RimOpt']
def name(split):return 'curve_junction_'+split
def interventions():
    u=policies(True,'Ready')
    d,e=u['FixedTry'],u['DropTry']
    assert dict(d,mask_peek=True)==e
    for label in ('Hand','Keep','HandEarly','Ready'):
        m=policies(True,label)
        assert len(primary(label))==6
        for a in ['Even','RimOpt','Uniform'+label]:
            x=m[label];y=m[a]
            assert x['early']==y['early'] and x['options']==y['options']
        assert m[label]['options']==m['NoLook']['options']==m['DropTry']['options']
    print('PASS',stamp(),'4 choices, 10 validation profiles, 19 distinct test profiles')
if __name__=='__main__':os.chdir(root);interventions()

