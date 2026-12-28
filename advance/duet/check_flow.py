#!/usr/bin/python3
"""Exercise raw commits, prefix checks and full evidence verification locally.
This writes to review only. All three geometries are already in YLD01 validation.
"""
from launch import *
import importlib
def development():
    inputs=['duet/choose','duet/check_flow.py','duet/scheme.py','duet/duet.hpp','duet/verify.py','duet/result.py',
              'config/arm.json','baseline/config/p0.json','baseline/config/comparison.json']
    dev=settings()
    home=root/'review'/'duet'/sha(encode([dev,[digest(p) for p in inputs]]))[:14]
    local=home/'archive'
    local.mkdir(parents=True,exist_ok=True)
    name='curve_duet_debug'
    batchname='DPT_debug'
    freeze_module=importlib.import_module('freeze')
    freeze_module.root=home
    os.chdir(home)
    for directory in ['duet','audit','scripts','config','baseline','stop','archive/F01']:
        q=home/directory
        if not q.exists():q.symlink_to(os.path.relpath(root/directory,q.parent),target_is_directory=True)
        assert q.resolve()==root/directory
    snapshot(batchname,inputs)
    spec=campaigns()['curve_plain_duet']
    spec['design']=[dict(type='plain',start=x,size=1) for x in (2320000,2320044,2320089)]
    scenes(name,spec)
    cfg=experiment(dev['methods'],vers=batchname,split=name,program=program)
    run(name,cfg,2);process(name,1);checked(name)
    oldstop.reference=dev['gates']
    oldstop.check_prefixes(name);check_cross(name)
    infer_grouped(name,[name],tags,[],((3,),16),['duet/result.py'])
    review(name);verify_arcs(name)
    # Prove the ordered truncation identity directly from all 48 pairs.
    q=Paired([name])
    for r in get_csv('analysis/'+name+'/increments.csv'):
        for k,v in [('success','lost'),('risk','saved')]:
            c=score(q,r['later'],r['earlier'],k)
            assert c['count']==int(r[v]) and c['minus']==0
    for r in keys(name):
        assert r['hash']==digest(root/'data/scenes/curve_direct_val'/(r['id']+'.json.gz'))
    print('PASS',stamp(),home.relative_to(root),'three old worlds, seven controls and every prefix',flush=True)
if __name__=='__main__':development()

