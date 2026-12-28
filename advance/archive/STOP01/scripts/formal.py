#!/usr/bin/python3
"""Build release, cell lists and paired arms for the held-out experiments."""
from validation import *
from design import tuned,design
from tight_plan import tight
from foreign_plan import held,diameter
from plain_plan import jobs as unscreened
from mechanics import ablations,variants
V='F01'
prespecified='P3F Q8 Contour Deep Work VisualWork H0'.split()
def selected():return read('analysis/val/final.json')['selected']
def methods():
    alg=proposed()
    assert read('analysis/val/final.json')['parameters']==alg[selected()]
    for key in ('tune','lp_tune'):
        win,peak=choices(key);alg.update(win);alg.update(peak)
    for name in 'P0 P3 Coverage Push Random P0F'.split():alg[name]=name
    alg.update(H0_default=tuned()['H0_00'],Q8_40=tuned()['Q8_00'],Q8_60=tuned()['Q8_04'],
               Contour_default=tuned()['Contour_00'],P3F_default=tuned()['P3F_00'])
    alg['Masked']=dict(alg['R4'],mask_peek=True)
    return alg
def subsets(alg):
    def take(msg):return {k:alg[k] for k in msg.split()}
    core=take('H0 R1 R2 R3 R4 Masked P3F Q8 Contour Deep Work VisualWork TBSc Straight Axial Random')
    assert set(prespecified+[selected()])<=set(core)
    base={k:v for k,v in alg.items() if k not in core}
    ext=take('R2 R3 R4 Masked P0 P3F Q8 Contour Deep Work VisualWork TBSc LPax Straight Axial')
    ext[selected()]=alg[selected()]
    diagnostics=ablations()
    diagnostics['R2']=alg['R2']
    sensitivity={}
    for k,p in variants().items():
        for tag in ('R2','R4','TBSc','Contour'):
            sensitivity[tag+'__'+k]=dict(alg[tag],options=dict(override=p))
    return dict(confirm=('test',core),comparison=('test',base),stress=('stress',ext),
                foreign=('external',ext),barrier=('plain',ext),
                limiting=(['control','diameter'],alg),removal=('test',diagnostics),variation=('sensor',sensitivity))
def structure():
    d=worlds('test')
    d.update(stress=tight('S03T','test'),external=held('S03T'),plain=unscreened(V),diameter=diameter('S03T'),
             sensor=dict(version='S01',design=design(540000,550000,64)),
             control=dict(version='S01',design=[dict(type=k,start=690000+i,size=1)
                      for i,k in enumerate(('free','straight','sealed','small','edge','mislead'))]))
    return d
def configs():
    groups=subsets(methods());world=structure()
    configurations={'geometry':dict(worlds=world,batches={})}
    for key,(v,m) in groups.items():
        configurations[key]=dict(worlds={},batches={key:experiment(m,vers=V,split=v)})
    return configurations
def allocate():
    for key,p in configs().items():
        fixed('config/'+key+'.json',encode(p)+b'\n')
        for name,b in p['batches'].items():print(name,b['set'],len(b['methods']),'methods')
def audit(complete=True):
    import plain_plan
    seeds={};seen={};summ=[];records=[]
    for name in ['tune','dev','tightdev','val']+list(structure()):
        folder=Path('data/scenes')/name
        spec=read(folder/'spec.json')
        if name in structure():
            sp=structure()[name]
            _,h=verify(sp['version'])
            assert spec==dict(sp,lock=h)
        rows=keys(name);d=collections.Counter()
        assert len(rows)==len(list(expand(spec)))
        for job,x in zip(expand(spec),rows):
            p=fpath(name,x['id']);g=read(p)
            assert g['seed']==job['seed'] and g['type']==job['type']
            assert x['id']==g['type']+'_'+str(g['seed'])
            assert x['n']==len(g['scenes'])
            key=g['seed']
            if key in seeds:raise ValueError(('seed overlap',name,key,seeds[key]))
            seeds[key]=name
            if name=='plain':plain_plan.check(g)
            for i,w in enumerate(g['scenes']):
                h=sha(encode(w['geom']))
                assert h==x['geometry'][i]
                if h in seen:
                    raise ValueError(('geometry overlap',h,name,x['id'],seen[h]))
                seen[h]=(name,x['id'],i);d[g['type']]+=1
                c=g.get('cert',{})
                records.append(dict(split=name,id=x['id'],idx=i,family=g['type'],seed=g['seed'],geometry=h,sha=x['hash'],
                          count=w.get('n',-1),width=w.get('width',-1),witness=int('witness' in g),
                          trials=c.get('attempts',''),barrier=int(w.get('barrier',{}).get('blocked',False))))
        print('DISJOINT',name,len(rows),dict(d),flush=True)
        summ.append(dict(split=name,n=len(rows),geometries=sum(d.values()),hash=digest(folder/'worlds.json')))
    save_csv('analysis/protocol/scenes.csv.gz',records)
    save_csv('analysis/protocol/split.csv',summ)
    counts={x['split']:x['geometries'] for x in summ}
    runs=[]
    for name,(sp,met) in subsets(methods()).items():
        n=sum(counts[s] for s in ([sp] if isinstance(sp,str) else sp))
        runs.append(dict(batch=name,sets='+'.join(sp) if isinstance(sp,list) else sp,methods=len(met),cases=n,
                         total=len(met)*n,version=V,config=digest('config/'+name+'.json')))
        if complete:
            cfg,r=check_all(name)
            assert len(met)*n==sum(x['n'] for x in r)
    save_csv('analysis/protocol/planned.csv',runs)
    print('PASS',sum(r['total'] for r in runs),'episodes, independent seed IDs and geometry hashes')
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='allocate':allocate()
    elif sys.argv[1]=='audit':audit(complete=False)
    elif sys.argv[1]=='check':audit()
    else:raise ValueError('allocate, audit or check')

