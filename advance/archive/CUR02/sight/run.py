#!/usr/bin/python3
"""Precommit the prospective visibility method, then tune and develop once."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'curve'))
from base import *
from inference import checked
from projection import inspect
edition='CUR02'
trial_program='sight/sim'
def files_for(key):
    return [r.split('  ',1)[1] for r in Path('manifests/'+key+'.lock').read_text().splitlines()]
def candidates():
    return {'Sight_%02d'%i:dict(method='Sight',weight=w,far=f) for i,(f,w) in enumerate(
        (f,w) for f in (False,True) for w in (.5,2.,8.,24.))}
def freeze_sight():
    assert 'PASS' in Path('logs/sight-test.txt').read_text().splitlines()[-1]
    for lock in ('sight-plan','curve-base'):verify_lock(lock)
    fixed('sight/parameters.json',encode(candidates())+b'\n')
    files=files_for('curve-base')+files_for('sight-plan')
    files+=['sight/'+k for k in 'Makefile select.hpp sim.cpp sim audit.cpp audit check.py projection.py run.py parameters.json'.split()]
    files+=['scripts/'+k+'.py' for k in ('inference','formal','promote')]
    snapshot(edition,files)
    locks('sight',files+['archive/'+edition+'/code.lock'])
def parameters():
    checked('curve_methods')
    z=read('analysis/curve_methods/selected.json')['R2']
    assert z['method']=='R2' and z['options']['override']['task']['fit']==fitting()
    assert read('sight/parameters.json')==candidates()
    return {k:dict(z,**v) for k,v in candidates().items()}
def acceptance(old,new,x,y):
    n=int(x['episodes']);assert int(y['episodes'])==n>0
    ds=int(y['successes'])-int(x['successes'])
    def risk(d):return int(d['fail_contact'])+int(d['fail_uncertified'])
    dr=risk(y)-risk(x)
    tr=float(y['time_mean_decision'])/float(x['time_mean_decision'])
    conditions=[]
    if 100*dr<=n:
        if 100*ds>=3*n:conditions.append('success')
        if 100*ds>=-n and 100*dr<=-n:conditions.append('risk')
        if 100*ds>=-n and dr<=0 and tr<=.75:conditions.append('time')
    return dict(prior=old,alternative=new,n=n,delta_success=ds,delta_risk=dr,
        delta_success_pp=ds*100./n,delta_risk_pp=dr*100./n,time_ratio=tr,
        passes=int(bool(conditions)),reason='+'.join(conditions) or 'below')
def row(name,key):
    checked(name)
    return next(r for r in get_csv('analysis/'+name+'/overall.csv') if r['tag']==key)
def first(j):
    verify_lock('sight')
    r=perform('sight_tune','tune',parameters(),j,True,edition,trial_program)
    assert set(r)=={'Sight'}
    perform('sight_dev','dev',r,j,False,edition,trial_program)
    checked('curve_dev')
    a=row('curve_dev','R2');b=row('curve_sight_dev','Sight')
    inspect('curve_sight_dev','curve_dev')
    z=acceptance('R2','Sight',a,b)
    fixed('analysis/curve_sight_dev/decision.json',encode(z)+b'\n')
    print('PASS',stamp(),'first development',z,flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='freeze':freeze_sight()
    elif sys.argv[1]=='run':first(int(sys.argv[2]))
    else:raise ValueError('freeze or run WORKERS')

