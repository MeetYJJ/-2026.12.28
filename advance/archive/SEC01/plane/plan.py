#!/usr/bin/python3
"""SEC01. Compare a sectional point-cloud field under two task interfaces."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'curve'))
from base import *
from grouped_comparisons import infer_grouped,checked
release='SEC01'
binary='plane/sim'
tuning='curve_plane_tune'
testset='curve_plane'
def options():
    grid=[(30,5,10,.95,10,44),(3,.4,2,.95,10,88),(90,15,30,.95,90,22/1.5),(45,6,30,.95,2250,22/3.75),
          (45,9,10,0,3600,1.2),(75,15,10,0,3600,1.2),(45,9,10,.5,14400,1.2),(75,15,10,.5,14400,1.2)]
    return {k+'_%02d'%i:task(dict(method=k,D=d,B=t,b=h,delta=r,a=g,K=j),fitting())
            for k in ('Plane','Flow') for i,(d,t,h,r,g,j) in enumerate(grid)}
def original():
    sel=read('analysis/curve_val/selection.json')
    assert sel['chosen']=='R2' and sel['methods']==read('look/validation.json')
    return {k:sel['methods'][k] for k in ('R2','Contour','TBSc','Q8')}
def configuration():
    return dict(worlds={testset:dict(version='CUR01',generator='curve/generator',design=design(9000,200))},
        tune=options(),comparison=original(),primary=[['R2','Plane'],['R2','Flow']])
def freeze_plane():
    for k in ('plane-plan','curve-final','curve-base','scenes-curve_tune','look'):verify_lock(k)
    for k in ('F01','CUR01','CUR03'):verify(k)
    assert 'PASS sectional tests' in Path('logs/plane-check.txt').read_text().splitlines()[-1]
    fixed('plane/spec.json',encode(configuration())+b'\n')
    files=['plane/'+k for k in 'Makefile section.hpp sim.cpp sim plan.py selfcheck.py spec.json'.split()]
    files+=['scripts/'+k+'.py' for k in 'common inference metrics batch formal grouped_comparisons design freeze paired_build'.split()]
    files+=['manifests/'+k+'.lock' for k in 'plane-plan curve-final curve-base scenes-curve_tune look'.split()]
    files+='archive/F01/code.lock archive/CUR01/code.lock config/arm.json baseline/config/p0.json baseline/config/comparison.json curve/check_geometry.py curve/base.py look/validation.json analysis/curve_val/selection.json docs/截面点云导航的同输入复核.md audit/confirmation.py audit/arc_guard audit/prove_arcs.py'.split()
    snapshot(release,files)
    locks('plane',files+['archive/'+release+'/code.lock'])
def select_controls(picks):
    assert set(picks)=={'Plane','Flow'}
    core=original();pars=options()
    for tag,par in picks.items():
        assert par in pars.values() and par['method']==tag
        core[tag]=par
        core[tag+'Exp']=pars[tag+'_00']
        core[tag+'Sim']=pars[tag+'_01']
        core[tag+'Zero']=dict(pars[tag+'_00'],off=True)
    assert len(core)==12
    return core
def tune(j):
    verify_lock('plane')
    assert read('plane/spec.json')==configuration()
    picks=perform('plane_tune','tune',options(),j,True,release,binary)
    checked(tuning)
    core=select_controls(picks)
    fixed('plane/controls.json',encode(core)+b'\n')
    path=Path('analysis',tuning)
    locks('plane-selected',[path/k for k in ('summary.lock.json','overall.csv','choices.csv','selected.json')]+
          ['plane/controls.json','manifests/plane.lock','config/'+tuning+'.json'])
    print('PASS',stamp(),'selected',picks,flush=True)
def prepare():
    for k in ('plane','plane-selected'):verify_lock(k)
    name=testset;c=configuration()
    assert c==read('plane/spec.json')
    core=read('plane/controls.json')
    assert core==select_controls(read('analysis/'+tuning+'/selected.json'))
    scenes(name,c['worlds'][name]);integrity(name);check(name)
    locks('scenes-'+name,[Path('data/scenes',name,k+'.json') for k in ('worlds','spec')])
    spec=experiment(core,vers=release,split=name,program=binary)
    fixed('config/'+name+'.json',encode(dict(worlds={},batches={name:spec}))+b'\n')
    locks('plane-held',['manifests/plane-selected.lock','manifests/scenes-'+name+'.lock','config/'+name+'.json'])
    print('PASS',stamp(),'held set fixed',digest('manifests/plane-held.lock'),flush=True)
def execute(j):
    for k in ('plane','plane-selected','plane-held'):verify_lock(k)
    core=read('plane/controls.json')
    assert core==select_controls(read('analysis/'+tuning+'/selected.json'))
    perform('plane','plane',core,j,False,release,binary)
    c=configuration()
    assert c==read('plane/spec.json')
    pairs=list(map(tuple,c['primary']))
    infer_grouped(testset,[testset],['R2','Flow','Plane'],pairs,((200,200),6),
                 ['manifests/plane-selected.lock','manifests/plane-held.lock'])
    print('PASS',stamp(),'registered pairs',flush=True)
def diagnostics():
    import math
    from paired_build import without_time
    verify_lock('plane-held')
    checked(testset)
    cfg0,index=check_all(testset)
    methods=cfg0['methods'];acc=collections.defaultdict(collections.Counter)
    rows=[];seen={}
    for x in index:
        tag=x['tag'];params=methods[tag];key=x['id']
        if params['method'] not in ('Flow','Plane'):continue
        assert x['hash']==digest(x['file'])
        a=acc[tag];b=acc['@'+key.split('_')[0]+'_'+tag]
        assert (key,tag) not in seen
        sig=[]
        for i,z in enumerate(read(x['file'])):
            sig.append(sha(encode(without_time(z))))
            prev=[0.,0.];turns=cnt=empty=steps=hits=0;theta=0.
            for t,p in enumerate(z['steps']):
                if 'plan' not in p:continue
                f=p['plan']['extra']['section'];steps+=1;cnt+=f['count']
                hits+=f['count']>0;empty+=f['count']==0
                turns+=f['theta']>1e-9;theta+=f['theta']
                delta=params['delta']
                for k in range(2):
                    prev[k]=prev[k]*delta+f['force'][k]*(1-delta)
                    assert abs(prev[k]-f['filtered'][k])<1e-12
                eta=1.5-1/(1+math.exp(-params['a']*math.hypot(*prev)))
                assert abs(f['eta']-eta)<1e-10
                assert abs(f['theta']-min(.86,params['K']*(1-eta)))<1e-9
                if params.get('off'):assert f['theta']==0 and prev==[0.,0.]
            d=dict(steps=steps,turns=turns,total=cnt,empty=empty,nonempty=hits,theta=theta,any_turn=int(turns>0),
                episodes=1,success=z['summary']['success'])
            rows.append(dict(tag=tag,id=key,idx=i,**d,source=x['hash']))
            a.update(d);b.update(d)
        seen[key,tag]=sig
    for (k,t),v in seen.items():
        for s,cfg1 in methods.items():
            if cfg1==methods[t]:assert v==seen[k,s]
    totals=[]
    for k,d in sorted(acc.items()):
        family0,tag=k[1:].split('_') if k.startswith('@') else ('all',k)
        totals.append(dict(family=family0,tag=tag,**d,empty_rate=d['empty']/d['steps'],mean_rad=d['theta']/d['steps']))
    assert len(rows)==8*2400 and len(totals)==24
    p=Path('analysis')/testset
    save_csv(p/'steering.csv.gz',rows);save_csv(p/'section.csv',totals)
    print('PASS',stamp(),'sectional telemetry',len(rows),'literal controls and all filtered steps')
if __name__=='__main__':
    os.chdir(root)
    key=sys.argv[1];j=int(sys.argv[2]) if len(sys.argv)>2 else 1
    if key=='freeze':freeze_plane()
    elif key=='tune':tune(j)
    elif key=='prepare':prepare()
    elif key=='test':execute(j)
    elif key=='stats':diagnostics()
    else:raise ValueError(key)

