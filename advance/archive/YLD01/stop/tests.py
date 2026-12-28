#!/usr/bin/python3
from pathlib import Path
import sys,itertools
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
def plain(x):
    if type(x)==list:return [plain(k) for k in x]
    if type(x)==dict:return {k:plain(v) for k,v in x.items() if not k.endswith('_ms') and k!='tests'}
    return x
def prefix(a,b,deep=True):
    v=a['steps'];w=b['steps']
    assert len(v)>=len(w)
    z=w[-1].get('plan',{});stop=(z.get('extra') or {}).get('stop')
    assert (stop is not None)==(b['summary']['status']=='stuck')
    if stop:
        assert z['status']=='stuck' and 'plan' in v[len(w)-1] and 'execution' not in w[-1]
        assert z['trials']==0 and z['chosen']==-1
    else:assert len(v)==len(w) and a['summary']['status']==b['summary']['status']
    for i,u in enumerate(w):
        t=v[i]
        for key in ('state','seen','new','observation','points','range','hit','free'):assert t.get(key)==u.get(key)
        if i+1==len(w) and stop:break
        assert t.get('execution')==u.get('execution')
        if deep:assert plain(t)==plain(u)
    return stop
def checks():
    with Pipe('stop/check') as simulate:
        # Analytically open center, closed center, annular gap and strict touch.
        goals=[([],False),([[0,38,0]],True),([[0,110,0]],False),
               ([[0,4,0],[0,5,0]],True),([[0,8,0]],True)]
        for pts,must in goals:
            o=simulate(dict(p=[0,0,0],cloud=pts,tol=0.))
            # The endpoint at y=110 would only touch the last allowed plane.
            assert (o.get('stop')=='cover')==must,o
        pts=[[i,60,j] for i in range(-110,111,5) for j in range(-110,111,5)]
        assert simulate(dict(p=[0,0,0],cloud=pts,tol=34.32))['stop']=='cover'
        for gap in [30,31,41]:
            out=simulate(dict(p=[0,0,0],cloud=[q for q in pts if q[0]**2+q[2]**2>=gap**2],tol=0.))
            assert not out.get('stop')
        assert not simulate(dict(p=[0,307,0],cloud=pts,tol=0.)).get('stop')
    print('PASS',stamp(),'measured point conditions',flush=True)
    controls=read('config/confirm.json')['batches']['confirm']['methods']
    walls=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
    count=matched=blocked=unchanged=0
    for program,original,override in [('stop/rigid','bin/sim',{}),('stop/arc','continuum/pcc',dict(task=dict(smooth_follow=True)))]:
        with Pipe(program) as pi,Pipe(original) as src,Pipe('bin/unfiltered') as maker:
            for i in range(5):
                w=maker(dict(type='plain',seed=9890+i))['scenes'][(7*i)%16]
                for label in (['R2','R4','TBSc','Contour'] if not override else ['R2']):
                    law=controls[label]
                    task=request(w,law,7391,override=override)
                    orig=src(task);u=pi(task);validate(u)
                    assert plain(orig)==plain(u)
                    count+=1
                    for key,value in [('cover',17.16),('cover',0.),('ray',-1.5),('late',0.)]:
                        rule=dict(law,rule=key,tolerance=value)
                        t=pi(dict(task,policy=rule));validate(t)
                        stop=prefix(orig,t)
                        if stop:assert stop==key
                        matched+=len(t['steps'])
                        blocked+=int(stop is not None);unchanged+=int(stop is None)
            for key in ['cover','ray','late']:
                hidden=walls['geom']+[dict(c=[1,260,1],h=[25,8,20],r=[[1,0,0],[0,1,0],[0,0,1]],tag='blind',radius=0)]
                def one(w):return pi(request(w,dict(controls['R2'],rule=key,tolerance=0),29210,override=override,one=True,full=True))['steps'][0]
                a=one(walls);b=one(dict(geom=hidden))
                assert a['seen']==b['seen']==0 and plain(a)==plain(b)
            print(stamp(),program,'original, prefixes, gated, identical',count,matched,blocked,unchanged,flush=True)
    assert blocked and unchanged
    print('PASS',stamp(),'stop controls, visibility, unmodified programs and exact prefixes')
if __name__=='__main__':
    os.chdir(root);checks()

