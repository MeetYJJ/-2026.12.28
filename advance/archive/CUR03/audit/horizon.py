#!/usr/bin/python3
"""Development evidence only. Use old control outputs and already observed ranges.
The actual nearest aperture centre is used after the fact, never as a target."""
from depth import *
from metrics import *
def query(points,p,u):
    mu=np.array([u[0],1.,u[1]])
    z=points-p
    t=(z@mu)/(mu@mu)
    initial=np.sum(z*z,axis=1)
    result={}
    for d in (80,112,144,176):
        w=t.clip(0,d)
        l=initial-(mu@mu)*w*(2*t-w)
        k=l.argmin()
        result['d'+str(d)]=min(85.,float(np.sqrt(max(0.,l[k]))-30.))
        if d==80:
            result['depth80']=float(w[k])
            for axis,v in zip('xyz',points[k]):result['hit_'+axis]=v
    return result
def calc():
    spec,index=check_all('curve_dev')
    output=Path('analysis/mechanisms/horizon')
    episodes={};candidates=[];measured=[];errors=[]
    failed=[v for v in get_csv('analysis/curve_dev/events.csv.gz') if v['tag']=='R2']
    assert len(failed)==10
    with Pipe(spec['program'],cwd=root/'archive'/spec['version']) as machine:
        for ev in failed:
            sceneID=ev['id'];i=int(ev['idx']);file=ev['file'];j=(sceneID,i)
            x=next(r for r in index if r['id']==sceneID and r['tag']=='H0')
            assert digest(file)==ev['file_sha'] and digest(x['file'])==x['hash']
            r2=read(file)[i]
            src=read(x['file'])[i]
            w=family('curve_dev',sceneID)['scenes'][i]
            req=task_request(spec,'H0','curve_dev',x,i,w)
            ob=machine(dict(req,full=True))
            subset(src,ob)
            ledger={};n=0
            for tick,z in enumerate(ob['steps']):
                a=r2['steps'][tick]
                r=src['steps'][tick]
                assert r['state']==a['state'] and a.get('execution')==r.get('execution')
                o,D=rays(z)
                y=np.array(z['range'])
                for pt in o+y[y>0,None]*D[y>0]:
                    ledger.setdefault(tuple(np.floor(pt/2.6).astype(int)),pt)
                if 'plan' not in z:continue
                h=z['plan'];ak=h['chosen']
                if ak<0:continue
                p=np.array(z['state']['tip'])
                # Pick the next physical cross-section only to label the mistake;
                # none of the following scores receives its coordinates.
                targets=sorted((u['c'][1],u) for u in w['ports'] if u['c'][1]-p[1]>20)
                if not targets:continue
                goal=np.array(targets[0][1]['c'])
                target=goal-p;direction=target[[0,2]]/target[1]
                opts=h['candidates'];best=opts[ak];f=float(best['ds'])
                indexes=[k for k,u in enumerate(opts) if u['ds']==f]
                ix=min(indexes,key=lambda k:np.linalg.norm(np.array(opts[k]['u'])-direction))
                ids=sorted(set([ak,ix]))
                selected=[]
                for k in ids:
                    q=opts[k]
                    raw=query(np.array(list(ledger.values())),p,q['u'])
                    e=abs(raw['d80']-q['terms']['ray_mm'])
                    errors.append(e)
                    t=np.array(q['u'])
                    rec=dict(id=sceneID,idx=i,tick=tick,slot=q['order'],ds=f,tip_x=p[0],tip_y=p[1],tip_z=p[2],
                             next_x=goal[0],next_y=goal[1],next_z=goal[2],distance=target[1],
                             aim_x=direction[0],aim_z=direction[1],x=t[0],z=t[1],along=t@direction,
                             npoints=len(ledger),logged=z['points'],selected=int(ak==k),nearest=int(k==ix),
                             old=q['score'],gap=q['terms']['ray_mm'],error=e,**raw)
                    selected.append(rec);candidates.append(rec)
                if sceneID=='port_932004' and i==0 and tick==1:
                    measured=[dict(x=v[0],y=v[1],z=v[2]) for v in ledger.values()]
                left=next(r for r in selected if r['selected'])
                right=next(r for r in selected if r['nearest'])
                key=left['along']<0 and target[1]>80 and right['along']>0
                if key:n+=1
                if key and n==1:
                    episodes[j]=dict(id=sceneID,idx=i,tick=tick,depth=target[1],ds=f,slot=left['slot'],alternative=right['slot'],
                           direction=left['along'],aim=right['along'],old=left['old'],aligned=right['old'],
                           near=left['gap'],other_near=right['gap'],far=left['d144'],other_far=right['d144'])
            if j not in episodes:episodes[j]=None
    save_csv(output/'decisions.csv',candidates)
    save_csv(output/'opposite.csv',[v for v in episodes.values() if v])
    save_csv(output/'visible.csv.gz',measured)
    print('reconstructed',len(candidates),'poses',len(measured),'at diagnostic step',
          sum(v is not None for v in episodes.values()),'of',len(episodes),'opposed',max(errors),'gap residual',flush=True)
    assert max(errors)<1.e-6
    print('PASS',stamp(),'only depth history enters both gap calculations',flush=True)
if __name__=='__main__':
    os.chdir(root)
    calc()

