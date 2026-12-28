#!/usr/bin/python3
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from formal import *
from paired_build import without_time
dir0=Path('data/pose_frames')
cc='snapshot/poses'
ver='F01'
def setup():
    planned=[]
    for d in design(560000,570000,64):
        for i,n in enumerate(d['counts']):
            for j,w in enumerate(d['widths']):
                planned.append(dict(type=d['type'],start=d['start']+4*(4*i+j),size=4,counts=[n],widths=[w]))
    return dict(version='S01',design=planned)
def settings():
    p=methods()
    d={k:p[k] for k in 'R2 H0 Q8 Contour TBSc R4'.split()}
    for k in 'P0 A AR ARflex B C noGuide noNoise noF noQ noFK randomDir'.split():d[k]=dict(method=k)
    return dict(geometry=setup(),simulator=ver,selectors=d,prefixes=['R2','Contour','TBSc','Q8'],
                slots=['entry','first','middle','limit'],ticks=[0,5,11,-1],stream=60419,
                count=135,ms=[15,40,80],maximum=65536)
def state(x):
    return dict(q=x['state']['q'],feed=x['state']['feed'],seen=x['seen'])
def history(sim,f,plan,slot,source,stream0,prior=None):
    w=f['scenes'][0]
    tick=plan['ticks'][plan['slots'].index(slot)]
    if slot=='limit':
        a=math.radians(24.8);t=f['seed']%8
        q=[0.]*10
        if t<4:q[8+t%2]=a*(1 if t in (0,1) else -1)
        else:
            x=math.acos(math.sqrt(math.cos(a)))
            q[8]=x*(1 if t%2==0 else -1)
            q[9]=x*(1 if t<6 else -1)
        return [dict(feed=0.,q=q)],'synthetic'
    if prior is None:prior=sim(request(w,plan['selectors'][source],stream0))
    return [state(x) for x in prior['steps'][:tick+1]],prior['summary']['status']
def inputs(f,plan,source,slot,h,k,timed):
    arr=list(plan['selectors'].values())
    random.Random(k+int(timed)*3989).shuffle(arr)
    return dict(scene=dict(geom=f['scenes'][0]['geom']),history=h,limit=slot=='limit',stream=k,methods=arr,timed=timed)
def inspect_result(r,spec,slot,timed):
    meta=r['state'];assert meta['max_deg']<=25.0001
    if slot=='limit':assert abs(meta['max_deg']-24.8)<1e-8
    if slot=='entry':assert r['sigma'][-1]<1.e-10
    methods=r['methods']
    assert set(methods)==set(spec['selectors'])
    for k,z in methods.items():
        if timed:
            for j,y in enumerate(z['timed']):
                assert y['budget']==spec['ms'][j] and y['finished_ms']<=y['budget']
                if y['chosen']>=0:assert y['check']['path']
            continue
        o=z.get('options') or []
        assert len(o)==z['valid']
        p=z['plan']
        if k not in ['H0','R2','R4','TBSc','Contour','Q8']:
            trials=z.get('trials') or []
            assert len(trials)==p['trials']==z['attempts']
            assert z['attempts']==spec['count'] or p['status']=='no_reference'
            assert z['valid']==sum(t['accepted']>=0 for t in trials)
            for t in trials:
                if t['accepted']>=0:
                    assert o[t['accepted']]['end']['q']==t['q']
                    if k in ('A','AR','ARflex'):
                        assert t['err_mm']<=(2 if k=='A' else 20)+1.e-8
                        assert t['err_full']<=(2 if k=='A' else 15)+1.e-8
        if p['chosen']>=0:
            assert o[p['chosen']]['check']['path']
            if k not in ('R4','R2','TBSc'):
                assert not any(q['check']['path'] and q['score']>p['score'] for q in o),k
        elif k not in ('R4','R2','TBSc'):
            assert not any(q['check']['path'] for q in o)
        assert all(q['check']['gain']<=r['nroi']-r['seen'] for q in o)
    if timed:return
    def best(k):
        v=methods[k];i=v['plan']['chosen']
        if i<0:return None
        item=v['options'][i]
        return item['end'],item['score'],item['check']
    assert best('R2')==best('H0')
    for a,b in [('P0','A'),('P0','AR'),('P0','ARflex'),('P0','noNoise'),('P0','noQ'),('P0','noFK'),('P0','randomDir')]:
        assert methods[a].get('references')==methods[b].get('references')
def smoke():
    cfg=settings()
    with Pipe(cc) as probe,Pipe(cwd=verify(ver)[0]) as simulator,Pipe('bin/generate') as gen:
        for family in ['free','sealed','matrix','duct']:
            f=gen(dict(type=family,seed=8149 if family!='duct' else 9110,counts=[4],widths=[70 if family!='duct' else 86]))
            for slot in (['entry','limit'] if family in ['free','sealed'] else ['entry','first','middle','limit']):
                k=19219;h,_=history(simulator,f,cfg,slot,'R2',k)
                q=inputs(f,cfg,'R2',slot,h,k,False)
                r=probe(q);inspect_result(r,cfg,slot,False)
                if slot=='entry':
                    for tag in ['R2','P0','B','noNoise','noF','noQ','Contour']:
                        p=dict(cfg['selectors'][tag],draws=135)
                        v=simulator(request(f['scenes'][0],p,k));x=v['steps'][0]
                        z=r['methods'][tag];u=z['plan'];b=x['plan']
                        for key in ['status','score','ds','u','reasons','rank','bridges','chosen','n_path']:
                            assert u.get(key)==b.get(key),(tag,key,u.get(key),b.get(key))
                        if b['chosen']>=0:
                            probe0=z['options'][b['chosen']]['check']
                            assert probe0['gain']==(v['steps'][1]['new'] if len(v['steps'])>1 else 0)
                    if family=='sealed':
                        q['scene']['geom'].append(dict(c=[5,190,8],h=[6,7,5],r=[[1,0,0],[0,1,0],[0,0,1]],tag='back',radius=0))
                        r2=probe(q)
                        for key in cfg['selectors']:
                            assert r['methods'][key]['plan']==r2['methods'][key]['plan']
                        assert sum(t['check']['gain'] for d in r['methods'].values() for t in d.get('options',[]))==0
                print('PASS frozen',family,slot,len(h),r['seen'],sum(d['valid'] for d in r['methods'].values()),
                      'P0 ms',r['methods']['P0']['ms'],flush=True)
            v=probe(inputs(f,cfg,'R2',slot,h,k,True))
            inspect_result(v,cfg,slot,True)
            print('PASS budgets',family,sum(d['cap'] for d in v['methods'].values()),flush=True)
def configure():
    fixed('snapshot/plan.json',encode(settings())+b'\n')
    scenes('poses',setup())
    names=[str(p) for p in Path('snapshot').glob('*') if p.is_file() and p.name!='inputs.lock']
    names+=['manifests/final-inputs.lock','data/scenes/poses/worlds.json','archive/F01/code.lock',
            'docs/冻结地图与反事实补充方案.md']
    fixed('snapshot/inputs.lock',''.join(digest(p)+'  '+p+'\n' for p in sorted(names)).encode())
def checklock():
    for line in Path('snapshot/inputs.lock').read_text().splitlines():
        h,p=line.split('  ',1)
        assert digest(p)==h,p
    return digest('snapshot/inputs.lock')
def batch(workers):
    lock=checklock();cfg=read('snapshot/plan.json')
    assert cfg==settings()
    entries=keys('poses')
    others={t['geometry'] for t in get_csv('analysis/protocol/scenes.csv.gz')}
    assert len(entries)==128 and len({t['geometry'][0] for t in entries}-others)==128
    dir0.mkdir(parents=True,exist_ok=True)
    guard=open(dir0/'poses.lck','w');fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    fixed(dir0/'run.json',encode(dict(spec=cfg,lock=lock))+b'\n')
    local=threading.local();processes=[]
    items=[]
    for x in entries:
        for slot in cfg['slots']:
            for timed in (True,False):items.append((x,slot,timed))
    random.Random(18591).shuffle(items)
    where=verify(ver)[0]
    def work(it):
        x,slot,timed=it;ident=x['id'];base=dir0/'parts'/ident
        kind='timed' if timed else 'count'
        dest=base/(slot+'_'+kind+'.json.gz')
        key=sha(encode([lock,x,slot,kind]))
        ok=dest.with_suffix('.ok')
        if ok.exists():
            r=read(ok);assert r['key']==key and digest(dest)==r['hash']
            return r
        if not hasattr(local,'sim'):
            local.sim=Pipe(cwd=where);local.probe=Pipe(cc);processes.extend([local.sim,local.probe])
        f=read(fpath('poses',ident));source=cfg['prefixes'][f['seed']%4]
        k=stream(cfg['stream'],ident,0)
        h,status=history(local.sim,f,cfg,slot,source,k)
        args=inputs(f,cfg,source,slot,h,k,timed)
        data=local.probe(args);inspect_result(data,cfg,slot,timed)
        dump(dest,dict(history=h,source_end=status,output=data,order=[q['method'] for q in args['methods']]))
        out=dict(id=ident,slot=slot,mode=kind,source=source,tick=len(h)-1,key=key,file=str(dest),hash=digest(dest))
        dump(ok,out);return out
    output=[];last=0.
    with open(dir0/'events.jsonl','a',buffering=1) as log:
        try:
            with cf.ThreadPoolExecutor(max_workers=max(1,min(2,workers))) as pool:
                for r in pool.map(work,items):
                    output.append(r);n=len(output)
                    log.write(encode(dict(utc=stamp(),n=n,**r)).decode()+'\n')
                    if time.monotonic()-last>60:
                        resource();last=time.monotonic();print(stamp(),n,'/',len(items),flush=True)
        finally:
            for p in processes:p.__exit__(None,None,None)
    output.sort(key=lambda v:v['file'])
    fixed(dir0/'index.json',encode(output)+b'\n')
    print('PASS',stamp(),len(output),'batches')
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='smoke':smoke()
    elif sys.argv[1]=='freeze':configure()
    elif sys.argv[1]=='batch':batch(int(sys.argv[2]))
    else:raise ValueError('smoke/freeze/batch')

