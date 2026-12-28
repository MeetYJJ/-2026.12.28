#!/usr/bin/python3
"""Dispatch cost only; no recording or inspection of held-out decisions."""
import sys,resource as usage
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from batch import *
def t():
    x=usage.getrusage(usage.RUSAGE_CHILDREN);y=usage.getrusage(usage.RUSAGE_SELF)
    return x.ru_utime+x.ru_stime+y.ru_utime+y.ru_stime
jobs=[
('confirm','val'),('comparison','val'),('curve_val','curve_dev'),
('workarc_tune','curve_tune'),('variation','val'),('goal','val'),
('stop_test','stop_tune'),('eco_tune','eco_tune')]
def execute(name,ref):
    s=read('data/'+name+'/run.json')
    worlds=read('data/scenes/'+ref+'/worlds.json')
    kinds=list(dict.fromkeys(x['id'].split('_')[0] for x in worlds))
    representatives=[next(x for x in worlds if x['id'].startswith(p+'_')) for p in kinds]
    where,v=verify(s['version']);assert s['lock']==v
    nt=0;p=t();start=time.monotonic()
    with Pipe(s.get('program','bin/sim'),cwd=where) as runner:
        for g in representatives:
            w=read(fpath(ref,g['id']))['scenes']
            for k,tag in enumerate(sorted(s['methods'])):
                j=(5*k+3)%len(w)
                out=runner(task_request(s,tag,ref,g,j,w[j]))
                validate(out);nt+=1
    cpu=t()-p
    print(stamp(),name,ref,nt,'cost',round(cpu,4),'CPU_s',round(cpu/nt,5),'s/episode',round(time.monotonic()-start,2),'wall',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for name,ref in jobs:
        if len(sys.argv)==1 or name in sys.argv[1:]:execute(name,ref)

