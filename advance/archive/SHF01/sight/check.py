#!/usr/bin/python3
"""Action and sensory unit tests, prior to comparative runs."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'curve'))
from base import *
from check_fit import untime
from equivalence import compare
def pairs(sim='sight/sim'):
    rules=cfg('confirm')
    n=pruned=ticks=zero=0
    with Pipe(sim) as runner,Pipe('curve/select') as plain:
        for b,k in [(930000,'port'),(940000,'coil')]:
            for i in range(4):
                w=read('data/curve_smoke/'+k+'_'+str(b+i)+'.json.gz')['scenes'][(5*i)%6]
                fit=dict(curve=[6,16,26,36][i],movement=10 if k=='port' else 25,passes=2)
                def trial(law,p=runner,**kw):
                    o=p(request(w,law,178601,override=dict(task=dict(fit=fit)),**kw))
                    validate(o);return o
                for label in ('R2','TBSc','R4','Contour'):
                    a=trial(rules[label]);b0=trial(rules[label],plain)
                    assert untime(a)==untime(b0)
                    n+=1
                x=trial(rules['R2'])
                base=dict(rules['R2'],method='Sight')
                z=trial(dict(base,weight=0,far=bool(i%2)))
                zero+=compare(x,z)['decisions']
                for far in (False,True):
                    law=dict(base,weight=[.5,2,8,24][i],far=far)
                    a=trial(law);b0=trial(dict(law,brute=True))
                    for q in b0['steps']:
                        if 'plan' in q and q['plan']['extra'] is None:
                            assert q['plan']['status']=='no_endpoint' and q['plan']['chosen']==-1
                            q['plan']['extra']={}
                    r=compare(b0,a);ticks+=r['decisions'];pruned+=r['deferred']
                    for t,u in zip(a['steps'],b0['steps']):
                        if 'plan' not in t:continue
                        v=t['plan'];extra=v['extra'];other=u['plan']['extra']
                        assert extra.get('anchor')==other.get('anchor') and extra.get('shell')==other.get('shell')
                        keys=extra.get('shell') or []
                        assert len(keys)==len(set(keys))<=48
                        if v['status']=='ok':
                            score=v['terms'];cnt=score['presumed']
                            assert 0<=cnt<=len(keys)
                            assert score['unseen_cost']==law['weight']*(len(keys)-cnt)/48
                print(stamp(),k,i,n,zero,ticks,pruned,flush=True)
        w=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
        law=dict(base,weight=24,far=False)
        def first():
            return trial(law,one=True,full=True)['steps'][0]
        s=first()
        w['geom'].append(dict(c=[0,280,0],h=[11,4,12],r=[[1,0,0],[0,1,0],[0,0,1]],tag='blind',radius=0))
        u=first()
        assert s['seen']==u['seen']==0 and s['range']==u['range'] and s['plan']==u['plan']
        print('PASS',stamp(),n,'baseline matches',zero,'zero-weight',ticks,'exhaustive decisions',pruned,'deferred; sealed and hidden object tests',flush=True)
if __name__=='__main__':
    os.chdir(root);pairs(*sys.argv[1:])

