#!/usr/bin/python3
"""Read strictly frozen DSP01 profiles. Check paired chronology and geometry offline."""
from geometry import *
from paired_build import without_time
from replays import subset
CHOICES=['D1','First','Half']
REAR=['Local','TBS','Contour','VisualWork']
def laws(choice):
    assert choice in CHOICES
    dsp=read('archive/DSP01/dispatch/design.json')['branches'][choice]['laws']
    trn=read('archive/TRN01/transit/design.json')['branches']['D1']['laws']
    src=read('analysis/curve_val/selection.json')['methods']
    options={t:dsp[t] for t in CHOICES+REAR}
    options.update({t:src[t] for t in ('R2','Dual')})
    for t in ('FixedTry','DropTry'):
        options[t]=dict(trn[t],stop_when='fixed',max_scans=8,fraction=0.)
        assert dict(options['D1'],center=False,**{'try':True},**({'mask_peek':True} if t=='DropTry' else {}))==options[t]
    for t in REAR:
        z=options[t]
        assert dict(z,controller=options[choice]['controller'])==options[choice]
    assert len(set(map(encode,options.values())))==11
    return options
def tests(sel):return [(sel,t) for t in REAR+['Dual']+(['D1'] if sel!='D1' else [])]+[('FixedTry','DropTry')]
def move(f):return [a['command'] for a in f.get('execution',[])]
def same(x,y,n):
    a=x['steps'];b=y['steps']
    assert n<=min(len(a),len(b))
    for f,h in zip(a[:n],b[:n]):
        assert move(f)==move(h) and all(f[k]==h[k] for k in ('state','points','observation','new','seen'))
def physical(w,d):
    # Radius of a disk centered at d, from the actual shapes in the entry slab.
    # Confirm that walls and every distal obstacle are outside every candidate
    # rectangle-limited disk. A ball about the midpoint contains the test prism.
    if w['entrance']>0:
        c,r,h=window(w)
        z=h-np.abs(r@(d-c));return float(max(0,min(z)))
    if w['entrance']<0:
        o=w['geom'][5];return float(max(0.,np.linalg.norm(np.array(o['c'])[::2]-d)-o['radius']))
    return None
def separation(w):
    y=np.array([0.,21.,0.]);gap=1e6
    for o in w['geom']:
        a=np.array(o['c']);b=np.array(o['h'])
        if o['tag'] in ['entry','pin']:continue
        if o['radius']>0:
            v=b-a
            d=np.linalg.norm(a+v*np.clip(np.dot(y-a,v)/np.dot(v,v),0,1)-y)-o['radius']
        else:d=np.linalg.norm(np.maximum(0.,np.abs(np.array(o['r'])@(a-y))-b))
        gap=min(gap,d)
    return gap
def detail(o,w):
    validate(o)
    m=o['method'];r=o['summary'];fs=o['steps'];status=r['status'];risk=int(status in ('contact','uncertified'))
    obj='none'
    if risk:obj=w['geom'][fs[-1]['execution'][-1]['obj']]['tag']
    v=dict(status=status,hit=obj,success=r['success'],risk=risk,gain=(r['roi_after']-r['roi_init'])/r['roi_total'],
           q_motion=r['q_motion'],cables=r['sum_abs_spool'],feed=r['feed'],looks=r['looks'],y=r['y'],
           frames=len(fs),decision_ms=r['decision_ms'],fusion_ms=r['fusion_ms'],start=-1,scans=0,found=-1,used=-1,
           lower='',upper='',rho='',dx='',dz='',real='',false_claim=0,conflict=0,masked=0,missing=0,matched='')
    if m['method']!='Transit':return v
    prev=-1.e10
    for k,f in enumerate(fs):
        v['masked']+=int(bool(f.get('masked')))
        if 'plan' not in f:continue
        z=f['plan']['extra'];mode=z['phase']
        if mode=='steer':
            if v['start']<0:
                assert k==v['scans']+6 and f['state']['feed']==112.
                v['start']=k
        elif mode=='insert':
            assert v['used']>=0
        else:
            assert mode in ('scan','commit') and v['used']==-1 and f['state']['feed']==0.
            s=z['surplus'];u=z['dispatch'];assert prev<=s+1e-8 and z['found']==(s>1.e-6)
            prev=s
            if z['found'] and k>=6 and v['found']<0:v['found']=k
            assert u['first']==v['found']
            v['conflict']+=int(bool(u.get('conflict')))
            if z['found']:
                d=np.array(z['certified_d']);rho=30.02+.11*np.linalg.norm(d);real=physical(w,d)
                if w['entrance']>0:assert real>=rho+s-1.e-6
            due=k==8 or v['found']>=0 and (m['stop_when']=='first' or m['stop_when']=='bound' and s>=u.get('upper',1.e100)*.5)
            assert due==(mode=='commit')
            if not due:
                v['scans']+=1
            else:
                assert k==v['scans'] and z['gate_ok']==z['found']
                v.update(used=int(z['found']),lower=s,upper=u.get('upper',''))
                if z['found']:
                    assert z['axis']==z['certified_d'] and abs(z['rho']-rho)<1.e-8
                    v.update(rho=rho,dx=d[0],dz=d[1])
                    if real is not None:
                        v.update(real=real-rho,false_claim=int(real+1.e-7<rho))
                elif not m.get('try'):
                    assert status=='stuck' and z['stop']=='missing_support'
                    v['missing']=1
    if w['entrance']>=0:assert not v['conflict'] and not v['false_claim']
    if m.get('mask_peek'):
        assert v['masked']==sum(bool(a.get('plan',{}).get('extra',{}).get('peek')) for a in fs[:-1])
    else:assert not v['masked']
    return v
def inspect(out,choice,w):
    assert len({o['stream'] for o in out.values()})==1
    # Even the longest verified rectangular disk (39 mm) at the outermost
    # possible offset (14 mm) is inside this ball about (0,21,0).
    gap=separation(w)
    assert gap>np.hypot(39+14,15)
    v={t:detail(o,w) for t,o in out.items()}
    for t in CHOICES:
        same(out['D1'],out[t],min(v[t]['scans'],v['D1']['scans']))
    assert v['First']['scans']<=v['Half']['scans']<=v['D1']['scans']
    for t in REAR:
        assert v[t]['start']==v[choice]['start'] and v[t]['scans']==v[choice]['scans']
        k=v[t]['start'];same(out[choice],out[t],k if k>=0 else len(out[choice]['steps']))
    equal=int([move(f) for f in out['FixedTry']['steps'][:8]]==[move(f) for f in out['DropTry']['steps'][:8]])
    for t in ('DropTry','FixedTry'):v[t]['matched']=equal
    for t in v:v[t]['other_gap']=gap
    return v
def stripped(o):
    a=without_time(o);del a['method']
    for f in a['steps']:(f.get('plan',{}).get('extra') or {}).pop('dispatch',None)
    return a
def pilot():
    records=[];pairs=ids=matched=0
    for v in ('DSP01','TRN01','WAC01'):verify(v)
    profiles={k:laws(k) for k in CHOICES};base=read('archive/TRN01/transit/design.json')['branches']['D1']['laws']
    with Pipe(EXE) as engine,Pipe('transit/steer') as prev,Pipe('workarc/sim') as original:
        def get(w,l,sim=engine,**kw):
            law=dict(l);options=law.pop('options',{})
            q=request(w,law,54419,**options,**kw)
            index=sha(encode([q]+[digest(f) for f in [sim.exe,'config/arm.json','baseline/config/p0.json','baseline/config/comparison.json']]))
            dest=Path('review/external_sample',index+'.json.gz')
            if dest.exists():
                s=read(dest);assert s['id']==index and sha(encode(s['data']))==s['sha'];val=s['data']
            else:
                val=sim(q);dump(dest,dict(id=index,data=val,sha=sha(encode(val))))
            validate(val);return val
        for family in FAM:
            for i in range(10):
                a=SPLITS['sample'][0]+10000*FAM.index(family)+i%8;key=family+'_'+str(a)
                scenes0=read('data/external_sample/'+key+'.json.gz')['scenes'];w=scenes0[i]
                k=CHOICES[i%3];opt=profiles[k];out={t:get(w,u) for t,u in opt.items()}
                for t,z in inspect(out,k,w).items():records.append(dict(id=key,idx=i,choice=k,tag=t,**z))
                for t in ['D1','FixedTry','DropTry']:
                    assert stripped(out[t])==stripped(get(w,base[t],prev)),(key,i,t)
                    ids+=1
                for t in ('Dual','R2'):
                    assert without_time(out[t])==without_time(get(w,opt[t],original)),(key,i,t)
                    ids+=1
                for t in ('Half','DropTry'):
                    subset(out[t],get(w,opt[t],full=True));matched+=1
                if i==0:
                    for t,u in opt.items():
                        x=[get(scenes0[j],u,one=True,full=True)['steps'][0] for j in [0,4,8,9]]
                        assert all(f['range']==x[0]['range'] and without_time(f['plan'])==without_time(x[0]['plan']) for f in x)
                        pairs+=1
                print(stamp(),key,i,len(records),pairs,ids,matched,flush=True)
    assert len(records)==220 and ids==100 and pairs==22 and matched==40
    save_csv('analysis/external_sample/check.csv',records)
    print('PASS',stamp(),len(records),'pilot traces',ids,'matches to prior controllers',pairs,'blind quartets',matched,'full vs compact',flush=True)
if __name__=='__main__':os.chdir(root);pilot()

