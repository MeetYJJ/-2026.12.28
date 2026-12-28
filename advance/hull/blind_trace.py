#!/usr/bin/python3
"""Cross all constructed rods with all policies, keeping the full images and motions."""
from blind import *
from math import sqrt
import fcntl

def entry(root,ident,t):
    return root/('case%02d'%ident)/(t+'.json.gz')

def run():
    for k in ['hull-blind-plan','hull-blind']:verify_lock(k)
    spec=read(data/'spec.json')
    fixed('manifests/hull-blind-runtime.lock',''.join(digest(f)+'  '+f+'\n' for f in
            ['manifests/hull-blind.lock','hull/blind_trace.py','audit/arc_guard','audit/depth.py',
             'scripts/replays.py','scripts/batch.py','scripts/common.py']).encode())
    lock=digest('manifests/hull-blind-runtime.lock')
    guardfile=(data/'batch.lck').open('w');fcntl.flock(guardfile,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert spec['methods']==controls()
    index=[]
    with Pipe(PROG) as agent:
        for i,w in enumerate(spec['scenes']):
            for k in controls():
                filename=entry(data,i,k);cache=filename.with_suffix('.ok')
                req=dict(make(k,w),full=True)
                h=sha(encode([lock,req]))
                if cache.exists():
                    a=read(cache)
                    assert a['input']==h and digest(filename)==a['digest']
                    validate(read(filename))
                else:
                    res=agent(req);validate(res)
                    dump(filename,res)
                    a=dict(idx=i,tag=k,input=h,path=str(filename),digest=digest(filename))
                    fixed(cache,encode(a)+b'\n')
                index.append(a)
            print('PASS',stamp(),'recorded full histories',i,len(index),flush=True)
    fixed(data/'index.json',encode(index)+b'\n')
if __name__=='__main__':
    os.chdir(root);run()
