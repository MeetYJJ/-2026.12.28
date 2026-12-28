#!/usr/bin/python3
"""Independent checks for both CLR01 geometric transfers."""
from pathlib import Path
import sys,os
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/q) for q in ['curve','scripts']]
from check_geometry import *
def design_slots(smoke=False,shift=0):
    return [dict(type=k,start=(1670000+1000*i if smoke else 1700000+10000*i)+shift,
                 size=12 if smoke else 200,counts=[2,6],widths=[66,72,84]) for i,k in enumerate(['slot','rail'])]
def validate(g):
    assert len(g['scenes'])==6
    kind=g['type'];key=4 if kind=='slot' else 2
    for width in range(3):
        short,long=[g['scenes'][width+d] for d in [0,3]]
        for w,n in [(short,2),(long,6)]:
            assert w['n']==n and len(w['gates'])==n and w['width']==[66,72,84][width]
            assert len({s['index'] for s in w['gates']})==n and len(w['geom'])==5+n*key
            for j,p in enumerate(w['gates']):
                x=np.array(p['x']);y=p['normal'];z=np.array(p['along'])
                assert np.max(np.abs(np.cross(x,y)-z))<1.e-12
                assert np.max(np.abs(np.array([x,y,z])@np.array([x,y,z]).T-np.eye(3)))<1.e-12
                assert p['gap']==w['width'] and p['gap']<p['length']
                parts=w['geom'][5+key*j:5+key*(j+1)]
                if kind=='slot':
                    a,u,b,v=parts
                    other=z@(np.array(v['c'])-u['c'])-u['h'][2]-v['h'][2]
                    assert abs(other-p['length'])<1.e-9
                    for element in parts:
                        assert abs(element['h'][1]*2-p['thickness'])<1.e-10
                        assert np.max(np.abs(np.asarray(element['r'])-[x,y,z]))<1.e-12
                    delta=np.array(b['c'])-a['c']
                    diam=x@delta-a['h'][0]-b['h'][0]
                else:
                    a,b=parts
                    for rail in (a,b):
                        assert np.max(np.abs(np.array(rail['h'])-rail['c']-z*p['length']))<1.e-9
                    assert abs(a['radius']-p['radius'])<1.e-12
                    delta=np.array(b['c'])-a['c']
                    diam=x@delta-a['radius']-b['radius']
                assert abs(diam-p['gap'])<1.e-9
        assert long['geom'][:len(short['geom'])]==short['geom']
    assert len({v['index'] for v in long['gates']})==6
def check_slots(name):
    smoke=name=='area_sample';rows=[]
    entries=design_slots(True) if smoke else read('data/scenes/'+name+'/spec.json')['design']
    with Pipe('area/generator') as gen,Pipe('audit/entry') as axial:
        for i,j in enumerate(expand(dict(design=entries))):
            g=gen(j)
            if smoke:
                assert gen(j)==g
                dump(Path('data/area_sample')/(j['type']+'_'+str(j['seed'])+'.json.gz'),g)
            else:assert read(fpath(name,j['type']+'_'+str(j['seed'])))==g
            validate(g)
            v=axial(dict(worlds=[dict(geom=w['geom']) for w in g['scenes']]))
            rows.extend(check_one(g,v))
            if smoke or (i+1)%40==0:
                print(stamp(),name,j['type'],g['seed'],g['cert']['attempts'],'attempts',sum(t['gap']<=0 for t in v),'blocks',flush=True)
    assert len({x['geom_sha'] for x in rows})==len(rows)
    for family in ('slot','rail'):
        part=[x for x in rows if x['family']==family]
        print(stamp(),family,len(part),'mean/worst attempts',np.mean([x['trials'] for x in part]),max(x['trials'] for x in part),
              'axial blocks',sum(t['blocked'] for t in part),'low',min(t['support_mm'] for t in part),'min y',min(t['y'] for t in part))
    save_csv('analysis/curve_geometry/'+name+'.csv',rows)
    print('PASS',stamp(),name,len(rows),'witnesses, regenerated',flush=True)
if __name__=='__main__':
    os.chdir(root)
    check_slots('area_sample')

