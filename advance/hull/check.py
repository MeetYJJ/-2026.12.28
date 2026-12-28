#!/usr/bin/python3
"""Independent reconstruction of the recorded positive-support witnesses.
The original world is consulted only to falsify results after a run."""
from worlds import *
import depth
import numpy as np
from replays import subset
def envelope():
    rows=[]
    for l in np.linspace(0,14,141):
        theta=abs(alignment([l,0.])[0]);assert theta<.176
        t=np.linspace(0.,1.,512)
        # Positions at the greatest insertion. Earlier insertions shift
        # each material point toward -y and can only decrease its reach.
        a=88*t*np.sinc(t*theta/(2*pi))
        y1=-129+a*np.cos(.5*theta*t)
        x1=a*np.sin(.5*theta*t)
        x2=x1[-1]+a*np.sin(theta*(1-t*.5))
        y2=y1[-1]+a*np.cos(theta*(1-t*.5))
        np.testing.assert_allclose(x2[-1],l/.91,rtol=1e-11,atol=1e-9)
        max_y=y2[-1]+264
        bound=30.02+.11*l
        assert max_y>=310 and y1[-1]<-24
        rad=np.sqrt(np.maximum(0,900-np.maximum(6-y2,0)**2))
        circle=(rad+np.abs(x2-l)).max()
        analytic=max(30+.094*l/.91,math.sqrt(756)+.238*l/.91)
        assert bound>analytic>=circle-1.e-9
        rows.append(dict(offset=l,theta=theta,terminal_y=max_y,required=bound,analytic=analytic,sampled=circle))
    save_csv('analysis/hull_profile/enclosure.csv',rows)
    print('PASS',stamp(),'insertion envelope',len(rows),'radii, max theta',rows[-1]['theta'],'rad, final y',rows[-1]['terminal_y'])
def shadow(w,d):
    # Exact slack of the claimed common *disk* against the planar faces of
    # each convex aperture or the inward projection of the protruding pin.
    R=30.02+.11*np.linalg.norm(d)
    o=1000.
    for g in w['geom']:
        if g['tag']=='leaf':
            e=np.asarray(g['r'])[0,[0,2]]
            o=min(o,e@(np.asarray(g['c'])[[0,2]]-d)-g['h'][0]-R)
        if g['tag']=='pin':
            f=np.asarray(g['c'])[[0,2]];b=np.asarray(g['h'])[[0,2]]-f
            t=np.clip((d-f)@b/(b@b),0.,1.)
            o=min(o,np.linalg.norm(d-f-t*b)-R-g['radius'])
        if g['tag']=='closed':o=-R
    return float(o)
def proof(w,r):
    st=r['steps']
    t=next(j for j,x in enumerate(st) if 'gate_ok' in x.get('plan',{}).get('extra',{}))
    x=st[t]['plan']['extra']
    N=144
    order=np.array(x['proof']['source'],dtype=np.int64).reshape(6,N)
    b=np.array(x['proof']['support']).reshape(6,N)
    present=order>=0
    assert (b[~present]==-1.e6).all()
    # Derive each claimed support value from its own (frame,pixel).
    k,j=np.nonzero(present)
    e=order[k,j]
    iv,pix=e//3072,e%3072
    assert (iv<=t).all()
    a=np.arange(N+1)*2*np.pi/N
    normals=np.column_stack([np.cos(a),np.sin(a)])
    oi,dirs=zip(*(depth.rays(z) for z in st[:t+1]))
    origin=np.asarray(oi)[iv];ds=np.asarray(dirs)[iv,pix]
    z=np.array([s['range'] for s in st[:t+1]])[iv,pix]
    assert np.all(z>0) and np.all(origin[:,1]<6) and np.all(ds[:,1]>0)
    margin=origin[:,1]+ds[:,1]*z-11-5*k
    assert (margin>0).all()
    reach=np.stack([6+5*k,11+5*k],axis=1)
    q=origin[:,[0,2]][:,None,:]+((reach-origin[:,1,None])/ds[:,1,None])[:,:,None]*ds[:,[0,2]][:,None,:]
    weights=np.stack([normals[j],normals[j+1]],axis=2)
    values=np.min(q@weights,axis=(1,2));err=np.max(np.abs(values-b[k,j]),initial=0)
    assert err<1.e-8
    d=x['certified_d']
    D=normals@d
    slack=b.min(axis=0)-np.maximum(D[:-1],D[1:])-(30.02+.11*np.linalg.norm(d))
    assert abs(slack.min()-x['surplus'])<1.e-8
    assert x['gate_ok']==(slack.min()>1.e-6)
    if x['gate_ok']:
        assert shadow(w,np.asarray(d))>0 or w['kind']=='pin'
        assert present.all()
    return dict(tick=t,supports=len(e),distinct_sources=len(set(e)),ray_difference=err,
             positive=int(x['gate_ok']),margin=float(slack.min()),true_margin=shadow(w,np.asarray(d)))
def replay(name,n,which):
    cfg,_=check_all(name);tab=[];clock=time.monotonic()
    with Pipe(cfg['program'],cwd=verify(cfg['version'])[0]) as sim:
        for count,(split,key) in enumerate(cases(cfg)):
            if count>=n:break
            ident=key['id'];worlds0=read(fpath(split,ident))['scenes']
            for tag in which.split():
                file=path(name,split,ident,tag)
                assert digest(file)==read(file.with_suffix('.ok'))['hash']
                for idx,(w,o) in enumerate(zip(worlds0,read(file))):
                    if not any('gate_ok' in s.get('plan',{}).get('extra',{}) for s in o['steps']):continue
                    req=task_request(cfg,tag,split,key,idx,w)
                    trial=sim(dict(req,full=True))
                    subset(o,trial)
                    row=proof(w,trial)
                    tab.append(dict(id=ident,tag=tag,idx=idx,status=trial['summary']['status'],
                                    ref=str(file),file_sha=digest(file),**row))
            if time.monotonic()-clock>45:
                print(stamp(),name,ident,len(tab),'support rechecks',flush=True)
                clock=time.monotonic()
    save_csv('analysis/'+name+'/support_check.csv',tab)
    print('PASS',stamp(),name,len(tab),'independent support rechecks',sum(x['supports'] for x in tab),
          'witnesses, max error',max(x['ray_difference'] for x in tab))
if __name__=='__main__':
    os.chdir(root)
    envelope()
    if len(sys.argv)>1:replay(sys.argv[1],int(sys.argv[2]),' '.join(sys.argv[3:]))

