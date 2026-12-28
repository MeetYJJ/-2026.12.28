#!/usr/bin/python3
"""Check dimensions, lateral closure and witness before policy use."""
import math
from design_sil import *
sys.path.append(str(root/'area'))
from geometry import validate as check_cut
def check_new(g):
    assert len(g['scenes'])==9
    isrod=g['type']=='barred'
    sizes=[1,4,8];widths=[66,74,86]
    for offset in range(3):
        prev=[]
        for n,w in zip(sizes,g['scenes'][offset::3]):
            parts=w['geom']
            width=widths[offset]
            pieces=6 if isrod else 4
            assert len(parts)==5+n*pieces and len(w['gates'])==n==w['n'] and w['width']==width
            assert parts[:len(prev)]==prev
            prev=parts
            assert w['gates'][0]['index']==0 and len({p['index'] for p in w['gates']})==n
            assert 37<=w['gates'][0]['center'][1]<=68
            for j,p in enumerate(w['gates']):
                x,y,z,c=[np.array(p[k]) for k in ('x','normal','along','center')]
                assert np.max(abs(np.cross(x,y)-z))<1.e-10 and np.array_equal(y,[0.,1.,0.])
                assert abs(np.linalg.norm(x)-1.)<1.e-12 and np.linalg.norm(c[[0,2]])+math.sqrt(2)*159.<400.
                gap=p['gap'];half=p['length']*.5
                assert gap==width and gap<2*half
                block=parts[5+j*pieces:5+(j+1)*pieces]
                for sign,a in zip([-1.,1.],[block[:pieces//2],block[pieces//2:]]):
                    if isrod:
                        rod=a[0]
                        mid=c+sign*x*(gap/2.+p['radius'])
                        assert rod['radius']==p['radius']
                        for name,d in [('c',-1.),('h',1.)]:
                            assert np.max(abs(rod[name]-mid-d*half*z))<1.e-10
                    for b,d,u,i in [(a[-2],x,gap/2.+p.get('radius',0.),0),(a[-1],z,half,2)]:
                        assert np.max(abs(np.asarray(b['r'])-[x,y,z]))<1.e-11
                        t=(b['c']-c)@d*sign
                        assert abs(t-b['h'][i]-u)<1.e-10 and abs(t+b['h'][i]-400.)<1.e-10
                        assert b['h'][2-i]==400 and b['h'][1]*2==p['thickness']
def inspect_geometry(k):
    v=design_sil(k)
    debug=k in ('debug','original')
    name='curve_sil_'+k
    if not debug:
        scenes(name,v);integrity(name)
        locks('scenes-'+name,['data/scenes/'+name+'/'+t for t in ('worlds.json','spec.json')])
    seen=[]
    executable=v['generator'] if debug and k=='debug' else Path('archive')/v['version']/v['generator']
    mark=time.monotonic()
    with Pipe(executable) as gen,Pipe('audit/arc_guard') as proof,Pipe('audit/entry') as axial:
        for i,job in enumerate(expand(v)):
            key=job['type']+'_'+str(job['seed']);g=gen(job)
            if debug:
                assert gen(job)==g
                dump('data/sil_sample/'+key+'.json.gz',g)
            else:assert read(fpath(name,key))==g
            if job['type'] in ('slot','rail'):check_cut(g)
            if job['type'] in ('barred','frame'):check_new(g)
            path0=g['witness']
            assert path0[-1]['tip'][1]>=310 and len(path0)<=26
            init=axial(dict(worlds=[dict(geom=w['geom']) for w in g['scenes']]))
            assert len(init)==len(g['scenes'])==len(job['widths'])*len(job['counts'])
            for j,(w,z) in enumerate(zip(g['scenes'],init)):
                assert w['support']['ok'] and w['support']['lower']>.2 and z['valid']>0
                alt=proof(dict(geom=w['geom'],items=[dict(path=path0)]))[0]
                assert alt['unproved']==0 and alt['lower_mm']>0
                seen.append(dict(family=g['type'],id=key,seed=g['seed'],idx=j,n=w['n'],width=w['width'],
                    geom_sha=sha(encode(w['geom'])),trials=g['cert']['attempts'],geom_rej=g['cert']['geometry'],
                    mech_rej=g['cert']['mechanical'],support_mm=w['support']['lower'],verified_mm=alt['lower_mm'],
                    y=path0[-1]['tip'][1],frames=len(path0),axial=z['gap'],blocked=int(z['gap']<=0),valid=z['valid']))
            if time.monotonic()-mark>50:
                print(stamp(),k,key,len(seen),'verified scenes',flush=True);mark=time.monotonic()
    assert len({d['geom_sha'] for d in seen})==len(seen)
    if not debug:
        for file in ('curve_sil_original','curve_sil_debug','area_sample'):
            used={x['geom_sha'] for x in get_csv('analysis/curve_geometry/'+file+'.csv')}
            assert not used.intersection(v['geom_sha'] for v in seen)
    save_csv('analysis/curve_geometry/'+name+'.csv',seen)
    print('PASS',stamp(),name,len(seen),'unique geometries, dual witness checks, max attempts',
          max(r['trials'] for r in seen),'minimum margin',min(r['support_mm'] for r in seen),flush=True)
if __name__=='__main__':
    verify_lock('sil-plan')
    for k in ['original','debug']:inspect_geometry(k)

