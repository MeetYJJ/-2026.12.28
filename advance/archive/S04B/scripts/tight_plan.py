#!/usr/bin/python3
from design import *
def tight(version,phase):
    a,b,n={'dev':(230000,240000,24),'test':(650000,660000,100)}[phase]
    return dict(version=version,generator='bin/challenge',
                design=[dict(type='slim',start=a,size=n),dict(type='weave',start=b,size=n)])
def check():
    import statistics
    with Pipe('bin/challenge') as gen,Pipe('bin/generate') as confirm:
        for k in ('slim','weave'):
            trials=[];gaps=[];certs=[]
            for i in range(16):
                w=gen(dict(type=k,seed=9300+i))
                trials.append(w['cert']['attempts'])
                for s in w['scenes']:
                    u=confirm(dict(confirm=s,witness=w['witness'],margin=.10))
                    assert u['ok'] and u['lower']>=.1
                    gaps.append(u['min_sample']);certs.append(u['lower'])
            print('PASS',k,len(gaps),'construction attempts',trials,
                  'min sampled',min(gaps),'min cert',min(certs),flush=True)
def prescription(version):
    h=read('analysis/tune/selected.json')
    methods={'H0':h['H0'],'R1':dict(h['H0'],method='R1'),'Contour':h['Contour'],'Q8':h['Q8']}
    dump('config/tightdev.json',dict(worlds=dict(tightdev=tight(version,'dev')),
         batches=dict(tightdev=experiment(methods,vers=version,split='tightdev'))))
if __name__=='__main__':
    import sys
    os.chdir(root)
    if len(sys.argv)==1:check()
    else:prescription(sys.argv[1])

