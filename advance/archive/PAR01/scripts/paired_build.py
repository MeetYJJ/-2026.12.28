#!/usr/bin/python3
"""Check that instrumentation and separate diagnostic branches leave S06 unchanged."""
from validation import *
def without_time(x):
    if isinstance(x,list):return [without_time(k) for k in x]
    if isinstance(x,dict):return {k:without_time(v) for k,v in x.items() if not k.endswith('_ms')}
    return x
def run():
    primary=proposed()
    primary.update(choices('tune')[0]);primary.update(choices('lp_tune')[0])
    primary.update(P3='P3',P0='P0',Coverage='Coverage',Random='Random',Push='Push')
    a,_=verify('S06')
    nd=0
    with Pipe('bin/generate') as gen,Pipe(cwd=a) as old, Pipe() as new:
        for t in ['matrix','duct','mislead']:
            j=dict(type=t,seed=8003 if t!='duct' else 9003,counts=[6],widths=[70 if t!='duct' else 86])
            w=gen(j)['scenes'][0]
            for k,p in primary.items():
                q=request(w,p,11454)
                x,y=old(q),new(q)
                assert without_time(x)==without_time(y),(k,t)
                nd+=x['summary']['actions']
            print('PASS S06 and release build',len(primary),t,nd,flush=True)
    print('PASS matched action and trace fields, excluding timing')
if __name__=='__main__':os.chdir(root);run()

