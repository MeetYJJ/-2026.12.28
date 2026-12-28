#!/usr/bin/python3
"""Export the independent local certificate for a preselected validation trace."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stop'))
from spatial import *
from replays import validate_state
sys.path.insert(0,str(root/'curve'))
from base import verify_lock
def make():
    verify_lock('stop-selection')
    name='stop_val'
    # First certificate in the validation recheck, irrespective of outcome
    row=next(iter(get_csv('analysis/stop_val/recheck.csv')))
    assert row['tag']=='Cover' and row['id']=='plain_961000' and int(row['idx'])==4
    ident=row['id'];n=int(row['idx']);tag=row['tag'];dest=Path('analysis/stop_detail')
    cfg,idx=check_all(name)
    ref,=[x for x in idx if x['tag']==tag and x['id']==ident]
    assert ref['hash']==row['sha']==digest(row['file'])
    world=family(name,ident)['scenes'][n]
    ask=task_request(cfg,tag,name,ref,n,world)
    with Pipe(cfg['program'],cwd=verify('STOP01')[0]) as sim:
        rec=sim(dict(ask,full=True))
    subset(read(row['file'])[n],rec)
    for st in rec['steps']:validate_state(st['state'],False)
    last=rec['steps'][-1]
    x=last['plan']['extra']
    assert x['stop']=='cover'
    cloud=rebuild(rec['steps']);p=last['state']['tip']
    depth,visited,bound=independent(cloud,p,x['delta'],x['radius'])
    assert depth==int(row['levels']) and visited==int(row['visited']) and bound==float(row['margin'])
    # Recheck explicitly the covering ball of every accepted leaf in the
    # independently reconstructed tree, and record the point as witness.
    cells=[]
    c=np.asarray(p)[::2];r=x['radius']
    tree=cKDTree(cloud);checked=0
    def prove(o,h,k):
        nonlocal checked
        if np.linalg.norm(np.maximum(0.,np.abs(o-c)-h))>r+1.e-9:return
        point=np.array([o[0],x['y'],o[1]])
        dist,i=tree.query(point);checked+=1
        margin=30-(dist+np.sqrt(2.)*h)
        if margin>1.e-9:
            t=cloud[int(i)]
            far=np.array([abs(point[0]-t[0])+h,point[1]-t[1],abs(point[2]-t[2])+h])
            assert np.linalg.norm(far)<30.
            cells.append(dict(x=o[0],z=o[1],depth=k,half=h,margin=margin,point=i,
                              px=t[0],py=t[1],pz=t[2],farthest_norm=np.linalg.norm(far)))
            return
        assert k<depth+1
        for a in (-1.,1.):
            for b in (-1.,1.):prove(o+np.array([a,b])*h*.5,h/2,k+1)
    prove(c,r,0)
    assert checked==visited and min(t['margin'] for t in cells)==bound
    finite=cloud[np.abs(cloud[:,1]-x['y'])<30]
    grid=np.linspace(-1.12*r,1.12*r,211)
    xx,zz=np.meshgrid(grid+c[0],grid+c[1])
    d=tree.query(np.c_[xx.ravel(),np.zeros(xx.size)+x['y'],zz.ravel()])[0]
    save_csv(dest/'cover.csv',cells)
    save_csv(dest/'sample.csv.gz',(dict(x=v,z=w,gap=m-30) for v,w,m in zip(xx.ravel(),zz.ravel(),d)))
    info=dict(example=row,history_points=len(cloud),relevant_thickness=len(finite),center=c.tolist(),tip_y=p[1],
        radius=r,offset=x['delta'],y=x['y'],subdivision_depth=x['depth'],online=int(x['leaves']),online_bound=x['margin'],
        count=len(cells),n=211,source=digest(__file__),etc={'world':digest(fpath(name,ident)),'record':row['sha']})
    dump(dest/'proof.json',info)
    print('PASS',stamp(),info,flush=True)
if __name__=='__main__':
    os.chdir(root);make()

