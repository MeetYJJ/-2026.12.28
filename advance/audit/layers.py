#!/usr/bin/python3
"""Replay the first lexicographic U5 missing / U1 success case; reconstruct all sources.
The offline envelope enumerates every eligible measured ray, including those pruned
by the angular-midpoint rule. No extra depth frames or closed-loop decisions."""
import depth
from depth import *
D=Path('analysis/transit_layers')
N=144
a=np.arange(N+1)*2*np.pi/N
normal=np.column_stack([np.cos(a),np.sin(a)])
grid0=np.asarray([[.5*i*math.cos(j*math.pi/36),.5*i*math.sin(j*math.pi/36)] for i in range(29) for j in range(72 if i else 1)])
req=grid0@normal.T
required=np.maximum(req[:,:-1],req[:,1:])+(30.02+.11*np.linalg.norm(grid0,axis=1))[:,None]
def optimum(mat):
    v=mat.min(axis=0)-required
    val=v.min(axis=1)
    k=val.argmax()
    return int(k),float(val[k]),v[k]
def full(which):
    name='curve_transit_dev'
    cfg0,parts=check_all(name)
    rows=list(get_csv('analysis/'+name+'/branches.csv.gz'))
    s=[{(r['id'],int(r['idx'])) for r in rows if r['tag']==t and r['kind']=='joint' and r[k]==v}
        for t,k,v in [('U5','stop','missing_support'),('U1','success','1')]]
    available=sorted(s[0]&s[1])
    key,i=available[0]
    print(stamp(),key,i,'of',len(available),'qualifying cases')
    meta=next(x for split,x in cases(cfg0) if x['id']==key)
    w=family(name,key)['scenes'][i]
    res={}
    with Pipe(cfg0['program'],cwd=verify(cfg0['version'])[0]) as exe:
        for t in which:
            item=next(r for r in parts if r['tag']==t and r['id']==key)
            assert digest(item['file'])==item['hash']
            ask=task_request(cfg0,t,name,meta,i,w);ask['full']=True
            rec=exe(ask)
            validate(rec);subset(read(item['file'])[i],rec)
            dump(D/(t+'.json.gz'),rec)
            res[t]=rec['steps'][:9]
    for x,y in zip(res['U5'],res['U1']):
        assert x['state']==y['state'] and x['range']==y['range']
    physical=[]
    for k,f in enumerate(res['U5']):
        z=depth.audit(w,f);assert z['changed']==z['diff_free']==z['diff_hit']==0,z
        physical.append(dict(tick=k,**z))
    save_csv(D/'range.csv',physical)
    return dict(id=key,idx=i,count=len(available),max_depth=max(v['max_delta'] for v in physical)),res
def trace(sr,dx,tag):
    z=sr[-1]['plan']['extra']
    b=z['proof']
    mat=np.asarray(b['support']).reshape(-1,N);index=np.asarray(b['source']).reshape(-1,N)
    assert len(mat)==30//dx and index.min()>=0 and np.all(mat.min(axis=0)==z['current_bound'])
    frame=index//3072;pixel=index%3072
    centers,dirs=zip(*(depth.rays(f) for f in sr))
    p=np.asarray(centers)[frame];d=np.asarray(dirs)[frame,pixel]
    depthval=np.array([f['range'] for f in sr])[frame,pixel]
    y=(6+np.arange(len(mat))*dx)[:,None]
    ey=p[:,:,1]+d[:,:,1]*depthval
    assert np.all(ey>=y+dx+1.e-7-1.e-9)
    lo=p[:,:,[0,2]]+(y-p[:,:,1])[:,:,None]*d[:,:,[0,2]]/d[:,:,1,None]
    hi=lo+dx*d[:,:,[0,2]]/d[:,:,1,None]
    check=np.minimum.reduce([(xx*nn).sum(axis=2) for xx in (lo,hi) for nn in (normal[:-1],normal[1:])])
    err=np.max(np.abs(check-mat));assert err<1.e-7
    best,slack,v=optimum(mat)
    assert abs(slack-z['surplus'])<1.e-8 and np.linalg.norm(grid0[best]-z['certified_d'])<1.e-7
    cases=[]
    for k,j in np.ndindex(mat.shape):
        cases.append(dict(tag=tag,layer=k,sector=j,tick=int(frame[k,j]),pixel=int(pixel[k,j]),y0=int(y[k,0]),
            y1=int(y[k,0]+dx),end=ey[k,j],margin=mat[k,j]-required[best,j],margin_check=check[k,j]-required[best,j],
            h=mat[k,j],need=required[best,j],error=abs(check[k,j]-mat[k,j])))
    with np.errstate(invalid='raise'):
        # Enumerate actual rays for all sector endpoints. Adjacent layer
        # endpoint dot products are shared, no hidden width or normal used.
        p=np.repeat(np.asarray(centers),3072,axis=0)
        d=np.vstack(dirs);t=np.hstack([f['range'] for f in sr])
        e=p[:,1]+d[:,1]*t
        ok=(d[:,1]>1.e-8)&(t>0)&(e>=6+dx+1.e-7)
        p,d,e=p[ok],d[ok],e[ok]
        slope=d[:,[0,2]]/d[:,1,None]
        def endpoints(a):
            h=(p[:,[0,2]]+(a-p[:,1,None])*slope)@normal.T
            return np.minimum(h[:,:-1],h[:,1:])
        l=endpoints(6);mx=[]
        for k in range(len(mat)):
            y1=6+(k+1)*dx
            r=endpoints(y1)
            mx.append(np.minimum(l,r)[e>=y1+1.e-7].max(axis=0))
            l=r
        mx=np.array(mx)
        assert (mx>=mat-1.e-7).all()
    exact,b,t=optimum(mx)
    m,j=np.unravel_index(np.argmin(mat-required[best]),mat.shape)
    a=cases[m*N+j]
    res=dict(tag=tag,width=dx,pixels=len(set(index.flat)),entries=len(cases),err=err,slack=slack,dx=grid0[best,0],dz=grid0[best,1],grid=best,
             slack_all=b,grid_all=exact,changed_sources=int((mx-mat>1.e-8).sum()),critical_layer=int(m),critical_sector=int(j),
             critical_time=a['tick'],critical_pixel=a['pixel'],critical_hit_y=a['end'],proof=int(slack>1e-6))
    for i,c in enumerate(cases):
        x,j=divmod(i,N)
        c['h_all']=mx[x,j];c['margin_all']=mx[x,j]-required[exact,j]
    return res,cases,mat,mx
def main():
    os.chdir(root)
    a,res=full(('U5','U1'));all0=[];report=[];series=[]
    for key,d in [('U5',5),('U1',1)]:
        s,q,col,ex=trace(res[key],d,key)
        print(s,flush=True)
        report.append(dict(**a,**s));all0.extend(q)
        for j in range(N):
            i=np.argmin(col[:,j]);r=q[i*N+j]
            series.append(dict(tag=key,j=j,y=r['y0'],eye=r['tick'],pixel=r['pixel'],near=r['end'],margin=r['margin'],measured=r['h'],
                               needed=r['need'],brute=ex[:,j].min()-required[s['grid_all'],j]))
    save_csv(D/'sources.csv.gz',all0);save_csv(D/'proof.csv',report);save_csv(D/'sectors.csv',series)
    print('PASS',stamp(),len(all0),'layer-sector sources',len(series),'worst bounds',flush=True)
if __name__=='__main__':main()

