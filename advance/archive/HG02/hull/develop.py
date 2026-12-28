#!/usr/bin/python3
"""A balanced optical position sweep, written before any HG development sample."""
from worlds import *
from redo import corrected,EXE,newversion
from consume import install
from evaluate import details
from inference import checked
arms=('Hull','Even','Rim','Fixed')
def grid0():
    out={}
    for name in arms:
        mode='Even' if name=='Fixed' else name
        for i,mag in enumerate((24.,27.,30.,33.)):
            for j,angle in enumerate((0.,22.5)):
                out[name+'_%02d'%(2*i+j)]=setup(mode,ring=mag,phase=angle,center=name!='Fixed')
    return out
def locked():
    verify_lock('hull-core')
    corrected()
    assert 'independent support rechecks' in Path('logs/hull-redo.txt').read_text()
    fixed('hull/dev.json',encode(grid0())+b'\n')
    locks('hull-dev-plan',['manifests/hull-core.lock','docs/凸入口控制与对照.md',
              'hull/dev.json','hull/develop.py','hull/evaluate.py','hull/consume.py','analysis/curve_hull_recheck/support_check.csv',
              'analysis/curve_hull_recheck/summary.lock.json','manifests/scenes-curve_hull_recheck.lock'])
    print(stamp(),'committed HG development',digest('manifests/hull-dev-plan.lock'))
def rank(name,labels):
    folder=Path('analysis')/name
    st=checked(name)
    choices=read('data/'+name+'/run.json')['methods']
    full=list(get_csv(folder/'aperture.csv.gz'))
    actual={r['tag'] for r in full};assert actual==set(choices)
    selected={};kept={};rows=[]
    for c in labels:
        block=[]
        for key in sorted(choices):
            if not key.startswith(c+'_'):continue
            a=[x for x in full if x['tag']==key and x['kind']=='convex']
            assert len(a)==144 and len({(x['id'],x['idx']) for x in a})==144
            d=choices[key]
            def total(k):return sum(int(x[k]) for x in a)
            s,r=total('success'),total('risk')
            row=dict(tag=key,arm=c,n=len(a),success=s,risk=r,positive=total('positive'),score=s-2*r,
                     phase=d['phase'],ring=d['ring'],center=int(d['center']),winner=0)
            block.append(row)
        assert len(block)==8
        best=min(block,key=lambda x:(-x['score'],x['risk'],x['tag']))
        best['winner']=1;kept[c]=best['tag'];selected[c]=choices[best['tag']]
        rows.extend(block)
    assert len(rows)==len(actual) and sum(9*row['n']//6 for row in rows)==st['n']
    save_csv(folder/'choices.csv',rows)
    fixed(folder/'selected.json',encode(dict(winner=kept,methods=selected))+b'\n')
    return kept
def main(j):
    locked()
    verify_lock('hull-dev-plan');install()
    stage='dev';name='curve_hull_'+stage
    if not Path('manifests/scenes-'+name+'.lock').exists():worlds(stage)
    perform('hull_dev','hull_dev',grid0(),j,release=newversion,exe=EXE)
    details(name)
    chosen=rank(name,arms)
    locks('hull-dev',['manifests/hull-dev-plan.lock','manifests/scenes-curve_hull_dev.lock',
            'config/curve_hull_dev.json']+['analysis/'+name+'/'+d for d in ('summary.lock.json','choices.csv','selected.json','aperture.csv.gz')])
    print('PASS',stamp(),chosen,digest('manifests/hull-dev.lock'),flush=True)
if __name__=='__main__':
    os.chdir(root);main(int(sys.argv[1]))

