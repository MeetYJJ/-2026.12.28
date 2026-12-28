#!/usr/bin/python3
from metrics import *
from design import save,experiment
def build():
    d=read('analysis/r4tune/selected.json')['R4']
    h=read('analysis/tune/selected.json')['H0']
    m={'R2':dict(h,method='R2'),'R4':d,'Masked':dict(d,mask_peek=True)}
    save('r4dev',{k:experiment(m,vers='S06',split=split)
           for k,split in [('r4dev','dev'),('r4tight','tightdev')]})
def checks():
    from equivalence import compare
    d=read('analysis/tune/selected.json')['H0']
    n=0
    with Pipe() as sim,Pipe('bin/generate') as gen:
        for key in ('sealed','free','straight','matrix','duct'):
            designs=dict(type=key,seed=8009,counts=[1,2,4],widths=[70,80]) if key!='duct' else dict(type=key,seed=9008,counts=[0,6],widths=[86,96])
            for w in gen(designs)['scenes']:
                s=sim(request(w,dict(d,method='R2')))
                impossible=sim(request(w,dict(d,method='R4',needed=60)))
                compare(s,impossible)
                a=sim(request(w,dict(d,method='R4',needed=2)))
                b=sim(request(w,dict(d,method='R4',needed=2,mask_peek=True)))
                for i,t in enumerate(a['steps']):
                    ex=t.get('plan',{}).get('extra') or {}
                    if ex.get('peek',False):
                        n+=1
                        assert s['steps'][i]['state']==t['state'] and t['plan']['ds']==0
                        assert t['plan']['terms']['extra']>=2 and len(ex['rim'])>=2
                        if i+1<len(a['steps']):
                            assert b['steps'][i+1]['state']==a['steps'][i+1]['state']
                            assert b['steps'][i+1]['masked'] and b['steps'][i+1]['new']==0
                            assert a['steps'][i+1]['observation']['valid']>0
            print('PASS matched peek prefix',key)
    if not n:raise RuntimeError('no test covered an active peek')
    print('PASS controlled view suppression',n)
if __name__=='__main__':
    os.chdir(root)
    if len(sys.argv)>1:build()
    else:checks()
