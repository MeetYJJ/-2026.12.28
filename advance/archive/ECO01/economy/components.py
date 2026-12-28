#!/usr/bin/python3
"""Resolve motion components from execution records. No program or geometry changes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
import numpy as np
def spools(q,arc=False):
    a=q[:,0::2,None];b=q[:,1::2,None]
    k=np.arange(20)
    phase=(k//4-2)*np.pi/20+(k%4)*np.pi/2
    x=20*np.cos(phase);z=20*np.sin(phase)
    if arc:value=x*a-z*b
    else:
        y=16*np.cos(b)-z*np.sin(b)
        value=np.sqrt((x*np.cos(a)-y*np.sin(a)-x)**2+(x*np.sin(a)+y*np.cos(a)+16)**2+
                       (16*np.sin(b)+z*np.cos(b)-z)**2)-32
    return (value*(k//4>=np.arange(5)[:,None])).sum(axis=1)
def components(episode,arc=False):
    s=episode['summary'];states=[episode['steps'][0]['state']];tick=[];look=[]
    for i,t in enumerate(episode['steps']):
        for u in t.get('execution',[]):
            states.append(u.get('stop',u['command']))
            tick.append(i);look.append(t['plan']['ds']<1.e-8)
    q=np.array([x['q'] for x in states]);p=spools(q,arc)
    d=np.diff(q,axis=0);m=np.diff(p,axis=0)
    lengths=np.linalg.norm(d,axis=1)
    assert abs(lengths.sum()-s['q_motion'])<1.e-9
    assert abs(abs(m).sum()-s['sum_abs_spool'])<1.e-7
    parts=(d*d).reshape(len(d),5,2).sum(axis=2)/np.where(lengths>0,lengths,1.)[:,None]
    assert abs(parts.sum()-s['q_motion'])<1.e-9
    cords=abs(m).reshape(len(m),5,4).sum(axis=2)
    # Cable winding reversed later, counted only once in this diagnostic.
    reverse=(abs(m).sum()-abs(p[-1]-p[0]).sum())/2
    # Local triangle slack when two consecutive edges are replaced by a chord.
    def slack(d):
        l=np.linalg.norm(d,axis=1)
        return .5*(l[1:]+l[:-1]-np.linalg.norm(d[1:]+d[:-1],axis=1)).sum()
    return dict(ok=s['success'],risk=int(s['status'] in ('contact','uncertified')),
          y=s['y'],steps=s['actions'],motion=s['q_motion'],tip=np.linalg.norm(d[:,8:],axis=1).sum(),
          rear=np.linalg.norm(d[:,:8],axis=1).sum(),first=lengths[np.asarray(tick)==0].sum(),looks=np.dot(lengths,look),
          slack=slack(d),tip_slack=slack(d[:,8:]),cable=s['sum_abs_spool'],reverse=reverse,
          **{'q'+str(i+1):x for i,x in enumerate(parts.sum(axis=0))},
          **{'l'+str(i+1):x for i,x in enumerate(cords.sum(axis=0))})
def design():
    return dict(R2='r4dev',R4='r4dev',TBSc='tcdev',Q8='devbase',Deep='devbase',Contour='devbase')
def analyze(runs,name,arc=False):
    d=Path('analysis/economy')
    rows=[]
    for label,batch in runs.items():
        c,_=check_all(batch)
        if name=='analytical':assert c['methods'][label]==read('data/confirm/run.json')['methods'][label]
        for split,v in cases(c):
            p=path(batch,split,v['id'],label)
            assert digest(p)==read(p.with_suffix('.ok'))['hash']
            for i,episode in enumerate(read(p)):
                x=components(episode,arc)
                rows.append(dict(id=v['id'],idx=i,type=v['id'].split('_')[0],tag=label,**x))
        print(stamp(),name,label,len(rows),flush=True)
    save_csv(d/(name+'.csv.gz'),rows)
    subset=collections.Counter((v['id'],v['idx']) for v in rows if v['ok'])
    geom=collections.Counter((v['id'],v['idx']) for v in rows)
    assert all(x==len(runs) for x in geom.values()) and len(rows)==len(geom)*len(runs)
    out=[]
    for fam in ['all']+sorted(set(r['type'] for r in rows)):
        for scope in ['all','common']:
            for k in runs:
                z=[r for r in rows if r['tag']==k and (r['type']==fam or fam=='all')
                       and (scope=='all' or subset[r['id'],r['idx']]==len(runs))]
                assert z
                out.append(dict(family=fam,scope=scope,tag=k,n=len(z),**{f:np.mean([t[f] for t in z]) for f in x}))
    save_csv(d/(name+'_total.csv'),out)
    print('PASS',stamp(),name,len(rows),len(geom),len(out),flush=True)
if __name__=='__main__':
    os.chdir(root);k=sys.argv[1]
    if k=='analytical':analyze(design(),k)
    else:analyze(dict.fromkeys(sys.argv[2:],k),k,k.startswith('curve'))

