#!/usr/bin/python3
"""Secondary tests. Resample 128 complete mother scenes within families, never candidates."""
from metrics import *
import numpy as np
folder=Path('analysis/pose_frames')
SLOTS=['entry','first','middle','limit']
def num(r,k):return float(r[k]) if r[k] not in ('',None) else np.nan
def compact(label,rows,fields):
    item=dict(label=label,n=len(rows))
    for key in fields:
        vals=np.array([num(x,key) for x in rows])
        valid=vals[np.isfinite(vals)]
        item[key]=valid.mean() if len(valid) else ''
        item[key+'_n']=len(valid)
    return item
def intervals(name):
    dt=list(get_csv(folder/(name+'.csv.gz')))
    groups=sorted(set(x['id'] for x in dt))
    assert len(groups)==128 and [sum(x.startswith(k) for x in groups) for k in ('duct','matrix')]==[64]*2
    by={(r['id'],r['slot'],r['tag'],int(r.get('budget',0))):r for r in dt}
    assert len(by)==len(dt)
    tags=sorted({x['tag'] for x in dt})
    gen=np.random.RandomState(7328)
    w=np.hstack([gen.multinomial(64,[1/64]*64,20000) for _ in range(2)])/128
    pairs=[];means=[];raw=[];states=[]
    for budget in sorted(set(int(x.get('budget',0)) for x in dt)):
        fields='useful gain risk arrived path new dy legal'.split()
        if budget:fields.extend(['limit','trials'])
        else:fields.extend('moved q_norm ms prepare_ms distinct_pose n_arrived n_useful best_gain had_useful sel_relax'.split())
        mats={}
        for t in tags:
            a=[[by[g,s,t,budget] for s in SLOTS] for g in groups]
            if not budget:
                for row in a:
                    for v in row:v['prepare_ms']=v['prep']
            mat=np.array([[[num(r,k) for k in fields] for r in row] for row in a])
            assert mat.shape==(128,4,len(fields)) and np.isfinite(mat).all()
            mats[t]=mat
        for section,index in [('all',list(range(4))),('histories',list(range(3)))]+[(s,[j]) for j,s in enumerate(SLOTS)]:
            means0={k:v[:,index,:].mean(axis=1) for k,v in mats.items()}
            allm=np.concatenate([means0[k] for k in tags],axis=1)
            med=np.percentile(w@allm,[2.5,97.5],axis=0).reshape(2,len(tags),-1)
            main=allm.mean(axis=0).reshape(len(tags),-1)
            for i,t in enumerate(tags):
                r=dict(budget=budget,section=section,tag=t,groups=len(groups),states=len(index)*len(groups))
                for j,f in enumerate(fields):
                    r[f]=main[i,j];r[f+'_lo']=med[0,i,j];r[f+'_hi']=med[1,i,j]
                means.append(r)
            for ref in ['P0','R2']:
                others=[t for t in tags if t!=ref]
                D=np.column_stack([means0[ref]-means0[t] for t in others])
                lim=np.percentile(w@D,[2.5,97.5],axis=0).reshape(2,len(others),-1)
                eff=D.mean(axis=0).reshape(len(others),-1)
                for i,t in enumerate(others):
                    a=mats[ref][:,index,:].reshape(-1,len(fields));b=mats[t][:,index,:].reshape(-1,len(fields))
                    d=a-b
                    r=dict(budget=budget,section=section,ref=ref,other=t,groups=len(groups),states=len(d))
                    for j,f in enumerate(fields):
                        r[f+'_d']=eff[i,j];r[f+'_lo']=lim[0,i,j];r[f+'_hi']=lim[1,i,j]
                        if j<=3:
                            r[f+'_plus']=int((d[:,j]>0).sum());r[f+'_minus']=int((d[:,j]<0).sum())
                    pairs.append(r)
    save_csv(folder/(name+'_effects.csv'),pairs);save_csv(folder/(name+'_intervals.csv'),means)
    if name=='count':
        for slot in ['all']+SLOTS:
            for k in tags:
                sel=[r for r in dt if r['tag']==k and (slot=='all' or r['slot']==slot)]
                info=dict(slot=slot,tag=k,n=len(sel))
                fields='attempts slots legal solved iterations n_duplicates n_end_map n_change n_angle n_cable deferred distinct_pose n_path n_risk n_arrived n_useful n_exact n_relax'.split()
                for field in fields:info[field]=sum(int(r[field]) for r in sel)
                for f in ['status','rankJ']:
                    info[f]=json.dumps(dict(collections.Counter(r[f] for r in sel)),sort_keys=True)
                for f in ['path','arrived','useful','risk','sel_exact','sel_relax','has_relax','all_exact_blocked','all_relax_blocked','had_useful']:
                    info['selected_'+f]=sum(int(r[f]) for r in sel)
                info['arrived_zero']=sum(int(r['arrived']) and not int(r['useful']) for r in sel)
                info['arrived_not_visible']=sum(int(r['arrived']) and not int(r['sees']) for r in sel)
                info['lost_despite_useful']=sum(int(r['had_useful']) and not int(r['useful']) for r in sel)
                info['q_ms']=sum(float(r['ms']) for r in sel)
                info['useful_per_second']=info['selected_useful']*1e3/info['q_ms']
                info['gain_per_second']=sum(float(r['gain']) for r in sel)*1e3/info['q_ms']
                info['total_gain']=sum(int(r['gain']) for r in sel)
                info['ratio_cost_per_valid_ms']=info['q_ms']/max(1,info['selected_useful'])
                states.append(info)
        save_csv(folder/'funnel.csv',states)
    print('PASS',name,len(by),len(pairs),'mother-level comparisons',flush=True)
def rotation(P):
    f=np.array([p['f'] for p in P]);z=np.array([p['up'] for p in P])
    return np.column_stack([np.cross(f,z),f,z])
def near(cams,refs):
    pos=lambda v:np.array([p['p'] for p in v])
    diff=pos(cams)[:,None,:]-pos(refs)[None,:,:]
    dist=np.sum(diff*diff,axis=-1)
    trace=rotation(cams)@rotation(refs).T
    return [(dist<=(mm+1e-7)**2)&(trace>=1+2*np.cos(np.radians(ang+1e-7))) for mm,ang in [(2,2),(20,15)]]
def opts(m):return m.get('options',[])
def chosen(m):return opts(m)[m['plan']['chosen']] if m['plan']['chosen']>=0 else None
def raw_checks():
    rows=[];compare=[];results=[];types=['P0','A','AR','ARflex','B','C','noNoise','noGuide','randomDir','noFK','H0','Contour']
    index=read('data/pose_frames/index.json')
    chips=[r for r in index if r['mode']=='count'];assert len(chips)==512
    def basic(m):
        s=chosen(m)
        if not s:return dict(trial=-1,selected=0,gain=0,path=0,arrived=0,risk=0,F='',score='',ref=-1)
        v=s['check']
        return dict(trial=s['order'],selected=1,gain=v['gain'],path=int(v['path']),arrived=int(v['status']=='arrived'),
            risk=v['risk'],F=s.get('values',{}).get('F',''),score=s['score'],ref=s['ref'])
    for i,x in enumerate(chips):
        if (i+1)%64==0:print(stamp(),'read',i+1,flush=True)
        assert digest(x['file'])==x['hash']
        a=read(x['file'])['output'];z=a['methods'];ref=z['P0'].get('references',[]);p=z['P0']
        meta=dict(family=x['id'].split('_')[0],id=x['id'],slot=x['slot'],tick=x['tick'],source=x['source'],file=x['file'],
                  hash=x['hash'],stream=a['stream'],rankJ=sum(t>1.e-6 for t in a['sigma']),rank_min=a['sigma'][-1])
        for t in ['noFK','noQ']:
            assert [v['end'] for v in opts(z[t])]==[v['end'] for v in opts(p)]
        for t in ['randomDir','noNoise']:
            for b,c in zip(p.get('trials',[]),z[t].get('trials',[])):
                assert (b['a'],b['ref'])==(c['a'],c['ref'])
                if t=='randomDir':
                    assert np.linalg.norm(np.array(b['eps'])-c['eps'])<1e-12
                    assert abs(np.linalg.norm(b['guide'])-np.linalg.norm(c['guide']))<1e-10
                else:assert b['guide']==c['guide'] and max(map(abs,c['eps']))==0
        u,v=chosen(z['H0']),chosen(z['R2'])
        assert (u is None)==(v is None)
        if u:assert u['end']==v['end'] and u['score']==v['score'] and u['check']==v['check']
        original=basic(p)
        for t in ['noFK','noNoise','noGuide','noQ','noF','randomDir','A','AR','ARflex','B','C','R2']:
            b=basic(z[t]);o=chosen(z[t]);orig=chosen(p)
            same=bool(orig)==bool(o) and (not o or o['end']==orig['end'])
            r=dict(**meta,other=t,same_state=int(same),delta=original['gain']-b['gain'])
            for prefix,info in [('p_',original),('b_',b)]:
                for field,value in info.items():r[prefix+field]=value
            compare.append(r)
        for tag in types:
            m=z[tag];c=opts(m);ids=[v['end']['cam'] for v in c]
            gain=np.array([v['check']['gain'] for v in c],dtype=int)
            exact=relax=np.zeros(len(c),bool)
            if c and ref:
                exact,relax=[q.any(axis=1) for q in near(ids,ref)]
            j=m['plan']['chosen']
            o=dict(**meta,tag=tag,**basic(m),pool=len(ref),options=len(c),
                    near2=int(exact.sum()),near20=int(relax.sum()),
                    near2_valid=int((gain[exact]>0).sum()),near20_valid=int((gain[relax]>0).sum()),
                    near2_oracle=max(gain[exact],default=0),near20_oracle=max(gain[relax],default=0),
                    all_oracle=max(gain,default=0),near2_sel=int(j>=0 and exact[j]),near20_sel=int(j>=0 and relax[j]),
                    near20_selected_gain=int(gain[j]) if j>=0 and relax[j] else 0,
                    far_selected_gain=int(gain[j]) if j>=0 and not relax[j] else 0,
                    chosen_within20_useful=int(j>=0 and relax[j] and gain[j]>0))
            rows.append(o)
    save_csv(folder/'against_pool.csv.gz',rows);save_csv(folder/'picked.csv.gz',compare)
    for s in ['all']+SLOTS:
        for t in types:
            a=[r for r in rows if r['tag']==t and (s=='all' or s==r['slot'])]
            keys='selected arrived gain risk options near2 near20 near2_valid near20_valid near2_sel near20_sel near20_selected_gain far_selected_gain chosen_within20_useful'.split()
            r=dict(slot=s,tag=t,n=len(a),**{k:sum(x[k] for x in a) for k in keys})
            for k in ['near2','near20','near2_valid','near20_valid']:
                r['any_'+k]=sum(x[k]>0 for x in a)
            for k in ['near2_oracle','near20_oracle','all_oracle']:r[k]=float(np.mean([x[k] for x in a]))
            results.append(r)
    save_csv(folder/'pool_summary.csv',results)
    signed=[]
    for s in ['all']+SLOTS:
        for k in sorted(set(r['other'] for r in compare)):
            sub=[o for o in compare if o['other']==k and (s=='all' or s==o['slot'])]
            items=dict(slot=s,other=k,n=len(sub),changed=sum(not x['same_state'] for x in sub),
             gains=sum(x['delta']>0 for x in sub),losses=sum(x['delta']<0 for x in sub),
             rescued=sum(x['p_gain']>0==x['b_gain'] for x in sub),lost=sum(x['b_gain']>0==x['p_gain'] for x in sub),
             risk_rescued=sum(x['b_risk']>x['p_risk'] for x in sub),risk_lost=sum(x['b_risk']<x['p_risk'] for x in sub),
             gain=sum(max(x['delta'],0) for x in sub),loss=-sum(min(x['delta'],0) for x in sub))
            signed.append(items)
    save_csv(folder/'picked_summary.csv',signed)
    print('PASS 512 full pools, actual identical P0-noFK and P0-noQ option banks and matched H0/R2 choices',flush=True)
if __name__=='__main__':
    os.chdir(root)
    intervals('count');intervals('timed');raw_checks()

