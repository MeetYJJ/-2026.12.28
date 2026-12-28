#!/usr/bin/python3
"""Check analytic cone inclusion from logged extrinsics at both monitor times."""
from check import DEST,EXT
from base import *
import numpy as np

def project(P,r,par):
    x0=np.array(r)-P['eye']
    z=np.einsum('ij,ij->i',x0,P['up'])
    y=np.einsum('ij,ij->i',x0,P['f'])
    x=np.einsum('ij,ij->i',x0,P['right'])
    # Values in mm. Negative exactly when inside all five halfplanes and range.
    h=np.abs(x)-par['tan_x']*y
    v=np.abs(z)-par['tan_z']*y
    m=np.maximum.reduce([-y,h,v,np.linalg.norm(x0,axis=1)-par['far']])
    assert y[0]>0
    k=int(np.argmin(m))
    return dict(inside=int(sum(m<=0)),miss=float(m[k]),frame=k,
         first_h=h[0],first_v=v[0],x=x[0]/(par['tan_x']*y[0]),z=z[0]/(par['tan_z']*y[0]),
         worst_axis='wide' if h[0]>v[0] else 'short',frame_x=x[k],frame_y=y[k],frame_z=z[k])

def inspect(s,cfg,measure):
    index=int(s['idx'])
    w=family('curve_slots',s['id'])['scenes'][index]
    assert digest(s['original'])==s['digest']
    steps=read(s['original'])[index]['steps']
    C=[z['state']['cam'] for z in steps]
    P={k:np.stack([c[name] for c in C]) for k,name in (('eye','p'),('up','up'),('f','f'))}
    P['right']=np.cross(P['f'],P['up'])
    assert np.max(abs(np.linalg.norm(P['right'],axis=1)-1))<1.e-10
    r=np.array([float(s['foot_'+k]) for k in 'xyz'])
    old=project(P,r,cfg)
    assert old['inside']==int(s['cone'])
    edges=steps[-1]['execution'];end=edges[-1]
    begin=edges[-2]['command'] if len(edges)>1 else steps[-1]['state']
    a=np.array([begin['feed']]+begin['q'])
    b=np.array([end['command']['feed']]+end['command']['q'])
    states=[]
    for t in (end['safe_t'],end['until_t']):
        y=(1.-t)*a+t*b
        states.append(dict(feed=y[0],q=y[1:].tolist()))
    assert abs(states[0]['feed']-float(s['last']))<1.e-8
    assert np.max(np.abs(np.array(states[0]['q'])-end['stop']['q']))<1.e-10
    bounds=measure(dict(geom=[w['geom'][int(s['obj'])]],items=states,tol=1.e-7))
    result=[]
    for phase,base,d in zip(['safe','until'],['stop','witness'],bounds):
        assert d['lb']<=float(s[base+'_upper']) and float(s[base+'_lower'])<=d['ub']
        if s['status']=='contact' and phase=='until':assert d['lb']<=0
        new=project(P,d['surface'],cfg)
        out={k:s[k] for k in ('tag','id','idx','family','n','width','status','hit_returns','end_raw')}
        result.append(dict(**out,phase=phase,original_in=old['inside'],
              moved=np.linalg.norm(np.array(d['surface'])-r),
              lower=d['lb'],upper=d['ub'],gap_sign='positive' if d['lb']>0 else ('negative' if d['ub']<0 else 'uncertain'),
              foot_x=d['surface'][0],foot_y=d['surface'][1],foot_z=d['surface'][2],**new))
    return result
def main():
    verify_lock('throat-refine')
    verify_lock('throat')
    book=read(DEST/'audit.json')
    for k,v in book['outputs'].items():assert digest(DEST/k)==v
    for k,v in book['inputs'].items():assert digest(k)==v
    cfg=read('config/arm.json')['sensor']
    rows=get_csv(DEST/'events.csv')
    extended=[]
    with Pipe(EXT) as measure:
        for i,s in enumerate(rows):
            extended.extend(inspect(s,cfg,measure))
            if i%500==499:print(stamp(),i+1,'risk events',flush=True)
    assert len(extended)==2*book['n']
    save_csv(DEST/'projection.csv',extended)
    out=[]
    for tag in sorted(set(v['tag'] for v in extended))+['ALL']:
        for phase in ('safe','until'):
            sub=[r for r in extended if (tag=='ALL' or r['tag']==tag) and r['phase']==phase]
            count=lambda f:sum(bool(f(r)) for r in sub)
            out.append(dict(tag=tag,phase=phase,n=len(sub),pos=count(lambda r:r['gap_sign']=='positive'),
                neg=count(lambda r:r['gap_sign']=='negative'),zero=count(lambda r:r['gap_sign']=='uncertain'),
                out=count(lambda r:r['inside']==0),short=count(lambda r:r['inside']==0 and r['worst_axis']=='short'),
                wide=count(lambda r:r['inside']==0 and r['worst_axis']=='wide'),
                changed=count(lambda r:bool(r['inside'])!=bool(r['original_in'])),
                frame0=count(lambda r:r['frame']==0),closest=min(r['miss'] for r in sub),
                largest_shift=max(r['moved'] for r in sub)))
    save_csv(DEST/'projection-summary.csv',out)
    assert all(r['gap_sign']!='negative' for r in extended if r['phase']=='safe')
    print('PASS',stamp(),len(extended),'projections at safe and detection times')
if __name__=='__main__':main()

