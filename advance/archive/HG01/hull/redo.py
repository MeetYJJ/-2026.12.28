#!/usr/bin/python3
"""Independent replacement pilot. HG00 has an invalid Rim control."""
from worlds import *
import controls
EXE='hull/solid'
newversion='HG01'
def corrected():
    assert Path('hull/fixed/choice.hpp').read_text()==Path('hull/choice.hpp').read_text().replace('"support.hpp"','"../support.hpp"').replace('if(mode=="Rim"){\n','if(mode=="Rim"){\n                a.score=0.;\n')
    assert digest('hull/fixed/sim.cpp')==digest('hull/sim.cpp')
    verify_lock('hull-pilot-code')
    verify_lock('hull-plan')
def collect_files():
    f=['hull/'+p for p in 'fixed/sim.cpp fixed/choice.hpp solid support.hpp current.mk worlds.py controls.py redo.py check.py pilot.py'.split()]
    f+=['config/arm.json','baseline/config/p0.json','baseline/config/comparison.json','curve/base.py','scripts/batch.py',
           'scripts/common.py','scripts/metrics.py','scripts/inference.py','audit/entry','audit/arc_guard','audit/depth.py',
           'docs/凸入口的连续弧主动探视.md','docs/凸入口试算勘误.md','manifests/hull-plan.lock',
           'analysis/curve_fits/selected.json','analysis/curve_methods/selected.json','analysis/curve_peeks/selected.json']
    f+=[str(p) for path in ['archive/CUR01/curve/overlay','archive/F01/baseline'] for p in Path(path).glob('*.hpp')]
    return f
def redo(jobs):
    corrected()
    if not Path('manifests/hull-core.lock').exists():
        controls.sanity(EXE)
        files=collect_files()
        snapshot(newversion,files)
        locks('hull-core',files+['archive/HG01/code.lock'])
    verify_lock('hull-core')
    plans0['recheck']=(982040,8)
    if not Path('manifests/scenes-curve_hull_recheck.lock').exists():worlds('recheck')
    methods={t:setup(t) for t in ('Hull','Even','Rim')}
    methods.update(HullTry=setup(attempt=True),EvenTry=setup('Even',attempt=True),R2=bases()['R2'])
    perform('hull_recheck','hull_recheck',methods,jobs,release=newversion,exe=EXE)
    import check
    from pilot import details
    details('curve_hull_recheck')
    check.replay('curve_hull_recheck',2,'Hull Even Rim')
if __name__=='__main__':
    os.chdir(root);redo(1)

