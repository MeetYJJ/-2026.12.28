#!/usr/bin/python3
"""Direct controls demonstrating active observation. Fields as in F01 replays."""
from special_replays import *
def generate_twin(wall,key):
    assert wall in ('right','left')
    ramp=key.startswith('Ramp')
    if ramp:
        k={'RampProbe':'peek_pos','RampMask':'mask_pos','RampFixed':'fixed_pos','RampOther':'peek_neg'}[key]
    else:
        k={'Tilt':'tilt_peek_pos','Fast':'follow_peek_pos','BlindTilt':'tilt_mask_pos'}.get(key,key)
    p=Path('data/twin_follow' if ramp else 'data/twins')/k/(wall+'.json.gz')
    entry=read(p);request0=entry['input'];request0.update(full=True)
    external=k.startswith('tilt_') or k.startswith('follow_')
    prog='audit/twin_follow' if ramp else 'audit/twins' if external else 'bin/sim'
    with Pipe(prog) as stream:detail=stream(request0)
    geom=request0['scene']['geom']
    d=dict(run='twin',set='paired',id='twin_'+wall,idx=0,method=key,arm=real['arm'],sensor=grid,
           task=real['task'],overrides={},settings=request0['policy'],kind='uj',world=geom,n=-1,width=-1,
           source=str(p),hash=digest(p),geometry=sha(encode(geom)),version='镜像见证' if ramp or external else 'F01')
    return generate_trace('twin_'+wall+'_'+key,d,entry['episode'],detail)

