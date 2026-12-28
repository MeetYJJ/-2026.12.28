#!/usr/bin/python3
"""New density contrast specified after development and before test geometry.
Never called by the controller, or by the version selection procedure."""
from pathlib import Path
import sys,collections
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('scripts','curve')]
from inference import *
from base import verify_lock,locks
from confirmation import signs
plan='interaction-plan'
def arrange(split):
    assert split in ('dev','test')
    group='curve_'+split
    sources=[group,'curve_look_dev'] if split=='dev' else [group]
    winner='R2' if split=='dev' else read('analysis/curve_val/selection.json')['chosen']
    pairs=[('Dual','R2'),('NoCap','R2'),('SameD','R2'),('Dual','SameD'),(winner,'TBSc')]
    tags=set(k for p in pairs for k in p)
    design={'coil':([2,8],[82,92,110]),'port':([2,5],[68,76,94])}
    index={k:{} for k in tags}
    required=24 if split=='dev' else 200
    for name in sources:
        checked(name)
        for r in get_csv(rows_file(name)):
            if r['tag'] not in index:continue
            group0=r['type'];m=int(r['n']);w=float(r['width'])
            a,b=design[group0]
            j=a.index(m)*3+b.index(w)
            assert j==int(r['idx'])
            identity=(group0,r['id'],j,int(r['stream']))
            data0=index[r['tag']]
            assert identity not in data0 and r['set']==group
            data0[identity]=[int(r['success']),int(r['risk'])]
    keys=sorted(index[winner]);intro=keys[::6]
    assert len(keys)==required*12 and len(set(m[1] for m in intro))==required*2
    assert all(len(set(t[1] for t in keys[z:z+6]))==1 for z in range(0,len(keys),6))
    assert all(sorted(v)==keys for v in index.values())
    frozen={k:np.array([a[t] for t in keys],dtype=int).reshape(2*required,2,3,2) for k,a in index.items()}
    return pairs,frozen,design,np.array([z[0] for z in intro]),intro,required,sources
def report(split):
    pairs,values,design,groups,metadata,n,src=arrange(split)
    folder=Path('analysis/mechanisms')/('density_'+split)
    contrasts=[];cells=[];individual=[]
    def qq(W,u,r):
        avg=u.mean(0)
        p=np.percentile(W@u,[2.5,97.5],axis=0)
        for j,lab in enumerate(['success','risk']):
            r[lab+'_d']=avg[j]
            r[lab+'_lo'],r[lab+'_hi']=p[:,j]
    for left,right in pairs:
        dis=values[left]-values[right]
        # Integer numerator. Difference in mean contrasts has divisor three.
        count_pair=dis.sum(axis=2)
        contrast=count_pair[:,0]-count_pair[:,1]
        for item,g in enumerate(metadata):
            s=int(contrast[item,0]);r=int(contrast[item,1])
            individual.append(dict(id=g[1],family=g[0],ref=left,other=right,
                sparse=int(count_pair[item,0,0]),crowded=int(count_pair[item,1,0]),delta_n=s,delta=s/3,risk_delta=r/3))
        for f in ('all','port','coil'):
            use=np.ones_like(groups,dtype=bool) if f=='all' else groups==f
            size=(n,n) if f=='all' else (n,)
            assert use.sum()==sum(size)
            W=boot_weights(size)
            z=contrast[use]
            x=dict(split=split,family=f,ref=left,other=right,groups=sum(size),sparse_d=dis[use,0,:,0].mean(),
                   dense_d=dis[use,1,:,0].mean())
            qq(W,z/3,x)
            assert abs(x['success_d']-(x['sparse_d']-x['dense_d']))<1e-14
            x.update(primary=0,p='',p_exact='')
            if split=='test' and f=='all' and (left,right)==pairs[0]:
                a,b=signs(list(map(int,z[:,0])))
                x.update(primary=1,p=float(permutations(z[:,0,None])[0]),p_exact=a/b)
            contrasts.append(x)
            for t in range(2):
                for w in (-1,0,1,2):
                    d=dis[use,t]
                    if w>=0:d=d[:,w:w+1]
                    if f=='all':
                        count=['sparse','dense'][t];width='all' if w<0 else ['narrow','middle','wide'][w]
                    else:
                        count=design[f][0][t];width='all' if w<0 else design[f][1][w]
                    r=dict(family=f,ref=left,other=right,count=count,width=width,n=int(np.prod(d.shape[:2])),
                           plus=int((d[:,:,0]>0).sum()),minus=int((d[:,:,0]<0).sum()),
                           risk_added=int((d[:,:,1]>0).sum()),risk_removed=int((d[:,:,1]<0).sum()))
                    qq(W,d.mean(axis=1),r)
                    assert abs(r['n']*r['success_d']-r['plus']+r['minus'])<1.e-10
                    cells.append(r)
    assert sum(r['primary'] for r in contrasts)==int(split=='test')
    save_csv(folder/'cells.csv',cells);save_csv(folder/'interaction.csv',contrasts);save_csv(folder/'mothers.csv',individual)
    dump(folder/'receipt.json',dict(preregistration=digest('manifests/'+plan+'.lock'),script=digest('audit/interaction.py'),
                            inputs={k:checked(k) for k in src},bootstrap=B,permutation=P,bs_seed=BOOT,sign_seed=SIGN))
    print('PASS',stamp(),split,len(cells),'rows',contrasts[0],flush=True)
if __name__=='__main__':
    os.chdir(root)
    verify_lock(plan)
    if sys.argv[1]=='dev':
        report('dev')
        if not Path('manifests/interaction.lock').exists():assert not Path('data/scenes/curve_test').exists()
        locks('interaction',['audit/interaction.py','audit/confirmation.py','scripts/inference.py','manifests/interaction-plan.lock',
                         'analysis/mechanisms/density_dev/interaction.csv','analysis/mechanisms/density_dev/cells.csv'])
    elif sys.argv[1]=='test':
        verify_lock('interaction')
        report('test')
    else:raise ValueError('dev or test')

