#!/usr/bin/python3
"""Secondary IK checks on measured histories. Do not change the selection experiment."""
import sys, math
from pathlib import Path
where=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(where/'snapshot'),str(where/'scripts')]
from driver import *
from analyse import details,summarize_check
import numpy as np
directory=Path('data/inverse')
folder=Path('analysis/inverse')
ids0=['P0','A','ARflex','B','R2']
new=['Bound2','Bound20','Bound20F','Axis20','Bound80','Comp']
program='inverse/poses'
def policy(seed,timing):
    selectors=settings()['selectors']
    p=[selectors[k] for k in ids0]+[dict(method=k) for k in new]
    random.Random(seed+20897+timing*3917).shuffle(p)
    return p
def strip(x):
    if isinstance(x,dict):return {k:strip(v) for k,v in x.items() if k not in ('ms','prepare')}
    if isinstance(x,list):return [strip(v) for v in x]
    return x
def verify_response(data,timed,prev=None):
    z=data['methods'];assert set(z)==set(new+ids0)
    if prev:
        for k in ['state','sigma','prior','nroi','seen','points','stream','tick']:assert data[k]==prev[k]
    for k,v in z.items():
        if timed:
            assert len(v['timed'])==3
            for t in v['timed']:
                assert t['finished_ms']<=t['budget']
                if t['chosen']>=0:assert t['check']['path']
            continue
        if prev and k in ids0:
            assert strip(v)==strip(prev['methods'][k]),('baseline drift',k)
        ref=k not in ('B','R2')
        if ref:assert v.get('references')==z['P0'].get('references')
        opts=v.get('options',[]);assert len(opts)==v['valid']
        plan=v['plan'];best=plan['chosen']
        if k!='R2':
            assert len(v.get('trials',[]))==v['attempts']
            assert v['attempts']==135 or (plan['status'] in ('no_reference','reach_certificate') and v['attempts']==0)
        for s in v.get('trials',[]):
            if s['accepted']>=0:
                assert opts[s['accepted']]['end']['q']==s['q'] and s['success']
                if k in new[:-1]:
                    mm,ang=(2,2) if k=='Bound2' else ((80,45) if k=='Bound80' else (20,15))
                    assert s['err_mm']<=mm+1.e-7
                    assert s['err_axis' if k=='Axis20' else 'err_full']<=ang+1.e-7
                    assert s['ds'] in (0,11,22)
                    if k=='Bound20F':assert s['ds']==22
        if best<0:assert not any(t['check']['path'] for t in opts)
        else:
            a=opts[best];assert a['check']['path']
            if k!='R2':assert not any(t['check']['path'] and t['score']>a['score'] for t in opts)
        if k=='Comp':
            for u,y in zip(v.get('trials',[]),z['P0'].get('trials',[])):
                assert u['ref']==y['ref'] and u['eps']==y['eps']
def smoke():
    cfg=settings()
    with Pipe(program) as probe,Pipe(cwd=verify(ver)[0]) as sim,Pipe('bin/generate') as gen,Pipe(cc) as original:
        for fam,n in [('free',8134),('sealed',8135),('matrix',8168),('duct',9151)]:
            f=gen(dict(type=fam,seed=n,counts=[4],widths=[70 if fam!='duct' else 86]))
            for slot in ['entry','limit']+(['first','middle'] if fam in ('matrix','duct') else []):
                k=20019;h,_=history(sim,f,cfg,slot,'R2',k)
                q=inputs(f,cfg,'R2',slot,h,k,False)
                q['methods']=[cfg['selectors'][t] for t in ids0]
                baseline=original(q)
                q['methods']=policy(k,False)
                response=probe(q);verify_response(response,False,baseline)
                print('PASS',fam,slot,{k:(v['valid'],round(v['ms'],1)) for k,v in response['methods'].items()},flush=True)
                if fam=='sealed' and slot=='entry':
                    q['scene']['geom'].append(dict(c=[5,190,8],h=[6,7,5],r=[[1,0,0],[0,1,0],[0,0,1]],tag='back',radius=0))
                    other=probe(q)
                    assert strip(response)==strip(other)
                    assert not any(o['check']['gain'] for v in response['methods'].values() for o in v.get('options',[]))
            q.update(timed=True,methods=policy(k,True))
            out=probe(q);verify_response(out,True)
            print('PASS timed',fam,'hits cap',sum(int(v['cap']) for v in out['methods'].values()),flush=True)
def lock():
    checklock()
    names=list(Path('inverse').glob('*'))
    listed=[str(f) for f in names if f.is_file() and not f.name.endswith('.lock')]
    listed+=['snapshot/inputs.lock','data/pose_frames/index.json','docs/逆解加强对照.md']
    fixed('manifests/inverse.lock',''.join(digest(p)+'  '+p+'\n' for p in sorted(listed)).encode())
def validate_inputs():
    checklock()
    for line in Path('manifests/inverse.lock').read_text().splitlines():
        h,p=line.split('  ',1);assert digest(p)==h,p
    return digest('manifests/inverse.lock')
def test(cores):
    identity=validate_inputs();cfg=settings()
    directory.mkdir(parents=True,exist_ok=True);p=(directory/'run.lck').open('w')
    fcntl.flock(p,fcntl.LOCK_EX|fcntl.LOCK_NB)
    fixed(directory/'run.json',encode(dict(keys=new+ids0,version=identity,count=135,budgets=[15,40,80]))+b'\n')
    index=read('data/pose_frames/index.json');assert len(index)==1024
    random.Random(235109).shuffle(index)
    local=threading.local();alive=[]
    def work(x):
        k=x['id'];mode=x['mode'];dest=directory/'parts'/k/(x['slot']+'_'+mode+'.json.gz')
        ok=dest.with_suffix('.ok');key=sha(encode([identity,x]))
        assert digest(x['file'])==x['hash']
        if ok.exists():
            done=read(ok)
            assert key==done['key'] and digest(dest)==done['hash']
            return done
        if not hasattr(local,'solver'):
            local.solver=Pipe(program);alive.append(local.solver)
        record=read(x['file']);h=record['history'];prev=record['output']
        world=read(fpath('poses',k))
        timed=mode=='timed';seed=stream(cfg['stream'],k,0)
        args=inputs(world,cfg,x['source'],x['slot'],h,seed,timed)
        args['methods']=policy(seed,timed)
        data=local.solver(args)
        verify_response(data,timed,prev)
        dump(dest,dict(history=h,output=data,order=[a['method'] for a in args['methods']],source=x))
        done=dict(id=k,slot=x['slot'],mode=mode,key=key,file=str(dest),hash=digest(dest))
        dump(ok,done)
        return done
    last=0;rows=[]
    with open(directory/'events.jsonl','a',buffering=1) as log:
        try:
            with cf.ThreadPoolExecutor(max_workers=max(1,min(cores,2))) as pool:
                for item in pool.map(work,index):
                    rows.append(item);log.write(encode(dict(utc=stamp(),n=len(rows),**item)).decode()+'\n')
                    if time.monotonic()-last>45:print(stamp(),len(rows),'/ 1024',flush=True);last=time.monotonic();resource()
        finally:
            for q in alive:q.__exit__(None,None,None)
    fixed(directory/'index.json',encode(sorted(rows,key=lambda x:x['file']))+b'\n')
    print('PASS',stamp(),'counterfactual and online-time batches',len(rows),flush=True)
def extract():
    validate_inputs()
    runs=read(directory/'index.json');table=[];extra=[]
    for no,r in enumerate(runs):
        assert digest(r['file'])==r['hash']
        d=read(r['file']);x=d['output'];meta=d['source']
        if no%128==127:print(stamp(),'parsed',no+1,flush=True)
        for k,v in x['methods'].items():
            row=dict(id=r['id'],slot=r['slot'],tag=k,tick=x['tick'],stream=x['stream'],file=r['file'],hash=r['hash'])
            if r['mode']=='timed':
                for t in v['timed']:
                    table.append(dict(**row,budget=t['budget'],trials=t['trials'],legal=t['legal'],solved=t['solved'],
                                  limit=int(v['cap']),**summarize_check(t.get('check',{}))))
            else:
                m=details(v)
                if m['choice']>=0:
                    item=v['options'][m['choice']]
                    m['q_norm']=np.linalg.norm(np.subtract(item['end']['q'],x['state']['q']))
                z=v['plan']['extra'] or {}
                info=dict(all_pairs=z.get('candidate_pairs',''),eligible=z.get('not_excluded',''),blocked=int(m['status']=='reach_certificate'))
                extra.append(dict(**row,**m,**info))
                table.append(dict(**row,budget=0,trials=m['attempts'],legal=m['legal'],solved=m['solved'],limit=0,
                              **{key:m[key] for key in ['path','risk','arrived','new','gain','useful','dy','sees']}))
    assert len(table)==512*11*4 and len(extra)==512*11
    save_csv(folder/'all.csv.gz',table);save_csv(folder/'count.csv.gz',extra)
    columns='trials legal solved path risk arrived new gain useful dy sees limit'.split()
    means=[];effects=[];detailed=[]
    for b in [0,15,40,80]:
        data=[r for r in table if r['budget']==b]
        order=sorted({r['id'] for r in data})
        random0=np.random.RandomState(75309)
        weights=np.column_stack([random0.multinomial(64,[1/64]*64,20000) for _ in range(2)])/128
        arrays={}
        for k in sorted(set(x['tag'] for x in data)):
            a=sorted([r for r in data if r['tag']==k],key=lambda r:(r['id'],r['slot']))
            assert len(a)==512 and [r['id'] for r in a]==[x for x in order for i in range(4)]
            vals=np.array([[r[c] for c in columns] for r in a])
            means.append(dict(budget=b,tag=k,n=len(a),**dict(zip(columns,vals.mean(axis=0)))))
            arrays[k]=vals.reshape(128,4,-1).mean(axis=1)
            if b==0:
                obs=[r for r in extra if r['tag']==k]
                summary=dict(tag=k,count=len(obs))
                for field in ['ms','prep','iterations','q_norm','err_mm','err_axis','err_so3','sel_relax','sel_exact','all_pairs','eligible','blocked','n_arrived','n_risk','n_useful','distinct_pose']:
                    a=[r[field] for r in obs if r[field]!='']
                    summary[field+'_n']=len(a);summary[field]=np.mean(a) if a else ''
                detailed.append(summary)
        for ref in ['P0','Bound20','Comp','R2']:
            for k,cols in arrays.items():
                if ref==k:continue
                delta=arrays[ref]-cols
                mean=delta.mean(axis=0)
                lim=np.percentile(weights@delta,[2.5,97.5],axis=0)
                out=dict(budget=b,ref=ref,other=k,mothers=len(order),n=512)
                for i,c in enumerate(columns):
                    out[c+'_d']=mean[i];out[c+'_lo']=lim[0,i];out[c+'_hi']=lim[1,i]
                effects.append(out)
    save_csv(folder/'summary.csv',means);save_csv(folder/'effects.csv',effects);save_csv(folder/'details.csv',detailed)
    print('PASS IK',len(table),'decisions',len(effects),'contrasts',flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='smoke':smoke()
    elif sys.argv[1]=='freeze':lock()
    elif sys.argv[1]=='run':test(int(sys.argv[2]))
    elif sys.argv[1]=='stats':extract()
    else:raise ValueError('smoke,freeze,run [1/2],stats')

