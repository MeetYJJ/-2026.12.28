#!/usr/bin/python3
"""Frozen success-first alternative tuning for the continuum work baselines."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'workarc'))
import plan as wac
from base import *
from inference import Paired,checked
name='curve_peak'
ref='workarc_test'
def select_peak():
    verify_lock('peak-plan')
    verify_lock('workarc-tuned')
    verify_lock('workarc')
    grid=cfg('workarc_tune')
    assert grid==wac.config()['parameters']
    chosen=read('analysis/workarc_tune/selected.json')
    rows=list(get_csv('analysis/workarc_tune/overall.csv'))
    assert set(t['tag'] for t in rows)==set(grid)
    risk=lambda r:int(r['fail_contact'])+int(r['fail_uncertified'])
    extra={};keep={}
    for method in wac.arms:
        pool=[t for t in rows if t['tag'].startswith(method+'_')]
        assert len(pool)==8
        top=min(pool,key=lambda r:(-int(r['successes']),risk(r),r['tag']))
        i=top['tag'];tag=method
        if grid[i]!=chosen[method]:
            tag='Top'+method
            extra[tag]=grid[i]
        keep[method]=dict(selected=tag,entry=i,success=int(top['successes']),risk=risk(top))
    assert len(extra)==4 and keep['VisualWork']['selected']=='VisualWork'
    return keep,extra
def freeze_peak():
    keep,extra=select_peak()
    fixed('audit/peak.json',encode(keep)+b'\n')
    config=experiment(extra,vers=wac.release,split=ref,program=wac.exe)
    fixed('config/'+name+'.json',encode(dict(worlds={},batches={name:config}))+b'\n')
    locks('peak',['audit/peak.py','audit/peak.json','config/'+name+'.json','manifests/workarc-tuned.lock',
          'manifests/peak-plan.lock','manifests/workarc.lock','archive/WAC01/code.lock'])
    print('PASS',stamp(),keep)
def execute(j):
    verify_lock('peak')
    verify_lock('workarc-held')
    keep,extra=select_peak()
    assert keep==read('audit/peak.json') and extra==cfg(name)
    assert read('analysis/results/'+ref+'/trace.json')['batches'][ref]==checked(ref)
    wac.stage(name,ref,extra,j)
    p=Paired([ref,name]);dest=Path('analysis/results',name)
    assert p.N==2400
    p.infer(dest,'Active')
    # Pair original/peak directly as well, counting unchanged VisualWork once.
    import numpy as np
    rows=[]
    for m,x in keep.items():
        tag=x['selected']
        if tag==m:continue
        row=next(r for r in p.effects(tag,np.ones(p.N,dtype=bool),family='all') if r['other']==m)
        rows.append(row)
    save_csv(dest/'within.csv',rows)
    print('PASS',stamp(),p.N,len(p.tags),len(rows),'sensitivity only')
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='freeze':freeze_peak()
    elif sys.argv[1]=='run':execute(int(sys.argv[2]))
    else:raise ValueError(sys.argv)
