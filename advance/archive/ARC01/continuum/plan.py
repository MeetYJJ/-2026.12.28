#!/usr/bin/python3
from pathlib import Path
import sys,shutil,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
from equivalence import compare
cc='continuum/pcc'
release='ARC01'
tags='R2 H0 R4 Masked TBSc Q8 Deep Contour Straight Axial'.split()
def conditions():
    return {t:methods()[t] for t in tags}
def checks():
    cfg=conditions()
    with Pipe(cc) as sim,Pipe('bin/generate') as gen:
        for name in ('free','sealed','small','straight','edge','mislead','matrix','duct'):
            f=gen(dict(type=name,seed=8007 if name!='duct' else 9006,counts=[3 if name=='duct' else 4],widths=[94]))
            w=f['scenes'][0]
            for sd in (False,True):
                def one(p,what=w,short=False,full=False):
                    u=sim(request(what,p,234589,one=short,full=full,override=dict(task=dict(smooth_follow=sd))))
                    validate(u);return u
                a=one(cfg['H0']);b=one(cfg['R2'])
                compare(a,b)
                if name=='sealed':
                    altered=copy.deepcopy(w);altered['geom'].append(dict(c=[6,250,4],h=[8,10,8],r=[[1,0,0],[0,1,0],[0,0,1]],tag='secret',radius=0))
                    for k in tags:
                        u=one(cfg[k],short=True,full=True)['steps'][0]
                        v=one(cfg[k],what=altered,short=True,full=True)['steps'][0]
                        assert u['plan']==v['plan'] and u['range']==v['range'] and u['seen']==v['seen']==0
                if name in ('free','straight','sealed','small','edge'):
                    s=one(cfg['Straight'])['summary']
                    if name in ('free','straight'):assert s['success']==1 and s['frames']==17
                    else:assert not s['success']
                    if name=='sealed':assert a['summary']['roi_after']==0
                if name=='duct':
                    for k in tags:
                        z=one(cfg[k])
                        print('sample',k,sd,z['summary']['status'],z['summary']['episode_ms'])
                print('PASS',name,sd,a['summary']['status'],a['summary']['frames'],flush=True)
def allocations():
    fresh=dict(flex=dict(version='S01',design=design(580000,590000,64)))
    sel=conditions()
    cc_cfg=dict(sel)
    for k,v in sel.items():
        v=copy.deepcopy(v) if isinstance(v,dict) else dict(method=v)
        cc_cfg[k+'_avg']=dict(v,options=dict(override=dict(task=dict(smooth_follow=True))))
    return dict(worlds=fresh,batches={
        'flex_rigid':experiment(sel,vers='F01',split='flex'),
        'flex_arc':experiment(cc_cfg,vers=release,split='flex',program=cc),
        'plain_arc':experiment({k:v for k,v in cc_cfg.items() if k.split('_')[0] in ('R2','Contour','TBSc','Q8','R4','Masked')},
                              vers=release,split='plain',program=cc)})
def archive():
    where=Path('archive')/release
    if where.exists():raise FileExistsError(str(where))
    out=allocations()
    fixed('continuum/spec.json',encode(out)+b'\n')
    verify('F01')
    files=sorted([p for p in Path('continuum').rglob('*') if p.is_file() and '__pycache__' not in str(p)])
    files+=[Path(k) for k in ('config/arm.json','baseline/config/p0.json','baseline/config/comparison.json','docs/连续体复核方案.md')]
    files+=list(Path('archive/F01/src').glob('*'))+list(Path('archive/F01/baseline').glob('*.hpp'))
    rows=[]
    for p in sorted(files):
        target=where/p;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
        rows.append(digest(target)+'  '+str(p)+'\n')
    fixed(where/'code.lock',''.join(rows).encode())
    dump(where/'release.json',dict(release=release,lock=digest(where/'code.lock'),files=len(files),created=stamp()))
    verify(release)
    scenes('flex',out['worlds']['flex'])
    new={h for x in keys('flex') for h in x['geometry']}
    past={h for x in keys('poses') for h in x['geometry']}|{r['geometry'] for r in get_csv('analysis/protocol/scenes.csv.gz')}
    assert len(new)==2048 and not new&past
    inp=[where/'code.lock',Path('data/scenes/flex/worlds.json'),Path('data/scenes/plain/worlds.json')]+files
    fixed('manifests/continuum.lock',''.join(digest(p)+'  '+str(p)+'\n' for p in inp).encode())
    print('PASS',stamp(),release,len(new),'new worlds. Reuse of plain exactly paired with F01 barrier.')
def execute(j):
    spec=read('continuum/spec.json');assert spec==allocations()
    for s in Path('manifests/continuum.lock').read_text().splitlines():
        h,p=s.split('  ',1)
        assert digest(p)==h,p
    for k in ['flex_arc','flex_rigid','plain_arc']:
        run(k,spec['batches'][k],workers=min(j,4))
        process(k,workers=min(j,4))
def cross(prefix,runs):
    p=Paired([runs[0]]);q=Paired([runs[1]])
    assert p.keys==q.keys
    # Discrete model first. Add separate unique names for PCC policies.
    names=['PCC_'+k for k in q.tags]
    p.x=np.concatenate([p.x,q.x],axis=0)
    for k,z in zip(names,q.tags):
        p.prefix[k]=q.prefix[z];p.files[k]=q.files[z]
    p.tags+=names
    folder=Path('analysis/results')/prefix
    p.details(folder)
    save_csv(folder/'paired.csv.gz',p.traces('PCC_R2'))
    keep=['PCC_R2','PCC_R2_avg','R2']
    allrows=[];by=[]
    for a in keep:
        allrows.extend(p.effects(a,np.ones(p.N,dtype=bool),family='all'))
        for t in p.families:
            by.extend(p.effects(a,p.types==t,family=t))
    save_csv(folder/'effects.csv',allrows)
    save_csv(folder/'by_family.csv',by)
    if prefix=='pcc_plain':
        z=np.array([family(s,i)['scenes'][j]['barrier']['blocked'] for s,f,i,j,*_ in p.keys])
        assert p.val('success')[:,z].sum()==0
        save_csv(folder/'feasibility.csv',(x for b in (False,True) for x in p.summary(z==b,blocked=int(b))))
    print('PASS',prefix,p.N,len(p.tags),'matched controls',flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='smoke':checks()
    elif sys.argv[1]=='freeze':archive()
    elif sys.argv[1]=='run':execute(int(sys.argv[2]))
    elif sys.argv[1]=='flex':cross('pcc',['flex_rigid','flex_arc'])
    elif sys.argv[1]=='plain':cross('pcc_plain',['barrier','plain_arc'])
    else:raise ValueError('smoke/freeze/run/flex/plain')

