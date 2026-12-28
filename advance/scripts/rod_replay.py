#!/usr/bin/python3
"""Pair a known open trace with its own obstructed experiment. Keep geometry identities."""
from special_replays import *
base=Path('data/hidden_rod')
def rod(index,method):
    prior=method.endswith('Open')
    idx=0 if prior else index
    tag=method[:-4] if prior else method
    name='hidden_rod'
    spec=read(base/'spec.json')
    file=base/('case%02d'%idx)/(tag+'.json.gz')
    assert digest(file)==read(file.with_suffix('.ok'))['digest']
    state=read(file)
    g=spec['scenes'][idx]
    m=spec['methods'][tag]
    assert state['stream']==spec['streams']
    pair=read('analysis/hidden_rod/proof.json')
    assert digest(base/'index.json')==pair['inputs'][str(base/'index.json')]
    assert digest('analysis/hidden_rod/depth.csv')==pair['outputs']['depth']
    same=[]
    for a in get_csv('analysis/hidden_rod/depth.csv'):
        if int(a['idx'])==idx and a['tag']==tag:
            same.append((a['hash'],a['keys']))
    assert len(same)==len(state['steps'])
    d=dict(run=name,set=name,id='rod_982040',idx=idx,method=method,arm=real['arm'],sensor=grid,task=real['task'],
           overrides=m.get('options',{}).get('override',{}),kind='pcc',world=g['geom'],n=g['n'],
           width=-1,source=str(file),hash=digest(file),geometry=digest(base/'spec.json'),version='HG / 盲区复核',
           stream=state['stream'],settings=state['method'],summary=state['summary'],initial=keyset(init),
           prefix=same[:10],kind0='open' if prior else 'outside',diameter=0 if prior else 2*g['hidden']['radius'])
    return generate_trace('hidden_rod_982040_%02d_%s'%(idx,method),d,state,state)
def add(keep):
    table=Path('analysis/hidden_rod/proof.json')
    if not table.is_file():return
    for i,key,title,main in [(4,'blind_shared','四种探视的共同盲区','CyclePlus'),
               (1,'blind_sum','只按支撑缺口选向','HullPlus'),
               (2,'blind_count','只按视野计数','RimPlus'),
               (3,'blind_uniform','均匀角序列与剩余帧约束','EvenPlus')]:
        names='Hull HullPlus Cycle CyclePlus Even EvenPlus Rim RimPlus R2 R4 Q8 Contour TBSc'.split()
        pair=' '.join([v for k in names for v in [k+'Open',k]])
        keep.append(('整幅图相同的反例',key,title,'hidden_rod','rod_982040',i,9,main,
                     [('hidden_rod',pair)],1))

