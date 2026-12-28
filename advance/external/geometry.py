#!/usr/bin/python3
"""Fresh geometries and independent entrance, decision-blind and shape checks."""
from pathlib import Path
import sys,numpy as np,os
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/p) for p in ('curve','scripts','audit')]
from base import *
LABEL='XFR01';NAME='curve_external';RELEASE='DSP01';EXE='dispatch/steer'
SPLITS={'sample':(2180000,8),'test':(2200000,160),'reserve':(2220000,160)}
FAM=('blindslot','blindrod')
def config(split):
    a,n=SPLITS[split]
    return dict(version=LABEL,generator='external/generator',design=[dict(type=t,start=a+10000*j,size=n) for j,t in enumerate(FAM)])
def window(w):
    a=w['aperture']
    return np.array(a['center'])[::2],np.array([a['x'],a['z']])[:,::2],np.array([a['width'],a['long']])/2
def audit_gate(g,k):
    w=g['scenes'][k];q=w['geom'];a=w['aperture'];m,r,h=window(w)
    assert w['entrance']==a['width'] and 90<=a['long']<=124
    assert np.linalg.norm(m-g['initial'])<1.e-9 and np.linalg.norm(r@r.T-np.eye(2))<1.e-9
    y=a['center'][1];t=a['thickness']
    assert 6.1-1.e-8<=y-t/2<=8.9+1.e-8 and 2<=t<=4
    assert min(h)-np.linalg.norm(m)>np.hypot(1.10,.825)*(y+t/2)
    # Check actual open width and side walls, including the row convention for box axes.
    for j,o in enumerate(q[5:9]):
        assert o['tag']=='entry' and o['h'][1]==t/2
        axis=j%2
        b=np.array(o['r'])[2*axis,::2]
        assert np.allclose(b,r[axis]) and o['c'][1]==y
        d=(np.array(o['c'])[::2]-m)@b
        assert d*(j-1.5)>0 and abs(abs(d)-o['h'][axis*2]-h[axis])<1.e-8
def examine(g,axial,guard):
    q=g['scenes'];a=g['cert'];rod=g['type']=='blindrod'
    assert a['ok'] and a['attempts']==1+a['mechanical']+a['geometry'] and len(q)==10
    assert [(w['entrance'],w['n'],w['width']) for w in q]==[(h,n,d) for h in [66,78] for n in [2,5] for d in [70,82]]+[(0,2,70),(-1,2,70)]
    for i in range(4):
        assert q[i]['geom'][9:]==q[i+4]['geom'][9:] and q[i]['distal']==q[i+4]['distal']
    for i in (0,1,4,5):assert q[i+2]['geom'][:len(q[i]['geom'])]==q[i]['geom']
    for i in (0,2,4,6):
        for u,v in zip(q[i]['distal'],q[i+1]['distal']):
            assert all(u[k]==v[k] for k in u if k!='width')
    assert q[8]['geom'][5:]==q[9]['geom'][6:]==q[0]['geom'][9:]
    p=q[9]['geom'][5];assert p['radius']==.75 and p['tag']=='pin'
    m=np.array(g['initial']);off=np.linalg.norm(m)
    assert 8-1.e-8<=off<=12+1.e-8 and np.linalg.norm(m-33.75*m/off-np.array(p['c'])[::2])<1.e-8
    assert 50<=g['start']<=78 and 204<=g['span']<=244 and .21-1.e-8<=np.linalg.norm(g['direction'])<=.29+1.e-8
    vec=axial(dict(worlds=[dict(geom=w['geom']) for w in q]))
    for i in range(4):assert vec[i+4]['changed'][i]==0
    assert vec[8]['changed'][0]==vec[9]['changed'][8]==0
    path,=g['witnesses']
    assert path[-1]['tip'][1]>=310 and len(path)<=26
    for i,(w,v) in enumerate(zip(q,vec)):
        if i<8:audit_gate(g,i)
        assert v['valid']>0 and w['path']==0
        j0=9 if i<8 else (5 if i==8 else 6)
        assert len(w['geom'])==j0+w['n']*(2 if rod else 4)
        for j,(d,y) in enumerate(zip(w['distal'],(159,282,118,200,241))):
            assert abs(d['center'][1]-y)<=4. and d['width']==w['width']
            s=j0+j*(2 if rod else 4)
            t=w['geom'][s];u=w['geom'][s+(1 if rod else 2)]
            width=np.linalg.norm(np.array(t['c'])-u['c'])-2*(t['radius'] if rod else t['h'][0])
            assert abs(width-w['width'])<1.e-8
        result=guard(dict(geom=w['geom'],items=[dict(path=path)]))[0]
        assert result['unproved']==0 and result['lower_mm']>0 and result['steps']==len(path)-1
        assert w['support']['ok'] and w['support']['lower']>.2
        yield dict(family=g['type'],seed=g['seed'],idx=i,kind=w['kind'],gate=w['entrance'],n=w['n'],width=w['width'],
            geom_sha=sha(encode(w['geom'])),trials=a['attempts'],mech_rej=a['mechanical'],geom_rej=a['geometry'],
            support_mm=w['support']['lower'],lower=result['lower_mm'],axial=v['gap'],blocked=int(v['gap']<=0),
            valid=v['valid'],deep=v['deep'],offset=off,turn=np.linalg.norm(g['direction']),start=g['start'],span=g['span'],
            frames=len(path),bend_deg=max(x['max_deg'] for x in path),spool=max(x['peak_mm'] for x in path),y=path[-1]['tip'][1])
def geometry(split):
    pilot=split=='sample';opts=config(split)
    name=NAME+('_sample' if pilot else '')
    ids={j['seed'] for j in expand(opts)}
    if not pilot:
        scenes(name,opts);integrity(name)
        locks('scenes-'+name,['data/scenes/'+name+'/'+k for k in ('spec.json','worlds.json')])
    for p in Path('data/scenes').glob('*/worlds.json'):
        if p.parent.name!=name:assert all(int(t['id'].rsplit('_',1)[1]) not in ids for t in read(p)),p
    out=[]
    tag=[digest(p) for p in ('external/generator','external/geometry.py','audit/entry','config/arm.json','audit/arc_guard')]
    with Pipe(opts['generator']) as gen,Pipe('audit/entry') as axial,Pipe('audit/arc_guard') as guard:
        for i,j in enumerate(expand(opts)):
            identity=j['type']+'_'+str(j['seed'])
            path=fpath(name,identity) if not pilot else Path('data/external_sample',identity+'.json.gz')
            g=gen(j)
            if pilot:
                assert gen(j)==g
                dump(path,g)
            else:assert read(path)==g
            stamp0=sha(encode([tag,digest(path)]))
            dest=Path('review/external_geometry')/(identity+'.json')
            if not pilot and dest.is_file():
                d=read(dest)
                assert d['key']==stamp0 and d['sha']==sha(encode(d['rows']))
                rows=d['rows']
            else:
                rows=list(examine(g,axial,guard))
                dump(dest,dict(key=stamp0,rows=rows,sha=sha(encode(rows))))
            out.extend(rows)
            if pilot or i%20==19:
                print(stamp(),name,identity,g['cert']['attempts'],'attempts',sum(int(r['blocked']) for r in rows[:8]),'blocks',flush=True)
    assert len({x['geom_sha'] for x in out})==len(out)==len(ids)*10
    if not pilot:
        samples={r['geom_sha'] for r in get_csv('analysis/curve_geometry/'+NAME+'_sample.csv')}
        assert not samples.intersection(x['geom_sha'] for x in out)
    save_csv('analysis/curve_geometry/'+name+'.csv',({k:r[k] for k in sorted(r)} for r in out))
    print('PASS',stamp(),name,len(out),'worlds and witnesses',min(r['support_mm'] for r in out),
          min(r['lower'] for r in out),max(r['trials'] for r in out),'max attempts',flush=True)
if __name__=='__main__':
    os.chdir(root);geometry('sample')

