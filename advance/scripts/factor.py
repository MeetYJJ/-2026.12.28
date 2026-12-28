#!/usr/bin/python3
"""Supplementary within-family contrasts; paired over mothers, never pooled as new primary arms."""
from inference import *
def paired_grid(p,folder,ref='R2'):
    tags=p.tags;k=tags.index(ref);rows=[];effects=[];margins=[]
    for family in p.families:
        mask=p.types==family
        sizes,moms,blocks=p.cluster(mask);G,N=blocks.shape
        assert sizes==(G,)
        W=boot_weights(sizes)
        ns=sorted(set(p.count[mask]));widths=sorted(set(p.width[mask]))
        assert N==len(ns)*len(widths)
        cells=[(n,w) for n in ns for w in widths]
        index={(int(p.count[i]),p.width[i]):j for j,i in enumerate(blocks[0])}
        ind=blocks[:,[index[key] for key in cells]]
        assert np.all(p.count[ind]==np.repeat(ns,len(widths))) and np.all(p.width[ind]==np.tile(widths,len(ns)))
        basic=['success','risk','safe','gain','y']
        def estimates(arr):
            # 1 method per column. Unit row is a complete family.
            bounds=np.percentile(W@arr,[2.5,97.5],axis=0)
            return np.column_stack([arr.mean(axis=0),bounds.T])
        def row_for(a,r,b,ids):
            name=['mean','lo','hi']
            for i,t in enumerate(tags):
                yield dict(tag=t,**ids,**{f+'_'+key:z[i,j] for f,z in a.items() for j,key in enumerate(name)},
                           both=int((r[:,k]*r[:,i]).sum()),ref_only=int((r[:,k]>r[:,i]).sum()),
                           other_only=int((r[:,k]<r[:,i]).sum()),
                           ref=ref,n=G,risk_ref_only=int((b[:,k]>b[:,i]).sum()),risk_other_only=int((b[:,k]<b[:,i]).sum()))
        for j,(n,w) in enumerate(cells):
            ids=dict(family=family,obstacles=n,width=w)
            a={}
            for key in ['success','risk']:
                v=p.val(key)[:,ind[:,j]].T
                a[key]=estimates(v)
                a['d_'+key]=estimates(v[:,k:k+1]-v)
                if key=='success':r=v
                else:b=v
            rows.extend(row_for(a,r,b,ids))
        # Collapse within each mother first. Signed changes are wide minus
        # narrow, dense minus sparse, then their difference of differences.
        for key in basic:
            u=p.val(key)[:,ind].transpose(1,0,2).reshape(G,len(tags),len(ns),len(widths))
            wide=u[:,:,:,-1]-u[:,:,:,0];dense=u[:,:,-1,:]-u[:,:,0,:]
            for label,a in [('wide_minus_narrow',wide.mean(axis=2)),('dense_minus_sparse',dense.mean(axis=2)),
                             ('interaction',wide[:,:,-1]-wide[:,:,0])]:
                vals=estimates(a)
                for t,v in zip(tags,vals):
                    effects.append(dict(tag=t,family=family,endpoint=key,change=label,n=G,delta=v[0],lo=v[1],hi=v[2]))
            for label,names,A in [('count',ns,u.mean(3)),('width',widths,u.mean(2))]:
                for j,n in enumerate(names):
                    z=A[:,:,j]
                    intervals=estimates(z);contrast=estimates(z[:,k:k+1]-z)
                    for t,v,d in zip(tags,intervals,contrast):
                        margins.append(dict(tag=t,family=family,endpoint=key,factor=label,value=n,n=G,
                                      mean=v[0],lo=v[1],hi=v[2],ref=ref,delta=d[0],dlo=d[1],dhi=d[2]))
    save_csv(folder/'grid_pairs.csv',rows)
    save_csv(folder/'factor.csv',effects)
    save_csv(folder/'levels.csv',margins)
    print('PASS',folder,len(rows),'cell contrasts',len(effects),'factor contrasts')
def controlled(key):
    folder=Path('analysis/results')/key
    names=['confirm','comparison'] if key=='main' else [key]
    p=Paired(names)
    if key in ('main','confirm','stress','barrier','removal','r4dev'):paired_grid(p,folder)
    if key in ('main','confirm','stress','foreign','barrier','r4dev'):
        # Compare the active image with the same move followed by a blank image.
        rows=[];masks=[(f,p.types==f) for f in p.families]
        if key!='foreign':masks.insert(0,('all',np.ones(p.N,dtype=bool)))
        for label,mask in masks:
            for ref in ('R4','R3','TBSc'):
                if ref not in p.tags:continue
                keep=['R2','Masked'] if ref=='R4' else ['R2']
                rows.extend(r for r in p.effects(ref,mask,family=label) if r['other'] in keep)
        save_csv(folder/'extra_effects.csv',rows)
if __name__=='__main__':
    os.chdir(root)
    for key in sys.argv[1:]:controlled(key)

