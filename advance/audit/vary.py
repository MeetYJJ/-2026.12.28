#!/usr/bin/python3
"""Post hoc, paired diagnostics for the 19 fixed F01 variations.
Read the checked row index once. Resample whole geometry families, not turns."""
import sys,os,collections,csv,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
ROOT=Path('analysis/variation')
def inspect():
    lock=checked('variation')
    cfg=read('data/variation/run.json')
    names=('Contour','R2','R4','TBSc')
    keys=sorted({w.split('__')[1] for w in cfg['methods']})
    assert len(keys)==19
    values={}
    for x in get_csv(ROOT/'episodes.csv.gz'):
        t,k=x['tag'].split('__')
        group=x['id'],int(x['idx']);o=values.setdefault(group,{})
        assert (t,k) not in o and t in names and 0<=group[-1]<16
        o[t,k]=x
    assert len(values)==2048 and all(len(v)==76 for v in values.values())
    cases=sorted(values)
    mothers=[k[0] for k in cases[::16]]
    assert len(set(mothers))==128 and all(cases[16*j+h]==(m,h) for j,m in enumerate(mothers) for h in range(16))
    for block in [mothers[:64],mothers[64:]]:assert len({m.split('_')[0] for m in block})==1
    rng=np.random.default_rng(832519)
    weights=np.hstack([rng.multinomial(64,[1/64]*64,size=20000) for _ in range(2)]).astype(float)/128
    def effect(x):
        point=x.mean()
        lo,hi=np.quantile(weights@x.reshape(-1,16).mean(1),[.025,.975])
        return point,lo,hi
    def a(t,k,c):return np.array([float(values[i][t,k][c]) for i in cases])
    pairs=[];totals=[];samples=[]
    cols='success risk gain q_motion sum_abs_spool looks contact'.split()
    for g in cases:
        v=values[g]
        assert len({r['stream'] for r in v.values()})==1
        for k in keys:
            assert len({(v[t,k]['seen0'],v[t,k]['roi_total']) for t in names})==1
        for k in keys:
            r=v['R4',k];q=v['R2',k]
            d={c:float(r[c])-float(q[c]) for c in cols}
            samples.append(dict(id=g[0],idx=g[1],profile=k,status_r2=q['status'],status_r4=r['status'],
                path_r2=q['file'],path_r4=r['file'],d_r2=q['file_sha'],d_r4=r['file_sha'],**d))
    for k in keys:
        for t in names:
            matches=next(x for x in get_csv('analysis/results/variation/all.csv') if x['tag']==t+'__'+k)
            denom={v[t,k]['roi_total'] for v in values.values()}
            assert len(denom)==1
            nums={c:int(a(t,k,c).sum()) for c in ['contact','risk','success']}
            assert all(int(matches[c+'_n'])==j for c,j in nums.items())
            row=dict(tag=t,profile=k,n=len(values),roi_total=denom.pop(),**nums)
            for c in ['gain','seen0','q_motion','sum_abs_spool','looks','attempts','valid','n_bend','n_spool','n_spool_step','n_cable_path','n_known_path','n_known_end','used_bridge']:
                row[c]=a(t,k,c).mean()
            totals.append(row)
        for t in ['R2','TBSc','Contour']:
            d=dict(ref='R4',other=t,profile=k,n=len(values),mothers=len(mothers))
            for col in cols:
                z=a('R4',k,col)-a(t,k,col)
                base=a('R4','base',col)-a(t,'base',col)
                if col in ['success','risk']:
                    d[col+'_plus']=int(sum(z>0))
                    d[col+'_minus']=int(sum(z<0))
                for label,f in [('',z),('_interaction',z-base)]:
                    point,lo,hi=effect(f)
                    d.update({col+label+'_d':point,col+label+'_lo':lo,col+label+'_hi':hi})
            pairs.append(d)
    save_csv(ROOT/'orientation_effects.csv',pairs)
    save_csv(ROOT/'orientation_paired.csv.gz',samples)
    save_csv(ROOT/'constraints.csv',totals)
    dump(ROOT/'orientation.json',dict(summary=lock,code=digest(__file__),seed=832519,samples=20000,
        name='R4 minus other, interaction compared with base',input=digest(ROOT/'episodes.csv.gz')))
    print('PASS',stamp(),len(values),'worlds',len(samples),'matched sensor settings',len(pairs),'exploratory comparisons')
if __name__=='__main__':os.chdir(root);inspect()
