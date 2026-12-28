#!/usr/bin/python3
"""Fixed comparison of within-passage changes in aperture."""
from check import *
from inference import checked
import summarize
code='SHF01'
def inputs():
    world=dict(version=code,generator='shift/generator',design=design_shift(952000,320))
    stage=experiment(laws(),vers=code,split='shift',program='shift/sim',stream=63123)
    return dict(worlds={'shift':world},batches={'shift':stage})
def lock():
    for name in ('shift-plan','look','bendaway'):verify_lock(name)
    assert all('PASS' in Path('logs/shift-'+k+'.txt').read_text().splitlines()[-1] for k in ('geometry','check'))
    files=[r.split('  ',1)[1] for r in Path('archive/CUR03/code.lock').read_text().splitlines()]
    verify('CUR03')
    assert all(digest(k)==digest('archive/CUR03/'+k) for k in files)
    files+=[str(p) for p in sorted(Path('shift').glob('*')) if p.is_file() and not p.name.startswith('.')]
    files+=['docs/同一路径内收缩次序的独立试验.md','manifests/shift-plan.lock','config/shift.json',
           'audit/arc_guard','audit/arc_guard.cpp','audit/prove_arcs.py','analysis/curve_look_tune/selected.json',
           'analysis/curve_methods/selected.json','analysis/curve_peeks/selected.json','analysis/curve_fits/selected.json']
    fixed('config/shift.json',encode(inputs())+b'\n')
    snapshot(code,files)
    locks('shift',files+['archive/'+code+'/code.lock'])
    print('PASS',stamp(),code,len(files),'sources, settings, executables and frozen tests',flush=True)
def prepared():
    verify_lock('shift')
    cfg=read('config/shift.json')
    assert cfg==inputs()
    return cfg
def prepare():
    cfg=prepared()
    scenes('shift',cfg['worlds']['shift'])
    integrity('shift')
    collisions=set()
    for p in sorted(Path('data/shift_smoke').glob('*.json.gz')):collisions.update(inspect(read(p)))
    assert len(collisions)==64
    overview=[];jobs=keys('shift')
    with Pipe('audit/entry') as straight:
        for row in jobs:
            v=family('shift',row['id'])
            assert not (inspect(v)&collisions)
            z=straight(dict(worlds=[dict(geom=w['geom']) for w in v['scenes']]))
            for i,w in enumerate(v['scenes']):
                cols=dict(id=row['id'],idx=i,seed=v['seed'],n=w['n'],width=w['width'],phase=summarize.phase(i),
                          trials=v['cert']['attempts'],mech=v['cert']['mechanical'],geometry=v['cert']['geometry'],
                          lower=w['support']['lower'],axial=z[i]['gap'],blocked=int(z[i]['gap']<=0),valid=z[i]['valid'],
                          y=v['witness'][-1]['tip'][1],sha=row['geometry'][i])
                overview.append(cols)
    assert len(overview)==2560
    table='analysis/shift_geometry.csv'
    save_csv(table,overview)
    locks('shift-inputs',['manifests/shift.lock','data/scenes/shift/worlds.json','data/scenes/shift/spec.json',table])
    print('PASS',stamp(),len(jobs),'mothers',len(overview),'cross-checked geometries',sum(x['blocked'] for x in overview),'straight blocks',flush=True)
def conduct(workers):
    verify_lock('shift-inputs')
    cfg=prepared()['batches']['shift']
    run('shift',cfg,min(5,workers))
    process('shift',min(3,workers))
    assert checked('shift')['n']==13*2560
    print('PASS',stamp(),'complete frozen run',flush=True)
def report():
    verify_lock('shift-inputs');prepared()
    summarize.paired()
    summarize.account()
if __name__=='__main__':
    os.chdir(root)
    m=sys.argv[1]
    if m=='run':conduct(int(sys.argv[2]))
    else:{'lock':lock,'prepare':prepare,'stats':report}[m]()

