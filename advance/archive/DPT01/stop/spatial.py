#!/usr/bin/python3
"""Independent offline audit of positive local certificates, using all past returns."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
from replays import subset
from scipy.spatial import cKDTree
def rebuild(frames):
    rays=[]
    j,i=np.indices((48,64))
    vt=1.10*((i.ravel()+.5)/32.-1.);wt=.825*(1.-(j.ravel()+.5)/24.)
    for f in frames:
        c=f['state']['cam'];p=np.array(c['p']);z=np.array(c['up']);y=np.array(c['f']);x=np.cross(y,z)
        R=np.r_[x[None,:],y[None,:],z[None,:]]
        v=np.c_[vt,np.ones_like(vt),wt]@R
        d=np.array(f['range'])
        rays.append(p+v[d>0]*(d[d>0]/np.linalg.norm(v[d>0],axis=1))[:,None])
    return np.concatenate(rays)
def independent(history,position,depth,radius):
    assert len(history)>0
    tree=cKDTree(history)
    center=np.asarray(position)[::2]
    y=position[1]+depth
    moves=np.array([[-1,-1],[-1,1],[1,-1],[1,1]])
    case=center[None,:];checks=0;slack=1.e4
    # The original branch checks the farthest corner of a cell from one
    # retained point. This separate proof uses raw points, different query
    # engine and a circumscribed disk bound, independently of those leaves.
    for k in range(21):
        h=radius/(2**k)
        dist=np.linalg.norm(np.maximum(0.,np.abs(case-center)-h),axis=1)
        case=case[dist<=radius+1.e-9]
        if len(case)==0:return k,checks,slack
        pts=np.c_[case[:,0],np.full(len(case),y),case[:,1]]
        d,_=tree.query(pts);checks+=len(d)
        ub=d+h*np.sqrt(2.)
        keep=ub>=30.-1.e-9
        if np.any(~keep):slack=min(slack,float(np.min(30.-ub[~keep])))
        if not np.any(keep):return k,checks,slack
        case=(case[keep,None,:]+.5*h*moves).reshape(-1,2)
    raise ValueError('inconclusive independent cover')
def examine(name,n=10):
    cfg,index=check_all(name)
    src=verify(cfg['version'])[0]
    target=Path('analysis')/name
    roster=collections.Counter()
    entries={(v['id'],v['tag']):v for v in index}
    out=[];pts=0
    with Pipe(cfg['program'],cwd=src) as replay:
        for x in get_csv(target/'prefixes.csv.gz'):
            if x['reason']!='cover' or roster[x['tag']]>=n:continue
            h=entries[x['id'],x['tag']];i=int(x['idx'])
            assert digest(h['file'])==h['hash']==x['sha']
            w=family(h['set'],x['id'])['scenes'][i]
            req=task_request(cfg,x['tag'],h['set'],h,i,w)
            o=replay(dict(req,full=True))
            subset(read(h['file'])[i],o)
            p=o['steps'][-1]['state']['tip']
            d=float(x['delta']);r=float(x['radius'])
            assert r==d*.94+req['policy']['tolerance'] and p[1]+d<=310
            data=rebuild(o['steps'])
            depth,visited,slack=independent(data,p,d,r)
            pts+=len(data);roster[x['tag']]+=1
            out.append(dict(run=name,id=x['id'],idx=i,tag=x['tag'],tick=x['tick'],y=p[1]+d,radius=r,
                            returns=len(data),levels=depth,visited=visited,margin=slack,file=x['file'],sha=x['sha']))
    save_csv(target/'recheck.csv',out)
    print('PASS',stamp(),name,'certificates',len(out),'raw returns',pts,roster,flush=True)
if __name__=='__main__':
    os.chdir(root)
    for s in sys.argv[1:]:examine(s)

