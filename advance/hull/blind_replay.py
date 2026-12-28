#!/usr/bin/python3
"""Repeat both aperture failures and recheck first returns without writing to the released results."""
import blind_proof as p
import blind_scalar as scalar
import veto_trial as vt
import os,tempfile
from pathlib import Path
from blind_proof import digest,read,verify_lock,root,stamp,Pipe,without_time

def main():
    os.chdir(root)
    for k in ['hull-blind-plan','hull-blind','hull-grid','hull-blind-runtime','hull-veto-plan','hull-veto-trial']:verify_lock(k)
    Path('review').mkdir(exist_ok=True)
    dest=Path(tempfile.mkdtemp(dir='review',prefix='blind.'))
    print(stamp(),'output',dest,flush=True)
    # Confirm the grid search with a fresh long double enumeration. Never change a lock.
    def same(file,payload):
        assert Path(file).read_bytes()==payload,file
    scalar.fixed=same
    def check_lock(key,items):
        verify_lock(key)
        manifest=(Path('manifests')/(key+'.lock')).read_text()
        assert sorted(str(x) for x in items)==sorted(line.split('  ',1)[1] for line in manifest.splitlines())
    scalar.locks=check_lock
    scalar.scalar()
    # Recompute the witnesses and every closed loop. Ignore wall times only.
    spec=read(p.data/'spec.json')
    with Pipe(p.PROG) as sim, Pipe('audit/arc_guard') as guard:
        for j,world in enumerate(spec['scenes']):
            z=guard(dict(geom=world['geom'],items=[dict(path=world['route'])]))[0]
            assert without_time(z)==without_time(world['witness_guard']) and z['lower_mm']>0. and not z['unproved']
            for k in p.controls():
                src=read(p.entry(p.data,j,k))
                repl=sim(dict(p.make(k,world),full=True))
                assert without_time(src)==without_time(repl),(j,k)
            print('PASS',stamp(),'all methods',j,len(p.controls()),flush=True)
    origin=p.out
    p.out=dest/'truth';p.out.mkdir()
    p.verify_all()
    assert read(p.out/'proof.json')==read(origin/'proof.json')
    for k in read(origin/'proof.json')['outputs']:assert digest(p.out/(k+'.csv'))==digest(origin/(k+'.csv'))
    # Recompute all 72 consistency checks. Redirect the three output artifacts.
    save,dump=vt.save_csv,vt.dump
    def target(x):return dest/Path(x).name
    vt.save_csv=lambda file,x:save(target(file),x)
    vt.dump=lambda file,x:dump(target(file),x)
    vt.example('hull/mock')
    for name in ['contradictions.csv.gz','summary_veto.csv']:
        assert digest(dest/name)==digest('analysis/veto_pilot/'+name)
    assert without_time(read(dest/'pin.json.gz'))==without_time(read('analysis/veto_pilot/pin.json.gz'))
    print('PASS',stamp(),dest,'65 blind trajectories, 5 witnesses and 72 veto checks reproduced',flush=True)
if __name__=='__main__':main()

