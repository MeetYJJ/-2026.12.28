#!/usr/bin/python3
from common import *
def jobs(version):
    return dict(version=version,generator='bin/unfiltered',design=[dict(type='plain',start=670000,size=80)])
def check(g):
    assert len(g['scenes'])==16
    index={(o['n'],o['width']):o for o in g['scenes']}
    blocked=0
    for width in [88,104,128,154]:
        for n in [1,3,6,9]:
            item=index[n,width]
            assert len(item['geom'])==9+n
            assert item['geom']==index[9,width]['geom'][:9+n]
            r=item['barrier']
            if r['blocked']:
                assert 5<r['cut']<310
                blocked+=1
    return blocked
def smoke():
    with Pipe('bin/unfiltered') as make:
        for s in range(9800,9816):
            f=make(dict(type='plain',seed=s));print(s,check(f),'of',len(f['scenes']),'blocked')
            assert f==make(dict(type='plain',seed=s))
        def plate(a,b):
            return dict(c=[(a+b)/2,155,0],h=[(b-a)/2,2,150],radius=0,tag='panel',
                        r=[[1,0,0],[0,1,0],[0,0,1]])
        for d in [0,18,52,59,60,61,82]:
            j=make(dict(probe=dict(geom=[plate(-140,-d/2),plate(d/2,140)]),width=110,y=155))
            assert j['blocked']==(d<60),(d,j)
            print('barrier',d,j)
        print('PASS conservative blockage and nested pieces')
if __name__=='__main__':os.chdir(root);smoke()

