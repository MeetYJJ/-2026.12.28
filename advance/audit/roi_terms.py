#!/usr/bin/python3
"""Paired marginal and factorial description of ROI01. No treatment selection."""
from inference import *
keys='first next added success risk early_contact'.split()
comparisons=[
    ('final72','EndF','P0'),('both72','BothF','EndF'),('drop72','NoG','P0'),
    ('more','P135','P0'),('more_end','EndF135','EndF'),
    ('final135','EndF135','P135'),('both135','BothF135','EndF135'),('drop135','NoG135','P135'),
    ('feed','Feed','P135'),('feed_end','FeedEnd','EndF135'),('final_shift','FeedEnd','Feed'),
    ('cross','FeedEnd','EndF135','Feed','P135'),
    ('proposals','EndF135','P135','EndF','P0'),
    ('fast','P3End','P3F'),('scan','Coverage','H0'),('focus','OnlyF','H0'),
    ('mix1','Mix1','H0'),('mix10','Mix10','H0'),('mix100','Mix100','H0')]
def run():
    d=Path('analysis/goal');s=checked('goal')
    x=list(get_csv(d/'entry.csv.gz'))
    raw={(r['id'],int(r['idx']),r['tag']):r for r in x}
    assert len(raw)==len(x)==s['n']==38912
    q=Paired(['goal'])
    sizes,groups,blocks=q.cluster(np.ones(q.N,dtype=bool))
    assert sizes==(64,64) and blocks.shape==(128,16)
    a=np.array([[[float(raw[i,int(k),t][u]) for u in keys] for _,_,i,k,*_ in q.keys] for t in q.tags])
    assert np.array_equal(a[:,:,0]+a[:,:,1],a[:,:,2])
    assert np.array_equal(a[:,:,3],q.val('success')) and np.array_equal(a[:,:,4],q.val('risk'))
    # Reconstruct denominator as an additional guard.
    total=set(int(r['roi_total']) for r in get_csv(d/'episodes.csv.gz'))
    assert len(total)==1
    denominator=total.pop()
    assert np.allclose(a[:,:,2]/denominator,q.val('gain'),rtol=0,atol=1.e-12)
    w=boot_weights(sizes)
    rows=[];detail=[]
    for label,*z in comparisons:
        idx=[q.tags.index(t) for t in z]
        u=a[idx[0]]-a[idx[1]]
        if len(z)==4:u-=a[idx[2]]-a[idx[3]]
        means=u[blocks].mean(axis=1)
        draws=w@means
        lo,hi=np.percentile(draws,[2.5,97.5],axis=0)
        r=dict(test=label,x=z[0],y=z[1],a=z[2] if len(z)==4 else '',b=z[3] if len(z)==4 else '',
               n=q.N,groups=len(groups),denominator=denominator)
        for j,attr in enumerate(keys):
            r.update({attr+'_d':means[:,j].mean(),attr+'_lo':lo[j],attr+'_hi':hi[j]})
        for kind in ['_d','_lo','_hi']:r['gain'+kind]=r['added'+kind]/denominator
        rows.append(r)
        for i,g in enumerate(groups):
            detail.append(dict(test=label,group=str(g),**{attr:means[i,j] for j,attr in enumerate(keys)}))
    save_csv(d/'components.csv',rows)
    save_csv(d/'grouped_components.csv.gz',detail)
    dump(d/'components.json',dict(B=B,seed=BOOT,batch=s,contrasts=len(rows),inputs={
          k:digest(k) for k in [__file__ if not os.path.isabs(__file__) else 'audit/roi_terms.py','goal/plan.py',
                  'analysis/goal/entry.csv.gz','scripts/inference.py']}))
    print('PASS',stamp(),s['n'],denominator,len(rows),'contrasts',len(groups),'clusters',flush=True)
if __name__=='__main__':os.chdir(root);run()

