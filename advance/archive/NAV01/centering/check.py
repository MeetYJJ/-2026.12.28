#!/usr/bin/python3
"""No experiment draws. Check independent image target, scoring and unchanged selectors."""
from pathlib import Path
import sys,math,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'curve'))
from base import *
from check_fit import untime
import numpy as np
from scipy import ndimage
def candidates():
    labels={}
    def put(tag,items):
        assert len(items)==8
        for j,r in enumerate(items):
            labels['%s_%02d'%(tag,j)]=dict(method=tag,**r)
    fractions=[.35,.50,.65,.8]
    put('Switch',[dict(eta=r,tau=t) for r in fractions for t in [.09,.22]])
    put('Servo',[dict(eta=r,kappa=t) for r in fractions for t in [.05,.30]])
    put('Blob',[dict(eta=r,smooth=t) for r in fractions for t in [0,.38]])
    put('QServo',[dict(quantile=q,kappa=k,smooth=v) for q in [.4,.6] for k in [.05,.30] for v in [0,.38]])
    return labels
def limit(u,t):
    return u/max(1,np.linalg.norm(u)/t)
def error(c,b):
    a=b-np.array(c['p'])
    return float(np.arctan2(np.linalg.norm(np.cross(a,c['f'])),np.dot(a,c['f']))) if np.linalg.norm(a)>1e-9 else math.pi
def verify_frame(row,law,tick,prior):
    pi=row['plan'];a=row['state'];f=a['cam']
    info=pi['extra'];method=law['method']
    mat=np.column_stack([np.cross(f['f'],f['up']),f['f'],f['up']])
    j,i=np.indices((48,64));k=32/1.1;cx,cy=31.5,23.5
    d=np.array(row['range']).reshape(j.shape)*k/np.sqrt((i-cx)**2+(j-cy)**2+k*k)
    val=d[d>0];quantile=method=='QServo'
    guide=np.array([0.,340.,0.]);local=mat.T@(guide-f['p'])
    mid=np.array([cx,cy])
    mark=np.clip(mid+local[[0,2]]*[k,-k]/local[1],[0.,0.],[63.,47.]) if local[1]>1e-10 else mid
    assert np.linalg.norm(mark-info['pointer'])<1e-8
    if val.size:
        threshold=float(np.percentile(val,law['quantile']*100)) if quantile else d.max()*law['eta']
        labels,n=ndimage.label(d>=(threshold-(1.e-9 if quantile else 0.)))
        comps=[]
        for r in range(1,n+1):
            sel=labels==r
            size=sel.sum()
            if size<(1 if quantile else 6):continue
            p=np.argwhere(sel).mean(axis=0)[::-1]
            depth=threshold if quantile else float(np.median(d[sel]))
            comps.append((0 if quantile else float(np.linalg.norm(p-mark)**2),-size,r,p,depth))
        if comps:
            _,_,_,pix,depth=min(comps,key=lambda t:t[:3])
            mode='quantile' if quantile else 'centroid'
        else:
            # If a plane has depth ties, sub-ulp optical-axis conversions
            # may change the index. Verify the chosen one is also a peak.
            assert not quantile
            mode='peak';depth=float(val.max())
            pix=np.array(info['aim']['pixel'])
            assert abs(d[int(pix[1]),int(pix[0])]-depth)<1e-8
        assert np.linalg.norm(pix-info['aim']['pixel'])<1e-7
        vec=[(pix[0]-cx)/k,1.,(cy-pix[1])/k]
        target=f['p']+depth*(mat@vec)
    else:target=guide;mode='absent'
    assert mode==info['mode'] and np.linalg.norm(target-info['aim']['target'])<2e-8
    ec=error(f,target);assert abs(ec-info['angle'])<4e-8
    g=target-a['tip'];g/=np.linalg.norm(g)
    w=limit(g[[0,2]]/max(.15,g[1]),.94)
    s=law.get('smooth',0);u=limit((1-s)*w+s*prior,.86)
    assert np.linalg.norm(u-info['target'])<2e-8
    want=ec>law.get('tau',.09) and a['feed']+22*(24-tick)>=340
    if method=='Switch':assert want==info['pause']
    n=err=0;values=[]
    assert pi['trials']==135
    rows=pi.get('candidates',[])
    for c in rows:
        e=error(c['end']['cam'],target);q=c['ds']/22
        if method=='Blob':
            merit=.44*q-float(np.sum((u-c['u'])**2))
        elif method=='Switch':
            priority=1 if q>0 else (2 if want and e<ec else 0)
            merit=12*priority+.05*q-e*e
        else:merit=law['kappa']*q-e*e
        n+=1;err=max(err,abs(c['score']-merit));values.append(merit)
    assert err<2e-7,err
    if pi['chosen']>=0:
        sel=rows[pi['chosen']]
        assert pi['score']==sel['score'] and pi['rank']==sel['rank']
        assert max(values[i] for i,z in enumerate(rows) if z['why']!='known_path')<=pi['score']+2e-7
    return n,err,mode
def check():
    kit=candidates()
    for model,ori in [('rigid','bin/sim'),('pcc','curve/select')]:
        setup={'override':dict(task=dict(fit=fitting()))} if model=='pcc' else {}
        frames=repeats=total=0;error_max=0.;modes=collections.Counter();pauses=0
        with Pipe(ori) as archive,Pipe('centering/'+model) as sim:
            worlds=[read('data/curve_smoke/'+grp+'_'+str(seed)+'.json.gz')['scenes'][idx] for grp,seed,idx in
                   [('port',930001,3),('coil',940004,1),('coil',940003,4)]]
            worlds+=[read('data/scenes/control/'+k+'.json.gz')['scenes'][0] for k in ('free_690000','straight_690001','mislead_690005')]
            for i,w in enumerate(worlds):
                for name in ['R2','TBSc','Q8','Contour','Deep']:
                    arg=request(w,cfg('confirm')[name],17647,**setup)
                    x=archive(arg);y=sim(arg);validate(x);validate(y)
                    assert untime(x)==untime(y);repeats+=1
            for index,(label,v) in enumerate(sorted(kit.items())):
                i=(index%8)%len(worlds)
                a=sim(request(worlds[i],v,17647,full=True,one=index%8>1,**setup))
                validate(a)
                past=np.array([0.,-30.,0.]);prior=np.zeros(2)
                for tick,r in enumerate(a['steps']):
                    if 'plan' not in r:continue
                    n,err,mode=verify_frame(r,v,tick,prior)
                    modes[mode]+=1
                    error_max=max(error_max,err)
                    pauses+=int(r['plan']['extra'].get('pause',False))
                    total+=n;frames+=1
                    if 'execution' in r and r['plan']['ds']>1e-6:
                        p=np.array(r['execution'][-1]['command']['tip'])
                        if p[1]-past[1]>1:prior=limit((p-past)[[0,2]]/(p[1]-past[1]),.95)
                        past=p
            for name in ['QServo','Servo','Switch','Blob']:
                sealed=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
                arg=request(sealed,kit[name+'_04'],17647,full=True,one=True,**setup)
                a=sim(arg)['steps'][0]
                arg['scene']['geom'].append(dict(c=[-5,272,8],h=[5,7,12],r=np.eye(3).tolist(),tag='blind',radius=0))
                b=sim(arg)['steps'][0]
                assert a['range']==b['range'] and a['seen']==b['seen']==0 and a['plan']==b['plan']
            assert modes['quantile']>0 and modes['centroid']>0 and pauses>0
            print('PASS',stamp(),model,repeats,'unchanged controls',frames,'frames',total,'scores',error_max,'max abs.',dict(modes),pauses,'pause requests, 4 invisible-object interventions',flush=True)
if __name__=='__main__':
    os.chdir(root);check()

