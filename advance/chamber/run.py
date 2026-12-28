#!/usr/bin/python3
"""Engineering stress only. No changes to any candidate policy."""
from pathlib import Path
import sys,random,fcntl
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from formal import *
from replays import fk
from paired_build import without_time
import numpy as np
specs='nominal narrow clear62 wider front chamber large straight small'.split()
folder=Path('data/chamber')
def design():
    allpi=methods()
    def sensors(px,voxel=8,tol=2.e-5):
        return dict(sensor=dict(lo=[-232,-504,-184],hi=[232,840,184],width=px,height=3*px//4,voxel=voxel),task=dict(uncertified_mm=tol))
    scale=dict(base=sensors(64),half=sensors(32),twice=sensors(128),v4=sensors(64,4),v12=sensors(64,12),
               coarse=sensors(64,8,.02),fine=sensors(64,8,2.e-6))
    pi={k:allpi[k] for k in 'P0 P3F H0 R2 R4 TBSc Q8 Contour Straight'.split()}
    worlds={}
    for tag,(entrance,d,dx) in zip(specs,[(60,60,50),(60.1,60.1,50),(62,62,50),(70,70,50),(96,60,50),
                                         (80,80,50),(100,100,50),(70,70,0),(58,58,50)]):
        sections=[(0,0,entrance),(-dx,266.67,d),(dx,533.33,d)]
        g=[dict(center=[x,y,0],thickness=4,diameter=r) for x,y,r in sections]
        worlds[tag]=dict(inside=[400,800,300],bores=g)
    return dict(variants=scale,worlds=worlds,labels=pi,seed=72645)
def request(c,u,v,t,full):
    p=c['labels'][t]
    return dict(scene=c['worlds'][u],stream=c['seed'],policy=dict(method=p) if isinstance(p,str) else p,
                override=c['variants'][v],full=full)
def inspect(f,conf):
    # Count return depths and touched target cells strictly beyond the far
    # face of plate one. Coverage of this subset is kept separate from ROI.
    g=conf['sensor'];w=g['width'];h=g['height'];dy=268.67
    a=np.array(g['lo']);step=g['voxel'];nx,ny,_=np.ceil((np.array(g['hi'])-a)/step).astype(int)
    i,j=np.indices((h,w))
    ray=np.column_stack([1.10*((2*j.ravel()+1)/w-1),np.ones(w*h),.825*(1-(2*i.ravel()+1)/h)])
    ray/=np.linalg.norm(ray,axis=1)[:,None]
    def end(t):
        q=t['state']['cam'];f=np.array(q['f']);u=np.array(q['up']);right=np.cross(f,u)
        d=ray@np.stack([right,f,u])
        z=np.asarray(t['range'])
        assert len(z)==w*h
        return ((z>0)&((q['p'][1]+z*d[:,1])>dy+1.e-7)).sum()
    found=set();result=[]
    for i,t in enumerate(f['steps']):
        prev=len(found)
        b=np.array((t.get('hit') or [])+(t.get('free') or []),dtype=np.int64)
        x,y,z=(a+step*(np.column_stack([b%nx,b//nx%ny,b//nx//ny])+.5)).T
        found.update(b[(x>=-100)&(x<100)&(y-step*.5>dy)&(y<420)&(z>=-100)&(z<100)].tolist())
        result.append(dict(tick=i,post_rays=int(end(t)),post=len(found),newpost=len(found)-prev,
                           total=t['seen'],tip_y=t['state']['tip'][1]))
    return result
def measured(f):
    data=[];last=0
    for i,t in enumerate(f['steps']):
        b=t['behind']
        data.append(dict(tick=i,post_rays=b['rays'],post=b['cells'],newpost=b['cells']-last,
                         total=t['seen'],tip_y=t['state']['tip'][1]))
        last=b['cells']
    return data
def test():
    c=design()
    with Pipe('chamber/sim') as sim:
        for u in ('nominal','front','straight'):
            for t in ('P0','H0','R2','Contour'):
                z=sim(request(c,u,'base',t,True))
                validate(z)
                summary=z['summary']
                assert summary['success']==0 or u=='straight'
                other=sim(request(c,u,'base',t,False))
                for k in ('summary','stream','method'):assert without_time(z[k])==without_time(other[k])
                assert [a['state']['q'] for a in z['steps']]==[a['state']['q'] for a in other['steps']]
                for r in z['steps']:
                    p=r['state']
                    line,_,pos,*_=fk(p['q'],p['feed'],False)
                    assert np.max(abs(line[-1]-p['tip']))<1.e-8 and np.max(abs(pos-p['cam']['p']))<1.e-8
                x=inspect(z,c['variants']['base']);assert x==measured(z)==measured(other)
                print('PASS',u,t,summary['status'],summary['y'],'ROI',summary['roi_after'],'strictly after plate',x[-1]['post'],flush=True)
                if u=='straight' and t=='R2':assert summary['success']==1
def freeze():
    fixed('chamber/config.json',encode(design())+b'\n')
    names=[str(p) for p in Path('chamber').iterdir() if p.is_file()]+['docs/三腔圆孔工况.md','manifests/final-inputs.lock']
    fixed('manifests/chamber.lock',''.join(digest(p)+'  '+p+'\n' for p in sorted(names)).encode())
def run(recalc=False):
    for s in Path('manifests/chamber.lock').read_text().splitlines():
        h,p=s.split('  ',1);assert digest(p)==h,p
    assert design()==read('chamber/config.json');cfg=design();idx=[];rows=[];history=[]
    jobs=[(u,v,t) for u in specs for v in cfg['variants'] for t in cfg['labels']]
    random.Random(12402).shuffle(jobs)
    folder.mkdir(parents=True,exist_ok=True)
    guarded=(folder/'guard.lck').open('w');fcntl.flock(guarded,fcntl.LOCK_EX|fcntl.LOCK_NB)
    lock=digest('manifests/chamber.lock')
    with Pipe('chamber/sim') as sim,(folder/'events.jsonl').open('a',buffering=1) as events:
        for u,v,t in jobs:
            dest=folder/'parts'/u/v/(t+'.json.gz');ok=dest.with_suffix('.ok')
            cmd=request(cfg,u,v,t,False);key=sha(encode([cmd,lock]))
            if ok.exists():
                mark=read(ok);assert mark['key']==key and mark['hash']==digest(dest)
                trace=read(dest)
                if recalc:
                    z=sim(cmd)
                    assert without_time(trace['episode'])==without_time(z) and trace['post']==measured(z)
            else:
                z=sim(cmd);validate(z)
                trace=dict(episode=z,post=measured(z));dump(dest,trace)
                mark=dict(world=u,variant=v,tag=t,key=key,file=str(dest),hash=digest(dest))
                dump(ok,mark);events.write(encode(dict(utc=stamp(),**mark)).decode()+'\n')
            idx.append(mark);s=trace['episode']['summary'];post=trace['post']
            if u in ('small','nominal'):assert not s['success'] and s['y']<=-2+1.e-6
            if u=='front':assert not s['success'] and s['y']<=264.67+1.e-6
            first=cfg['worlds'][u]['bores']
            report=dict(world=u,variant=v,tag=t,front=first[0]['diameter'],gate=first[1]['diameter'],offset=first[2]['center'][0],
                frames=s['frames'],actions=s['actions'],success=s['success'],status=s['status'],y=s['y'],roi0=s['roi_init'],
                roi=s['roi_after'],den=s['roi_total'],gain=(s['roi_after']-s['roi_init'])/s['roi_total'],
                rays0=post[0]['post_rays'],rays=sum(q['post_rays'] for q in post),
                post0=post[0]['post'],post=post[-1]['post'],added=post[-1]['post']-post[0]['post'],
                post_total=trace['episode']['steps'][0]['behind']['total'],
                peak_deg=s['max_deg'],spool=s['max_spool'],file=str(dest),hash=mark['hash'])
            rows.append(report);history.extend(dict(world=u,variant=v,tag=t,**z) for z in post)
            if len(idx)%50==0:print(stamp(),len(idx),'/',len(jobs),flush=True)
    fixed(folder/'index.json',encode(idx)+b'\n')
    rows.sort(key=lambda r:(r['world'],r['variant'],r['tag']))
    save_csv('analysis/chamber/all.csv',rows)
    save_csv('analysis/chamber/frames.csv',history)
    save_csv('analysis/chamber/nominal.csv',(r for r in rows if r['variant']=='base'))
    w={(r['world'],r['variant'],r['tag']):r for r in rows}
    assert len(w)==len(jobs)
    for u in specs:
        for v in cfg['variants']:
            x,y=[w[u,v,k] for k in ['R2','H0']]
            assert all(x[k]==y[k] for k in x if k not in ('tag','file','hash'))
    print('PASS all chamber runs',len(rows),'same results H0 and R2',flush=True)
if __name__=='__main__':
    os.chdir(root)
    {'smoke':test,'freeze':freeze,'run':run,'replay':lambda:run(True)}[sys.argv[1]]()

