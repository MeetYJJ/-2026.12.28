#!/usr/bin/python3
"""CUR03 crossover on one available CPU. Statistics shared with F01."""
import timing as study
from timing import *
directory=Path('data/pcc_timing')
folder=Path('analysis/pcc_timing')
labels='R2 H0 Dual Sight R4 TBSc Contour Deep Q8'.split()
def build():
    rng=random.Random(13485)
    jobs=[]
    for f,start in [('coil',944000),('port',934000)]:
        for i,k in enumerate(rng.sample(range(start,start+200),48)):
            jobs.append(dict(family=f,id=f+'_'+str(k),idx=i%6))
    items=[]
    for t in range(3):
        sequence=jobs.copy();rng.shuffle(sequence)
        for r in sequence:
            order=labels.copy();rng.shuffle(order)
            items.append(dict(repetition=t,order=order,**r))
    return items
def warm(pipe,cfg):
    for u in ['coil_940000','port_930000']:
        w=read('data/curve_smoke/'+u+'.json.gz')['scenes'][0]
        for label in labels:
            a=task_request(cfg,label,'curve_smoke',dict(id=u),0,w)
            o=pipe(a);validate(o)
            assert without_time(o)==without_time(pipe(a))
        print(stamp(),'PASS prior smoke',u,len(labels),'repeated',flush=True)
def lock():
    import base
    for k in ('timing','curve-held','curve-final','look'):base.verify_lock(k)
    cfg,index=check_all('curve_test')
    assert len(index)==9200 and all(k in cfg['methods'] for k in labels)
    fixed('audit/arc_timing.json',encode(build())+b'\n')
    inputs='docs/连续弧交错计时.md audit/arc_timing.py audit/timing.py audit/arc_timing.json manifests/timing.lock config/curve_test.json data/curve_test/index.json manifests/curve-held.lock scripts/paired_build.py archive/CUR03/code.lock data/curve_smoke/coil_940000.json.gz data/curve_smoke/port_930000.json.gz'.split()
    base.locks('arc-timing',inputs)
    print('PASS',stamp(),digest('manifests/arc-timing.lock'))
def check():
    import base
    for key in ('arc-timing','curve-held','timing','look'):base.verify_lock(key)
def start(smoke):
    check();cpu=pin()
    cfg,index=check_all('curve_test')
    assert cfg['program']=='look/sim' and cfg['version']=='CUR03'
    directory.mkdir(parents=True,exist_ok=True)
    f=(directory/'write.lck').open('w');fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    with Pipe('look/sim',cwd=verify(cfg['version'])[0]) as run:
        warm(run,cfg)
        if smoke:return
        items=read('audit/arc_timing.json');assert items==build()
        fixed(directory/'settings.json',encode(dict(cpu=cpu,lock=digest('manifests/arc-timing.lock'),
                 index=digest('data/curve_test/index.json')))+b'\n')
        fingerprint=digest(directory/'settings.json')
        markers=[];last=0;start0=time.monotonic()
        with (directory/'events.jsonl').open('a',buffering=1) as log:
            for n,row in enumerate(items):
                dst=directory/'parts'/('%04d.json.gz'%n);ok=dst.with_suffix('.ok')
                u=row['id'];j=row['idx']
                key=sha(encode([row,fingerprint]))
                if ok.exists():
                    mark=read(ok);assert mark['key']==key and mark['hash']==digest(dst)
                else:
                    calls=[]
                    w=family('curve_test',u)['scenes'][j]
                    for z,label in enumerate(row['order']):
                        p=path('curve_test','curve_test',u,label)
                        h=digest(p);assert h==read(p.with_suffix('.ok'))['hash']
                        task=task_request(cfg,label,'curve_test',dict(id=u),j,w)
                        begin=extra(cpu);t=time.monotonic()
                        o=run(task)
                        elapsed=(time.monotonic()-t)*1000.;end=extra(cpu)
                        ref=read(p)[j];got=sha(encode(without_time(o)))
                        assert got==sha(encode(without_time(ref))),(u,j,label)
                        s=o['summary'];ds=[q['decision_ms'] for q in o['steps'] if 'plan' in q]
                        assert len(ds)>0 and abs(sum(ds)-s['decision_ms'])<1e-8
                        calls.append(dict(tag=label,order=z,decision_ms=ds,fusion_ms=s['fusion_ms'],
                                 sensor_ms=s['sensor_ms'],monitor_ms=s['monitor_ms'],episode_ms=s['episode_ms'],
                                 wall_ms=elapsed,status=s['status'],path=str(p),sha=h,check=got,begin=begin,end=end))
                    dump(dst,dict(input=row,order=n,rows=calls))
                    mark=dict(key=key,hash=digest(dst),file=str(dst),index=n)
                    dump(ok,mark);log.write(encode(dict(utc=stamp(),**mark)).decode()+'\n')
                markers.append(mark)
                if time.monotonic()-last>45:
                    last=time.monotonic();resource()
                    print(stamp(),n+1,'/',len(items),'elapsed',int(last-start0),flush=True)
        fixed(directory/'index.json',encode(markers)+b'\n')
    print('PASS',stamp(),len(markers)*len(labels),'CUR03 timings')
def statistics():
    check()
    study.directory=directory;study.folder=folder;study.labels=labels;study.stats()
if __name__=='__main__':
    sys.path.insert(0,str(root/'curve'))
    os.chdir(root)
    {'freeze':lock,'smoke':lambda:start(True),'run':lambda:start(False),'stats':statistics}[sys.argv[1]]()

