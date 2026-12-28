#!/usr/bin/python3
"""Synthetic depth objectives for explicit tests of target switching and fallback."""
from check import *
def exercise():
    I=np.eye(3).tolist()
    # A 1.6 mm square is narrower than the 6.875 mm pitch here.
    def tile(i,j,a,z=200):
        d=(z-.25)*1.1/32
        return dict(c=[(i-31.5)*d,z,(23.5-j)*d],h=[a,.25,a],r=I,tag='synthetic',radius=0)
    tests=[
        ([],None,'absent'),
        ([tile(39,18,.8)],[39.,18.],'peak'),
        ([tile(47,19,14.),tile(30,26,8.)],[30.,26.],'centroid'),
        ([tile(24,10,8.),tile(47,18,15.)],[24.,10.],'centroid'),
        ([tile(25,23,8.,100),tile(45,22,11.,300)],[45.,22.],'centroid')]
    # For the fourth case a smaller near component and a larger
    # farther component are deliberately both eligible.
    for k in ['rigid','pcc']:
        with Pipe('centering/'+k) as sim:
            options={'override':dict(task=dict(fit=fitting()))} if k=='pcc' else {}
            stat=collections.Counter()
            for geom,u,mode in tests:
                w=dict(geom=geom)
                for method in ['Servo','Switch','Blob']:
                    law=candidates()[method+'_06']
                    x=sim(request(w,law,99912,full=True,one=True,**options))
                    r=x['steps'][0];t=r['plan']['extra']
                    verify_frame(r,law,0,np.zeros(2))
                    assert mode==t['mode'] and (u is None or np.allclose(t['aim']['pixel'],u)),(mode,u,t)
                    stat[mode]+=1
            print('PASS',stamp(),k,dict(stat),flush=True)
if __name__=='__main__':os.chdir(root);exercise()

