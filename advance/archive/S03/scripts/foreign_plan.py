#!/usr/bin/python3
from batch import *
def held(vers):
    return dict(version=vers,generator='bin/ood',design=[
        dict(type=key,start=610000+10000*i,size=100)
        for i,key in enumerate(('iris','fork','helix','lattice'))])
def diameter(vers):
    return dict(version=vers,generator='bin/ood',design=[
        dict(type='diameter',start=680000+i,size=1,width=d)
        for i,d in enumerate((56,59.9,60,60.1,61,62,64,66,70,74,84))])
def checks():
    # Construction only: no policies or seeded holdout episodes in this test.
    with Pipe('bin/ood') as generate,Pipe('bin/generate') as confirm:
        for key in ('iris','fork','helix','lattice'):
            att=[]
            for k in range(12):
                g=generate(dict(type=key,seed=9700+k));w=g['scenes'][0]
                if key=='lattice':
                    assert 'cert' not in g
                else:
                    r=confirm(dict(confirm=w,witness=g['witness'],margin=.35))
                    assert r['ok'] and r['lower']>=.35
                    att.append(g['cert']['attempts'])
            print('PASS',key,'12 generator checks, certificate construction attempts',att)
        for job in expand(diameter('debug')):
            g=generate(job);w=g['scenes'][0]
            straight=[dict(feed=22*i,q=[0]*10) for i in range(17)]
            j=confirm(dict(confirm=w,witness=straight,margin=0.))
            print('diameter',job['width'],'zero curvature swept gap',j['min_sample'],j['ok'])
            assert j['ok']==(job['width']>60)
if __name__=='__main__':os.chdir(root);checks()
