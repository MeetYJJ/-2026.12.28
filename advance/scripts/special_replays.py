#!/usr/bin/python3
"""Extra traces for analytic bores and single-choice interventions.
Keep the ordinary frozen record encoder unchanged and check the extra fields.
"""
from replays import *
sys.path.insert(0,str(root))
from chamber import run as chamber
from audit import intervene
def generate_trace(token,d,raw,detail):
    subset(raw,detail);validate(detail)
    g=d['sensor'];newlo=np.array(g['lo']);u=g['voxel']
    xwidth,ywidth,zwidth=np.ceil((np.array(g['hi'])-newlo)/u).astype(int)
    assert u==8 and (g['width'],g['height']) in ((64,48),(40,30))
    shift=(lo-newlo)/u
    assert np.all(shift==shift.astype(int)) and np.all(shift>=0)
    def mapping(i):
        return int(i%nx+shift[0]+xwidth*(i//nx%ny+shift[1]+ywidth*(i//(nx*ny)+shift[2])))
    free={mapping(k) for k in init}
    d['initial']=keyset(free);hit=set();seen=0
    def target(i):
        x,y,z=newlo+u*(np.array([i%xwidth,i//xwidth%ywidth,i//(xwidth*ywidth)])+.5)
        return -100<=x<100 and 260<=y<420 and -100<=z<100
    d['summary']=raw['summary'];d['stream']=raw['stream'];d['frames']=[]
    checked=0;trials=0
    for st,t in zip(raw['steps'],detail['steps']):
        assert len(t['range'])==g['width']*g['height']
        v=t['state'];validate_state(v,d['kind']=='pcc');checked+=1
        f,o=set(t['free'] or []),set(t['hit'] or [])
        assert not (f&o)
        new={i for i in (f|o)-(free|hit) if target(i)}
        hit.update(o);free.update(f);free.difference_update(hit)
        seen+=len(new)
        assert seen==t['seen'] and len(new)==t['new'] and len(hit)+len(free)==t['known']
        z=dict(state=v,observation=st['observation'],seen=seen,added=len(new),range=encoded_distance(t['range']),
               newroi=keyset(new),mark=keyset(o),empty=keyset(f),front=keyset(t.get('front') or []),
               centers=t.get('patch',[]),points=t['points'],known=t['known'],masked=t.get('masked',False),
               nfront=len(t.get('front') or []),decision=st.get('decision_ms',0.),fusion=st['fusion_ms'],
               sensor=st['sensor_ms'],free=len(free),occ=len(hit))
        if 'behind' in t:z['behind']=t['behind']
        if 'plan' in t:
            p=t['plan'];trials+=p['trials'];z['plan']=p
            for e in (p.get('candidates') or []):
                e['end']={k:e['end'][k] for k in ['tip','cam','max_deg','peak_mm']}
                e.pop('via',None)
            if p['chosen']>=0:assert p['rank']==p['candidates'][p['chosen']]['rank']
        if 'execution' in t:
            z['motion']=[]
            for e in t['execution']:
                end=e.get('stop',e['command']);validate_state(end,d['kind']=='pcc');checked+=1
                j=dict(end=end,touched='stop' in e,lower=e['lower'],points=e['queries'])
                if 'stop' in e:j.update(uncertified=e['uncertified'],obj=e['obj'],link=e['link'],t0=e['safe_t'],t1=e['until_t'])
                z['motion'].append(j)
        d['frames'].append(z)
    assert trials==raw['summary']['attempts']
    loc=viewroot/'records'/(token+'.js')
    atomic(loc,b'window.openTrial('+encode(token)+b','+encode(compact(d))+b');\n')
    return dict(method=d['method'],token=token,run=d['run'],sha=digest(loc),file=d['source'],file_sha=d['hash'],
                status=raw['summary']['status'],count=len(d['frames']),states=checked,initial=d['frames'][0]['seen'],end=seen,trials=trials)
def analytic(label,tag):
    f=Path('data/chamber/parts')/label/'base'/(tag+'.json.gz')
    mark=read(f.with_suffix('.ok'));assert mark['hash']==digest(f)
    cfg=read('chamber/config.json');assert cfg==chamber.design()
    sample=read(f);j=chamber.request(cfg,label,'base',tag,True)
    assert mark['key']==sha(encode([dict(j,full=False),digest('manifests/chamber.lock')]))
    with Pipe('chamber/sim') as sim:z=sim(j)
    assert chamber.measured(z)==sample['post']
    bore=cfg['worlds'][label]
    d=dict(run='chamber',set='engineering',id='aperture_'+label,idx=0,method=tag,
           arm=real['arm'],sensor=dict(grid,**cfg['variants']['base']['sensor']),task=real['task'],
           overrides=cfg['variants']['base'],settings=j['policy'],kind='uj',world=[],chamber=bore,
           n=len(bore['bores']),width=bore['bores'][1]['diameter'],source=str(f),hash=mark['hash'],
           geometry=sha(encode(bore)),version='圆孔')
    return generate_trace('chamber_'+label+'_'+tag,d,sample['episode'],z)
def rescue(row):
    key=row['key'];t=int(row['last']);slot=int(row['late_slot'])
    assert t>=0 and slot>=0 and row['recoverable']=='1'
    source=Path('data/redirect/parts')/key/('%02d.json.gz'%t)
    h=digest(source);assert read(source.with_suffix('').with_suffix('.ok'))['sha']==h
    part=read(source)
    trial=next(x for x in part['items'] if x['choice']['order']==slot)
    assert trial['outcome']['success']==1 and not trial['outcome']['selected']
    k=int(row['idx']);name=row['id'];origin=part['origin']
    assert digest(origin)==part['origin_sha']
    base=read(origin)[k]
    w=family('test',name)['scenes'][k]
    policy=read('data/confirm/run.json')['methods']
    j=request(w,policy['R2'],base['stream'],exhaustive=policy['H0'],at=t,order=slot,full=True)
    with Pipe('audit/intervene') as sim:detail=sim(j)
    r=dict(steps=base['steps'][:t]+trial['steps'],summary=trial['summary'],stream=base['stream'],method=base['method'])
    d=dict(run='redirect',set='test',id=name,idx=k,method='Switch',arm=real['arm'],sensor=grid,task=real['task'],
           overrides=dict(step=t,order=slot,rank=trial['choice']['rank'],origin=origin,origin_sha=part['origin_sha']),
           settings=j['policy'],kind='uj',world=w['geom'],n=w['n'],width=w['width'],source=str(source),hash=h,
           geometry=digest(fpath('test',name)),version='离线替换')
    assert detail['summary']['success']==1 and detail['steps'][t]['plan']['extra']['forced']==slot
    return generate_trace('redirect_'+key+'_Switch',d,r,detail)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='rescue':
        row=next(x for x in get_csv('analysis/redirect/failures.csv') if x['recoverable']=='1')
        print(rescue(row))
    else:
        for name in sys.argv[1:]:print(analytic(name,'R2'))


# Some multi-policy overlays are named sim or select for both models.
# Use the logged shape type and an independent FK check for each command.
from replays import pack as base_pack
def alternate(name):
    return name.startswith(('curve_','stop_','eco_','workarc_')) or name in ('nav','handoff','goal','entrance','shift')
def pack(name,ss,ident,index,tag):
    if not alternate(name):return base_pack(name,ss,ident,index,tag)
    cfg=read('data/'+name+'/run.json');p=path(name,ss,ident,tag)
    h=digest(p);mark=read(p.with_suffix('.ok'));assert mark['hash']==h
    g=fpath(ss,ident);w=read(g)['scenes'][index]
    assert mark['key']==sha(encode([digest('data/'+name+'/run.json'),ss,digest(g),tag]))
    ask=task_request(cfg,tag,ss,{'id':ident},index,w)
    ask['full']=True
    optics=ask.get('override',{}).get('sensor',{})
    assert not optics or name=='curve_fov' and set(optics)<=set(('width','height','tan_x','tan_z'))
    exe=cfg.get('program','bin/sim')
    cwd,lock=verify(cfg['version']);assert lock==cfg['lock']
    with Pipe(exe,cwd=cwd) as execute:detail=execute(ask)
    raw=read(p)[index]
    circular='arc' in detail['steps'][0]['state']
    assert circular==(name.startswith(('curve_','workarc_')) or name.endswith('_arc') or name=='shift'),(name,circular)
    d=dict(run=name,set=ss,id=ident,idx=index,method=tag,arm=real['arm'],sensor=dict(grid,**optics),task=real['task'],
           overrides=ask.get('override',{}),kind='pcc' if circular else 'uj',world=w['geom'],n=w.get('n',-1),
           width=w.get('width',-1),source=str(p),hash=h,geometry=digest(g),version=cfg['version'],
           stream=raw['stream'],settings=raw['method'],summary=raw['summary'],initial=keyset(init))
    if w.get('kind'):d['kind0']=w['kind']
    if name=='shift':
        d['apertures']=[a['diameter'] for a in w['ports']]
        d['reverse']=w['reverse']
    for ix,r in enumerate(detail['steps'][:-1]):
        end=r['execution'][-1]
        assert 'stop' not in end and end['command']['q']==raw['steps'][ix+1]['state']['q']
    return generate_trace('%s_%s_%02d_%s'%(name,ident,index,tag),d,raw,detail)

