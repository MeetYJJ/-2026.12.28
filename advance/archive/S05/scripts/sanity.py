#!/usr/bin/python3
import os,sys,copy
from common import *
def main():
    os.chdir(root)
    methods='P0 P3 A AR B C Coverage Axial Straight Random Deep Q8 Contour Work VisualWork H0'.split()+sys.argv[1:]
    with Pipe('bin/generate') as make,Pipe() as sim:
        def control(x):return make({'type':x,'seed':4242})['scenes'][0]
        sealed,free,edge,small,straight=[control(x) for x in ('sealed','free','edge','small','straight')]
        # A controlled intervention in the hidden half-space, all other
        # inputs, including the policy stream, held exactly equal.
        twin=copy.deepcopy(sealed)
        twin['geom'].append(dict(c=[-30,180,5],h=[22,15,14],r=[[1,0,0],[0,1,0],[0,0,1]],tag='invisible',radius=0))
        for method in methods:
            def probe(w):
                t=sim(request(w,method,one=True,full=True))['steps'][0]
                assert t['seen']==t['new']==0 and t['observation']['roi_visible']==0
                return sha(encode([t['plan'],t['range'],t['free'],t['hit']]))
            f=probe(sealed);g=probe(twin)
            assert f==g,(method,f,g)
            print('PASS hidden intervention',method,f)
        for key,scene in [('free',free),('straight',straight),('sealed',sealed),('edge',edge),('small',small)]:
            t=sim(request(scene,'Straight'))
            s=t['summary']
            print(key,s['status'],s['y'],s['roi_init'],s['roi_after'],s['max_deg'],s['feed'])
            if key in ('free','straight'):
                assert s['success'] and s['frames']==17 and s['max_deg']<1e-5
            else:
                assert s['success']==0
            if key=='sealed':assert s['roi_after']==0
        for seed in [8012,8018]:
            data=make(dict(type='matrix',seed=seed,counts=[1,2,4,6],widths=[70,80,94,112]))
            for w in data['scenes']:
                cert=make(dict(confirm=w,witness=data['witness'],margin=.4))
                assert cert['ok'] and cert['lower']>=.4
            print('PASS independently reloaded all 16 geometry witnesses',seed)
        a=sim(request(free,'H0'))
        assert a['summary']['success']
        assert a['summary']['roi_total']>=a['summary']['roi_after']>=a['summary']['roi_init']
        assert sum(t['new'] for t in a['steps'])==a['summary']['roi_after']
        print('PASS sanity')
if __name__=='__main__':main()
