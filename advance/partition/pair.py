#!/usr/bin/python3
"""Reconstruct the first motion disagreement from archived depth only.
Classify which plate yielded each nearest point only after computing the score."""
from run import *
sys.path.insert(0,str(root/'audit'))
from depth import rays
from replays import grid,real,subset,validate_state,fk
import numpy as np
def cap(v,limit):return v/max(1.,np.linalg.norm(v)/limit)
def first_state(u,v):
    return next(i for i,(a,b) in enumerate(zip(u['steps'],v['steps'])) if a['state']!=b['state'])
def lookup(points,a,b):
    v=np.subtract(b,a);d=points-a
    t=np.clip((d@v)/(v@v),0.,1.)
    L=np.linalg.norm(d-np.outer(t,v),axis=1)
    i=L.argmin()
    return L[i]-30,int(i),t[i],a+t[i]*v
def history(frames):
    saved={};origin=[]
    p0=frames[0]['state']['tip']
    last=np.asarray(p0);prior=np.zeros(2)
    for t,r in enumerate(frames):
        a,D=rays(r);z=np.asarray(r['range'])
        validate_state(r['state'],False)
        if t>0 and frames[t-1]['plan']['ds']>1.e-6:
            v=np.asarray(r['state']['tip']);dy=v[1]-last[1]
            if dy>1.:prior=cap((v-last)[[0,2]]/dy,.95)
            last=v
        for j in np.flatnonzero(z>0):
            x=a+z[j]*D[j]
            key=tuple(np.floor(x/real['task']['cloud_spacing']).astype(int))
            if key not in saved:saved[key]=x;origin.append((t,int(j)))
        assert len(saved)==r['points'],(t,len(saved),r['points'])
    return np.stack(list(saved.values())),origin,prior
def label(objs,x):
    def distance(o):
        assert not o['radius']
        d=np.abs(np.array(o['r'])@(x-np.asarray(o['c'])))-o['h']
        return np.linalg.norm(np.maximum(d,0.))+max(0.,-np.max(d))
    ds=[distance(o) for o in objs]
    assert min(ds)<1.e-6
    return int(np.argmin(ds))
def inspect(sim,second,z,meta,pair):
    frames={}
    k=meta['tag']
    for l,world,t in [('A',pair[0],1),('D',pair[1],2)]:
        e=z[l]
        trace=(sim if k=='R2' else second)(request(world,e['method'],meta['stream'],full=True))
        subset(e,trace)
        frames[l]=trace['steps']
    tick=first_state(z['A'],z['D'])-1
    assert tick==11
    def at(p):return frames[p][tick]
    # The choice and the collider see no ground-truth plate identifiers.
    records=[];curves=[]
    for branch in 'AD':
        X,times,u=history(frames[branch][:tick+1]);p=np.array(at(branch)['state']['tip'])
        g=cap(-p[[0,2]]/max(50.,330.-p[1]),.88)
        for proposal in 'AD':
            ref=at(proposal);a=ref['plan']
            ds=a['ds'];h=np.array(a['u'])
            end=p+80*np.array([h[0],1.,h[1]])
            margin,index,t,q=lookup(X,p,end)
            nom=12*ds/22-2*((u-h)@(u-h)+(g-h)@(g-h))
            score=nom+min(20.,margin)
            active=proposal==branch
            if active:
                assert abs(score-a['score'])<1.e-8,(a['score'],score,u,g,h,margin)
            # Endpoint score across point clouds. The physical next state
            # exists under both obstacle sets, as shown by A/B and C/D.
            command=ref['execution'][-1]['command']
            loc=fk(command['q'],command['feed'],False)[0]
            clear=min(lookup(X,v,w)[0] for v,w in zip(loc,loc[1:]))
            obj=label(pair[int(branch=='D')]['geom'],X[index]);old,new=times[index]
            r=dict(tag=k,env=branch,tick=tick,stream=meta['stream'],from_path=proposal,slot=a['extra']['slot'],
                 ux=h[0],uz=h[1],ds=ds,actual=int(active),points=len(X),nominal=nom,margin=margin,score=score,
                 endpoint=clear,obj=obj,frame=old,pixel=new,depth=80*t)
            for name,d in [('tip',p),('hit',X[index]),('line',q),('end',end)]:
                for c,j in zip('xyz',d):r[name+'_'+c]=j
            records.append(r)
        for i,r in enumerate(frames[branch]):
            p=r['state']['tip'];a=r.get('plan',{})
            curves.append(dict(tag=k,env=branch,stream=meta['stream'],t=i,x=p[0],y=p[1],z=p[2],
                          seen=r['seen'],feed=r['state']['feed'],ds=a.get('ds',''),slot=a.get('extra',{}).get('slot',-1),
                          score=a.get('score',''),n=r['points']))
    return records,curves
def process_pair():
    lock,cfg,src=fixed_sources();check_one('pair',lock,cfg,src)
    ptr,records=pointer('pair',lock)
    scores=[];tracks=[];results=[]
    with Pipe('bin/sim') as sim,Pipe('opening/rigid') as alt:
        for row,(meta,pair,ctrl) in zip(records,context('pair',*src)):
            assert row['setup']==meta
            z=row['runs']
            a,b=inspect(sim,alt,z,meta,pair)
            scores+=a;tracks+=b
            for l,e in z.items():
                s=e['summary'];c=e['steps'][-1].get('execution',[{}])[-1]
                results.append(dict(tag=meta['tag'],stream=meta['stream'],arm=l,env=pair[designs[l][0]]['n'],
                    image=pair[designs[l][1]]['n'],first=e['steps'][0]['plan']['extra']['slot'],status=s['status'],
                    initial=s['roi_init'],end_y=s['y'],frames=s['frames'],hit=c.get('obj',''),link=c.get('link',''),
                    file=ptr['file'],sha=ptr['sha']))
            assert all(z[m]['summary']['status']==z[p]['summary']['status'] for m,p in ['AB','CD'])
    for v in [scores,tracks]:
        same=lambda x:{k:y for k,y in x.items() if k!='stream'}
        assert len(v)%2==0 and list(map(same,v[:len(v)//2]))==list(map(same,v[len(v)//2:]))
    dest=out/'diagnosis'
    save_csv(dest/'scores.csv',scores);save_csv(dest/'tracks.csv',tracks);save_csv(dest/'outcomes.csv',results)
    print('PASS',stamp(),len(scores),'cross-scores',len(tracks),'full-depth scans',len(results),'runs')
if __name__=='__main__':
    os.chdir(root);process_pair()

