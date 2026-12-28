#!/usr/bin/python3
"""Report all 24 methods, including absence of an actionable proposal."""
from runner import *
sys.path.insert(0,str(root/'snapshot'))
from analyse import summarize_check,details,collect,distinct
import collections
REPORT=Path('analysis')/GEO
PRIMARY=[('P0',k) for k in ['noGuide','noFK','ARflex']]+[('RowEq','NullEq')]
MORE=[('P0',k) for k in TAGS if k!='P0' and ('P0',k) not in PRIMARY]
MORE+= [('Row','Null'),('EndF','P0'),('FeedEnd','Feed'),('ARaxis','AR'),('R2','TBSc')]
ALL=PRIMARY+MORE
orbits=['P0','Row','Null','RowEq','NullEq']
def analysis(raw,hash0):
    r=raw['count'];y=raw['timed']
    v=raw['fields']
    meta={k:v[k] for k in 'id slot provider type idx n width file prior_status'.split()}
    meta.update(tick=r['tick'],seen=r['seen'],rankJ=sum(u>1.e-9 for u in r['sigma']),sigma_min=min(r['sigma']),
                central_error=r['central_error'],hash=hash0)
    for key in ['state','stream','points','seen','sigma','prior','tick','nroi','columns']:assert r[key]==y[key]
    c=[];t=[];proj=[]
    for name in TAGS:
        item=r['methods'][name]
        opt=item.get('options',[])
        p=details(item)
        for k in ['all_exact_blocked','all_relax_blocked','n_trials_blocked']:del p[k]
        assert p['n_risk']==sum(q['check']['status'] in ('contact','uncertified') for q in opt)
        p.update(distinct_useful=distinct([q for q in opt if q['check']['valid']]),
            valid50=int(p['gain']>=50),valid200=int(p['gain']>=200),q_cost=0.,spool_cost=0.,
            guide_sel=0.,noise_sel=0.,relax_gain=p['gain']*p['sel_relax'],decided=int(p['choice']>=0))
        if p['choice']>=0:
            z=opt[p['choice']]['end']
            p['q_norm']=float(np.linalg.norm(np.subtract(z['q'],r['state']['q'])))
            p['moved']=float(np.linalg.norm(np.subtract(z['cam']['p'],r['state']['cam']['p'])))
            p['q_cost']=p['q_norm'];p['spool_cost']=z['peak_mm']
            if name not in FIXED:
                [k]=[k for k in item['trials'] if k['accepted']==p['choice']]
                p['guide_sel']=np.linalg.norm(k['guide'])*k['a']
                p['noise_sel']=np.linalg.norm(k['eps'])
        c.append(dict(**meta,tag=name,**p))
        for x in y['methods'][name]['timed']:
            q=x.get('check',{})
            timed=dict(**meta,tag=name,budget=x['budget'],legal=x['legal'],trials=x['trials'],calls=x['path_calls'],
                     at_cap=int(y['methods'][name]['cap']),finished=x['finished_ms'],decided=int(x['chosen']>=0),
                     **summarize_check(q))
            t.append(timed)
        if name in orbits:
            trials=item.get('trials',[])
            if not trials:continue
            nonoise=r['methods']['noNoise'].get('trials',[])
            delta=['delta_mm','delta_deg','linear_delta','local_delta','delta_body']
            a=np.array([[*[k[m] for m in delta],np.linalg.norm(k['eps'])] for k in trials])
            assert np.isfinite(a).all()
            sums=dict(trials=len(trials),zero=item['zero'],only_this=0,only_without=0,both=0,better=0,worse=0,
                      gain=0,without=0)
            for h,(u,w) in enumerate(zip(trials,nonoise)):
                def earned(obj,k):
                    if k['accepted']<0:return 0
                    return obj['options'][k['accepted']]['check']['gain']
                l=earned(item,u);b=earned(r['methods']['noNoise'],w)
                sums['only_this']+=int(l>0 and b==0);sums['only_without']+=int(l==0 and b>0)
                sums['both']+=int(l>0 and b>0);sums['gain']+=l;sums['without']+=b
                sums['better']+=int(l>b);sums['worse']+=int(l<b)
            for j,k in enumerate(delta+['eps']):
                sums[k]=a[:,j].mean();sums[k+'_peak']=a[:,j].max()
            proj.append(dict(**meta,tag=name,**sums))
    return c,t,proj
def load_record(line):
    raw=load_one(line['id'],line['slot'])
    assert line['hash']==digest(line['file'])
    return analysis(raw,line['hash'])
def compare(c,t):
    base=[(row,135) for row in c]+[(row,int(row['budget'])) for row in t]
    ranges=[135,*TIMES];indexed={(r['id'],r['slot'],k,r['tag']):r for r,k in base}
    assert len(indexed)==len(base)
    ids=labels();out=[];pairs=[]
    fields='gain useful risk dy'.split()
    aindex=[(i,s) for i in ids for s in TICKS]
    for rng in ranges:
        values={k:np.array([[indexed[i,s,rng,k][h] for h in fields] for i,s in aindex],float) for k in TAGS}
        mat=[]
        for a,b in ALL:
            z=values[a]-values[b];mat.append(z)
            for j,(i,s) in enumerate(aindex):
                pairs.append(dict(id=i,slot=s,budget=rng,ref=a,other=b,**dict(zip(fields,z[j]))))
        d=np.moveaxis(np.array(mat),0,1).reshape(len(ids),4,-1,len(fields))
        assert ids[95].startswith('port_') and ids[96].startswith('coil_')
        mu=d.mean(axis=1)
        pr=np.random.default_rng(517223+rng)
        def sample():
            for part in range(20):
                w=[pr.multinomial(96,np.ones(96)/96,1000) for _ in range(2)]
                yield (np.hstack(w)@mu.reshape(len(ids),-1)/192).reshape(-1,len(ALL),len(fields))
        lo,hi=np.percentile(np.vstack(list(sample())),[2.5,97.5],axis=0)
        obs=mu.mean(axis=0)
        if rng==135:
            val=mu[:,:len(PRIMARY),0];prob=np.zeros(len(PRIMARY),int)
            for _ in range(100):
                sign=pr.choice([-1.,1.],(1000,len(ids)))
                prob+=np.sum(np.abs(sign@val)>=np.abs(val.sum(axis=0))-1.e-9,axis=0)
            p=(1+prob)/100001
            order=np.argsort(p)
            adjusted=np.ones_like(p)
            adjusted[order]=np.minimum(1,np.maximum.accumulate(p[order]*np.arange(len(PRIMARY),0,-1)))
        for j,(a,b) in enumerate(ALL):
            primary=int(rng==135 and (a,b) in PRIMARY)
            row=dict(ref=a,other=b,budget=rng,groups=len(ids),states=len(ids)*4,primary=primary,
                     p=p[j] if primary else '',p_holm=adjusted[j] if primary else '',
                     gain_more=int((d[:,:,j,0]>0).sum()),gain_less=int((d[:,:,j,0]<0).sum()))
            for h,k in enumerate(fields):
                row[k+'_d']=obs[j,h];row[k+'_lo']=lo[j,h];row[k+'_hi']=hi[j,h]
            out.append(row)
    save_csv(REPORT/'effects.csv',out);save_csv(REPORT/'paired.csv.gz',pairs)


def reduce_results(j):
    verify_lock('null-held');verify_lock('null-method')
    lines=read(DIR/'table.json');assert len(lines)==768
    c=[];t=[];proj=[]
    with multiprocessing.Pool(j) as w:
        for m,(a,b,q) in enumerate(w.imap(load_record,lines,chunksize=1)):
            c+=a;t+=b;proj+=q
            if m%40==39:print(stamp(),'read',m+1,'states',flush=True)
    assert len(c)==768*len(TAGS) and len(t)==len(c)*3
    save_csv(REPORT/'count.csv.gz',c)
    save_csv(REPORT/'timed.csv.gz',t)
    save_csv(REPORT/'projection.csv.gz',proj)
    fields=[k for k in list(c[0])[list(c[0]).index('path'):] if k not in ('status','choice','first','selected_trial','sel_ref','score','rank')]
    save_csv(REPORT/'count_summary.csv',collect(c,['tag'],fields))
    save_csv(REPORT/'time_summary.csv',collect(t,['tag','budget'],list(t[0])[list(t[0]).index('legal'):]))
    save_csv(REPORT/'noise_summary.csv',collect(proj,['tag'],list(proj[0])[list(proj[0]).index('trials'):]))
    d=collections.Counter((r['tag'],r['status']) for r in c)
    save_csv(REPORT/'failures.csv',[dict(tag=k[0],status=k[1],n=v) for k,v in sorted(d.items())])
    key=collections.Counter((x['slot'],x['rankJ']) for x in c if x['tag']=='P0')
    save_csv(REPORT/'ranks.csv',[dict(slot=k[0],rank=k[1],n=v) for k,v in sorted(key.items())])
    compare(c,t)
    src=[DIR/'table.json',Path('manifests/null-held.lock')]
    sums=sorted([p for p in REPORT.iterdir() if p.is_file() and '.csv' in p.name])
    dump(REPORT/'report.json',dict(version=VER,groups=len(lines)//4,states=len(lines),counts=len(c),
        budgets=len(t),options=sum(r['options'] for r in lines),max_err=max(x['central_error'] for x in c),
        files={str(k):digest(k) for k in src+sums}))
    print(stamp(),'PASS',read(REPORT/'report.json')['options'],'options analyzed',flush=True)
if __name__=='__main__':
    os.chdir(root)
    reduce_results(int(sys.argv[1]))

