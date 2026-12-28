#!/usr/bin/python3
"""Mechanism check only. Choose the extra view once, at the same R4 trigger."""
from pathlib import Path
import sys,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
from paired_build import without_time
folder=Path('analysis/matched')
release='ASK01'
def parameters():
    all0=methods()
    labels={k:all0[k] for k in ('R2','R4','Masked')}
    labels['Drop']=dict(all0['Masked'],condition='Drop')
    for k in ('Align','Small','PS','PF'):labels[k]=dict(all0['R4'],condition=k)
    for k in range(1,4):labels['Draw'+str(k)]=dict(all0['R4'],condition='Draw',repeat=k)
    return dict(worlds=dict(extra_peek=dict(version='S01',design=design(760000,770000,128))),
                batches=dict(matched=experiment(labels,vers=release,split='extra_peek',stream=96671)))
def peek(o):
    loc=[i for i,t in enumerate(o['steps']) if (t.get('plan',{}).get('extra') or {}).get('peek')]
    assert len(loc)<=1
    return loc[0] if loc else -1
def validate_group(g):
    b=g['R4'];n=peek(b);a=g['R2'];m=g['Masked']
    assert peek(a)==-1
    for k,o in g.items():
        validate(o)
        if k!='R2':assert peek(o)==n,(k,n)
        end=None if n<0 else n+1
        assert [p['state'] for p in b['steps'][:end]]==[p['state'] for p in o['steps'][:end]]
        assert [p['seen'] for p in b['steps'][:end]]==[p['seen'] for p in o['steps'][:end]]
        if n<0:
            for field in ['y','roi_after','status','actions','min_lower','q_motion','sum_abs_spool']:
                assert b['summary'][field]==o['summary'][field]
        else:
            r=o['steps'][n];pl=r['plan']
            if k!='R2':assert pl['extra']['rim']==b['steps'][n]['plan']['extra']['rim']
            assert (pl['ds']>0)==(k in ('Drop','R2'))
            if k in ('Drop','Masked'):
                u=(a if k=='Drop' else b)['steps'][n]
                assert r['execution']==u['execution']
            if k not in ('R2','R4','Masked','Drop'):
                assert pl['extra']['original_slot']==b['steps'][n]['plan']['extra']['slot']
                assert pl['extra']['eligible']>0
                if pl['extra']['slot']==pl['extra']['original_slot']:
                    assert r['execution']==b['steps'][n]['execution']
            if n+1<len(o['steps']):
                q=o['steps'][n+1];masked=k in ('Masked','Drop')
                assert q.get('masked',False)==masked
                if masked:assert q['new']==0 and q['observation']['valid']==0
    return n
def smoke():
    plan=parameters()['batches']['matched']
    tokens=plan['methods']
    tally=collections.Counter()
    with Pipe('matched/sim') as sim,Pipe('bin/sim',cwd=verify('F01')[0]) as old:
        peek0=next(v for v in get_csv('analysis/r4dev/rim_probe.csv') if v['direct_risk']=='1' and v['aimed_ok']=='1')
        work=[('dev',peek0['id'],int(peek0['index'])),('dev','duct_220000',12),
              ('dev','matrix_210001',8),('control','sealed_690002',0)]
        for name,key,i in work:
            w=family(name,key)['scenes'][i];seed=stream(44129,key,i)
            g={k:sim(request(w,p,seed)) for k,p in tokens.items()}
            j=validate_group(g);tally[j>=0]+=1
            for k in ['R4','R2','Masked']:
                expected=old(request(w,tokens[k],seed))
                assert without_time(expected)==without_time(g[k])
            print('PASS',name,key,i,'tick',j,len(g),'traces',flush=True)
            if name=='control':
                twin=copy.deepcopy(w);twin['geom'].append(dict(c=[30,210,0],h=[20,10,12],
                     r=[[1,0,0],[0,1,0],[0,0,1]],tag='hidden',radius=0))
                for k,p in tokens.items():
                    x=sim(request(twin,p,seed))
                    assert without_time(x)==without_time(g[k])
        assert tally[True] and tally[False]
    print('PASS matched first image history and hidden geometry',tally,flush=True)
def freeze():
    fixed('matched/spec.json',encode(parameters())+b'\n')
    base=Path('archive')/release
    deps=['matched/Makefile','matched/sim.cpp','matched/sim','matched/spec.json','matched/run.py',
          'docs/补看方向配对复核.md','manifests/final-inputs.lock','archive/F01/code.lock','archive/S01/code.lock',
          'bin/rim_probe','scripts/batch.py','scripts/metrics.py','scripts/inference.py']
    archive,_=verify('F01')
    listing={'bin/sim':Path('matched/sim'),'matched/run.py':Path('matched/run.py'),
            'matched/sim.cpp':Path('matched/sim.cpp'),'matched/spec.json':Path('matched/spec.json'),
            'config/arm.json':archive/'config/arm.json'}
    for k in ('baseline/config/p0.json','baseline/config/comparison.json'):listing[k]=archive/k
    for sub in ['baseline','src']:
        for x in (archive/sub).glob('*.hpp'):listing[str(x.relative_to(archive))]=x
    for name,p in listing.items():
        dest=base/name;fixed(dest,p.read_bytes())
        if name=='bin/sim':dest.chmod(0o755)
    content=''.join(digest(base/name)+'  '+name+'\n' for name in sorted(listing))
    fixed(base/'code.lock',content.encode())
    if not (base/'release.json').exists():
        dump(base/'release.json',dict(lock=digest(base/'code.lock'),release=release,created=stamp(),files=len(listing)))
    verify(release)
    deps+=[str(base/'code.lock')]
    fixed('manifests/peek-settings.lock',''.join(digest(k)+'  '+k+'\n' for k in deps).encode())
def check(name):
    for line in Path('manifests/'+name+'.lock').read_text().splitlines():
        h,p=line.split('  ',1);assert digest(p)==h,p
    verify(release)
    q=read('matched/spec.json');assert q==parameters()
    return q
def build():
    q=check('peek-settings')
    for name,spec in q['worlds'].items():
        scenes(name,spec)
    old=set();g=set()
    for ix in sorted(Path('data/scenes').glob('*/worlds.json')):
        if ix.parent.name=='extra_peek':continue
        for v in read(ix):old.update(v['geometry'])
    for z in keys('extra_peek'):
        assert z['n']==16
        assert not old.intersection(z['geometry'])
        g.update(z['geometry'])
    assert len(g)==4096
    deps=['manifests/peek-settings.lock','data/scenes/extra_peek/worlds.json']
    fixed('manifests/matched.lock',''.join(digest(k)+'  '+k+'\n' for k in deps).encode())
    print('PASS',len(g),'new geometries disjoint from',len(old),'hashes',flush=True)
def execute(cores='2'):
    check('peek-settings');q=check('matched')
    run('matched',q['batches']['matched'],workers=max(1,min(int(cores),4)))
def measures(probe,g,s,x,w,id0,i):
    j=validate_group(g);flag=int(j>=0)
    if flag:
        t=g['R4']['steps'][j]
        target=t['plan']['extra']['rim']
        winner=t['plan']['extra']['slot']
        prev=t['state']['tip'][1]
    else:
        prev='';winner=-1
    for k,o in g.items():
        u=o['summary']
        stop=swap=seen=unique=arrive=counter=new=0
        slot=-1;delta=dx=dz=0.;plan_vis=''
        if flag:
            h=o['steps'][j];op=h['plan'];extra=op['extra']
            slot=extra['slot'];dx,dz=op['u']
            stop=int(op['ds']==0);swap=int(slot!=winner)
            delta=np.linalg.norm(np.subtract(h['state']['q'],h['execution'][-1]['command']['q']))
            arrive=int(j+1<len(o['steps']))
            a=o['steps'][j+1] if arrive else None
            r=probe(dict(scene=dict(geom=w['geom']),base=None,peek=None if a is None else a['state'],rim=target))
            unique=r['unique'];counter=r['peek']
            if arrive and not a.get('masked',False):
                seen=counter;new=a['new']
            if stop:plan_vis=op['terms']['visible_rim']
        yield dict(tag=k,family=id0.split('_')[0],id=id0,idx=i,stream=o['stream'],file=s[k],sha=x[k],tick=j,
                  act=flag,from_y=prev,slot=slot,changed=swap,stationary=stop,dx=dx,dz=dz,turn=delta,arrived=arrive,
                  predicted=plan_vis,targets=unique,potential=counter,rim=seen,new=new,success=u['success'],
                  risk=int(u['status'] in ['contact','uncertified']),status=u['status'],gain=(u['roi_after']-u['roi_init'])/u['roi_total'],
                  steps=u['actions'],motion=u['q_motion'],cable=u['sum_abs_spool'],y=u['y'])
def probe_all():
    cfg,items=check_all('matched');out=[]
    with Pipe('bin/rim_probe') as probe:
        for counter,(ss,x) in enumerate(cases(cfg)):
            ident=x['id'];f=family(ss,ident)
            p={k:str(path('matched',ss,ident,k)) for k in cfg['methods']}
            hashes={k:digest(v) for k,v in p.items()}
            assert all(hashes[k]==read(Path(v).with_suffix('.ok'))['hash'] for k,v in p.items())
            d=Path('data/paired_look')/(ident+'.json.gz')
            key=sha(encode([hashes,x['hash'],digest('manifests/matched.lock')]))
            if not d.exists():
                u={k:read(v) for k,v in p.items()}
                rows=[value for i,w in enumerate(f['scenes']) for value in measures(probe,{k:v[i] for k,v in u.items()},p,hashes,w,ident,i)]
                dump(d,dict(key=key,items=rows))
            t=read(d);assert key==t['key']
            out.extend(t['items'])
            if counter%25==24:print(stamp(),counter+1,len(out),flush=True)
    assert len(out)==4096*11
    save_csv(folder/'paired_views.csv.gz',out)
    return out
def report():
    check('peek-settings');check('matched')
    process('matched',2)
    p=Paired(['matched']);p.infer(Path('analysis/results/matched'),'R4')
    data=probe_all()
    group=collections.defaultdict(list)
    for row in data:group[row['tag']].append(row)
    cols='act changed stationary turn arrived targets potential rim new success risk gain steps motion cable y'.split()
    sums=[];effects=[];pairs=[]
    keys0={}
    for tag in sorted(group):
        a=sorted(group[tag],key=lambda v:(v['id'],v['idx']))
        tags=[(v['id'],v['idx'],v['stream'],v['tick']) for v in a]
        if keys0:assert tags==pairs
        else:pairs=tags
        v=np.array([[o[k] for k in cols] for o in a])
        keys0[tag]=v
    assert len(set(pairs))==4096
    act=keys0['R4'][:,0]>0
    keys0['DrawMean']=np.mean([keys0['Draw'+str(i)] for i in [1,2,3]],axis=0)
    fam=np.array([v[0].split('_')[0] for v in pairs])
    for nm,fmask in [('all',np.ones(len(pairs),bool)),('duct',fam=='duct'),('matrix',fam=='matrix')]:
        n=int(fmask.sum())//16
        sizes=(128,128) if n==256 else (128,)
        W=boot_weights(sizes)
        for sample,keep in [('all',fmask),('active',act&fmask)]:
            sizes0=keep[fmask].reshape(n,-1).sum(axis=1)
            scale=W@sizes0
            assert scale.min()>0
            Z={k:v[fmask]*keep[fmask,None] for k,v in keys0.items()}
            U={k:v.reshape(n,16,-1).sum(axis=1) for k,v in Z.items()}
            means={k:u.sum(axis=0)/keep.sum() for k,u in U.items()}
            ident=dict(family=nm,section=sample,episodes=int(keep.sum()),mothers=int((sizes0>0).sum()))
            for k,v in means.items():
                sums.append(dict(**ident,tag=k,**dict(zip(cols,v))))
            comp=[('R4',k) for k in keys0 if k!='R4']+[('R2','Drop'),('R4-Masked','R2-Drop')]
            for l,r in comp:
                if l=='R4-Masked':v=U['R4']-U['Masked']-U['R2']+U['Drop']
                else:v=U[l]-U[r]
                delta=v.sum(axis=0)/keep.sum()
                lo,hi=np.percentile((W@v)/scale[:,None],[2.5,97.5],axis=0)
                record=dict(**ident,ref=l,other=r)
                for idx,c in enumerate(cols):
                    record[c+'_d']=delta[idx];record[c+'_lo']=lo[idx];record[c+'_hi']=hi[idx]
                effects.append(record)
    save_csv(folder/'summary.csv',sums);save_csv(folder/'comparisons.csv',effects)
    print('PASS matched',len(data),'activation',sum(act),flush=True)
if __name__=='__main__':
    os.chdir(root)
    {'smoke':smoke,'freeze':freeze,'generate':build,'run':execute,'stats':report}[sys.argv[1]](*sys.argv[2:])

