"""Fixed finite-pixel counterexample. Expose only geometry actually simulated."""
from special_replays import *
base=Path('data/pixel_loss')
def obtain(idx,method):
    prior=method.endswith('Open')
    tag=method[:-4] if prior else method
    if prior:idx=0
    label=['open','ball','rod'][idx]
    src=base/(label+'_'+tag+'.json.gz')
    row=next(q for q in get_csv('analysis/pixel_loss/result.csv') if (q['world'],q['tag'])==(label,tag))
    assert row['path']==src.as_posix() and row['hash']==digest(src)
    obs=read(src)
    series=[]
    for s in obs['steps']:
        a=sha(encode(s['range']))
        b=sha(encode([a,s['state']['q'],[m['command'] for m in s.get('execution') or []]]))
        series.append([a,b])
    if tag=='Lift' and idx<=1:
        assert [v[0] for v in series[:12]]==[r['image_sha'] for r in get_csv('analysis/pixel_loss/prefix.csv')]
    d=dict(run='pixel_loss',set='pixel_loss',id='pixel_982040',idx=idx,method=method,arm=real['arm'],sensor=grid,
        task=real['task'],overrides={},kind='pcc',world=read(base/'spec.json')[label],n=int(idx>0),width=-1,
        source=str(src),hash=digest(src),geometry=digest(base/'spec.json'),version='RET01 / 光学干预',
        stream=obs['stream'],settings=obs['method'],prefix=series,kind0=label)
    return generate_trace('pixel_'+label+'_'+method,d,obs,obs)
def add(keep):
    if not (Path('manifests')/'retreat-optics.lock').exists():return
    for i,key,heading,first,tick in [(1,'pixel_gap','像素漏测 · 后移后接触','Flat',4),
                               (1,'pixel_identical','相同的十二帧 · 只有接触不同','LiftOpen',11),
                               (2,'pixel_solid','球端接杆 · 两种探视都能看到','Lift',4)]:
        keep.append(('投影与像素',key,heading,'pixel_loss','pixel_982040',i,tick,first,
                 [('pixel_loss','Flat Lift FlatOpen LiftOpen')],1))

