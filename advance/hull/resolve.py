#!/usr/bin/python3
"""HG02. Forward only from committed HG01 development to selection, test, censor.
Prespecification, finite budget diagnostics and publication links are separate."""
from worlds import *
from redo import corrected,collect_files
from consume import install
import controls,check,evaluate
from paired_build import without_time
from inference import checked
from diagnose import gap
from veto_trial import compare
from collections import Counter
from math import ceil

NEXT='HG02'
SIM='hull/cycle'
FILTER='hull/filtered'
SUFFIX='curve_hull_'
STEPS=('Hull','Cycle','Even','Rim','Fixed')
EXTERNAL=('R2','R4','Q8','TBSc','Contour')

def verifystage():
    corrected()
    for k in ['hull-core','hull-dev-plan','hull-veto-plan','hull-veto-trial','hull-cycle-plan']:
        verify_lock(k)
    assert digest('hull/fixed/sim.cpp')==digest('hull/new/sim.cpp')
    assert Path('hull/veto/sim.cpp').read_text()==Path('hull/new/sim.cpp').read_text().replace(
            '"choice.hpp"','"filter.hpp"').replace('GateVision p(','Censor p(')
    assert 'PASS equality' in Path('logs/hull-spacing.txt').read_text()

def independent(history,left):
    # Dynamic program allocating the remaining split counts. For one
    # interval and k extra views the best spacing is ceil(len/(k+1)).
    angles=sorted(set(history));d={0:0}
    for a,b in zip(angles,angles[1:]+[angles[0]+24]):
        updated={}
        for n,old in d.items():
            for k in range(min(left-n,b-a-1)+1):
                updated[n+k]=min(updated.get(n+k,25),max(old,ceil((b-a)/(k+1))))
        d=updated
    return min(d.values())

def cyclecheck(o):
    history=[];gaps=[]
    for tick,row in enumerate(o['steps']):
        p=row.get('plan',{})
        if p.get('origin')!='entry_look':break
        assert p['chosen']>=0
        q=p['terms']
        left=8-tick-1
        history.append(q['sector'])
        best=independent(history,left)
        assert best==q['gap'] and q['remaining']==left
        assert abs(p['score']-(q['objective']-6481*best))<1.e-7
        assert -1.e-6<=q['objective']<=6480.00001 and 0<=q['sector']<24
        gaps.append(best)
    finished=len(history)==8
    if finished:assert gap(history)==gaps[-1]*15
    assert gaps==sorted(gaps) and (not gaps or gaps[0]==3)
    return dict(looks=len(history),first=history[0] if history else '',units=' '.join(map(str,gaps)),
                plan=' '.join(map(str,history)),best=gap(history),full=int(finished),ideal=int(finished and gap(history)==45))

def control_tests():
    verifystage()
    controls.sanity(SIM)
    # Use only the non-confirmatory HG01 recheck family. Trajectory identity
    # excludes timers, plus a check that the filter does not change pre-stop
    # observations, joint solutions, end states or sensor controls.
    name=SUFFIX+'recheck'
    cfg,items=check_all(name);baseline=0;matched=0;switches=0
    key='hull_982040'
    cases=family(name,key)['scenes']
    with Pipe(SIM) as cold,Pipe(FILTER) as aug:
        for item in items:
            if item['id']!=key:continue
            assert digest(item['file'])==item['hash']
            for i,o in enumerate(read(item['file'])):
                request=task_request(cfg,item['tag'],name,item,i,cases[i])
                y=cold(request)
                validate(y);assert without_time(o)==without_time(y)
                baseline+=1
        for i,w in enumerate(cases):
            for k in range(8):
                value=setup('Cycle',ring=[24.,27.,30.,33.][k//2],phase=22.5*(k%2))
                req=task_request(dict(methods={'T':value}),'T',name,dict(id=key),i,w)
                if k!=2:
                    # First-view only. Equality is required against a geometry
                    # with the entire invisible layer removed.
                    if i>2:continue
                    bare=dict(req,one=True,scene=dict(geom=cases[6]['geom']))
                    first=without_time(cold(dict(req,one=True)))['steps'][0]
                    b=without_time(cold(bare))['steps'][0]
                    for label in ('state','plan','observation','points'):
                        assert first[label]==b[label],label
                    assert first['plan']['terms']['gap']==3
                    switches+=1;continue
                a=cold(req);b=aug(req)
                assert without_time(a)==without_time(b)
                validate(a);cyclecheck(a)
                req['policy']['consistency']=True
                compare(a,aug(req))
                matched+=1
    assert (baseline,matched,switches)==(54,9,21)
    print('PASS',stamp(),'previous, cycle wrapper, hidden geometry',baseline,matched,switches,flush=True)

def trigger():
    verify_lock('hull-dev')
    name=SUFFIX+'dev'
    dev=Path('analysis')/name
    selected=read(dev/'selected.json')
    choices=selected['winner']
    same=choices['Hull'].split('_')[-1]
    points=list(get_csv(dev/'aperture.csv.gz'))
    table=[]
    for row in get_csv(dev/'choices.csv'):
        k=row['tag'];subset=[x for x in points if x['tag']==k and x['kind']=='convex']
        assert len(subset)==144
        g=[gap(list(map(int,x['sequence'].split()))) for x in subset]
        table.append(dict(**row,angles=sum(g),mean=sum(g)/len(g),uniform=g.count(45),
               unproven=sum(int(x['positive'])==0 and x['surplus']!='' for x in subset)))
    save_csv(dev/'coverage.csv',table)
    x,y=[next(r for r in table if r['tag']==k+'_'+same) for k in ('Hull','Even')]
    condition=x['unproven']>0 and x['angles']>y['angles']
    spec=dict(armed=condition,reference=x,comparison=y,methods=selected['methods'])
    fixed(dev/'trigger.json',encode(spec)+b'\n')
    print('HG02 activation',stamp(),condition,x['tag'],x['unproven'],x['mean'],y['mean'],flush=True)
    return spec

def assemble(spec):
    picks=spec['methods']
    origin=picks['Hull']
    methods={k:dict(origin,picker=k) for k in STEPS[:-1]}
    methods['Fixed']=picks['Fixed']
    alias={}
    for k in ['Even','Rim']:
        if picks[k]!=methods[k]:
            methods[k+'Opt']=picks[k]
            alias[k+'Opt']=k+'Opt'
            assert picks[k]['center'] and picks[k]['scans']==8
        else:alias[k+'Opt']=k
    top=copy.deepcopy(methods)
    for k in STEPS:top[k+'Try']=dict(methods[k],**{'try':True})
    top.update(Drop=dict(top['Fixed'],mask_peek=True),
               DropTry=dict(top['FixedTry'],mask_peek=True),
               NoLook=dict(top['HullTry'],scans=0))
    base=bases()
    for k in EXTERNAL:top[k]=base[k]
    assert len(top)==18+sum(a==b for a,b in alias.items())
    assert top['Hull']==origin
    return dict(val=methods,test=top,alias=alias,new=spec['armed'])

def files():
    out=collect_files()+['hull/'+k for k in (
      'new/sim.cpp new/choice.hpp new/spacing.hpp veto/sim.cpp veto/filter.hpp veto.mk next.mk '
      'cycle filtered circlecheck.cpp circlecheck resolve.py evaluate.py consume.py develop.py veto_trial.py '
      'diagnose.py measure.cpp measure inspect.mk').split()]
    out+=['manifests/'+s+'.lock' for s in ['hull-core','hull-dev-plan','hull-veto-plan','hull-veto-trial','hull-cycle-plan','hull-dev']]
    out+=['docs/'+s+'.md' for s in ['凸入口控制与对照','凸性假设的观测自检','探视方位缺口的剩余帧约束']]
    out+=['analysis/curve_hull_dev/'+s for s in ['coverage.csv','trigger.json','selected.json','choices.csv','summary.lock.json']]
    out+=['hull/resolved.json','scripts/paired_build.py','audit/prove_arcs.py']
    return out
def lock():
    verifystage()
    assert 'PASS' in Path('logs/hull-cycle-control.txt').read_text().splitlines()[-1]
    assert 'wrapper, hidden geometry 54 9 21' in Path('logs/hull-cycle-control.txt').read_text().splitlines()[-1]
    chosen=assemble(trigger())
    fixed('hull/resolved.json',encode(chosen)+b'\n')
    snapshot(NEXT,files())
    locks('hull-next',files()+['archive/HG02/code.lock'])
    verify_lock('hull-next')
    print('PASS',stamp(),'HG02 frozen',sorted(chosen['test']),digest('manifests/hull-next.lock'),flush=True)
def audit_order(name):
    cfg,items=check_all(name)
    out=Path('analysis')/name
    rows=[]
    for z in items:
        if z['tag'] not in ('Cycle','CycleTry'):continue
        assert z['hash']==digest(z['file'])
        for i,o in enumerate(read(z['file'])):
            rows.append(dict(tag=z['tag'],id=z['id'],idx=i,**cyclecheck(o)))
    save_csv(out/'angles.csv.gz',rows)
    print('PASS',stamp(),name,'DP',len(rows),'episodes',sum(x['looks'] for x in rows),'turns',flush=True)
def choose(plans):
    name=SUFFIX+'val';out=Path('analysis')/name
    records=list(get_csv(out/'gate_totals.csv'))
    a,b=[next(x for x in records if x['tag']==k and x['section']=='convex') for k in ('Hull','Cycle')]
    size=48*6;assert int(a['episodes'])==int(b['episodes'])==size
    ds=int(b['success'])-int(a['success']);dr=int(b['risk'])-int(a['risk'])
    promote=plans['new'] and ((ds*100>=3*size and dr*100<=size) or (ds*100>=-size and dr*100<=-size))
    decision=dict(ref='Cycle' if promote else 'Hull',eligible=plans['new'],ds=ds,dr=dr,n=size,
                  former=a,alternative=b,methods=plans['test'],alias=plans['alias'])
    fixed(out/'selection.json',encode(decision)+b'\n')
    locks('hull-choice',['manifests/hull-next.lock','manifests/scenes-curve_hull_val.lock','config/curve_hull_val.json']+
          [out/k for k in ['summary.lock.json','gate_totals.csv','angles.csv.gz','selection.json','slack.csv.gz']])
    print('PASS',stamp(),'chosen',decision['ref'],ds,dr,size,digest('manifests/hull-choice.lock'),flush=True)
def val(j):
    verify_lock('hull-next');install()
    plans=read('hull/resolved.json')
    name=SUFFIX+'val'
    if not Path('manifests/scenes-'+name+'.lock').exists():worlds('val')
    perform('hull_val','hull_val',plans['val'],j,release=NEXT,exe=SIM)
    audit_order(name)
    evaluate.stats(name)
    choose(plans)
def selected():
    verify_lock('hull-next');verify_lock('hull-choice')
    return read('analysis/curve_hull_val/selection.json')
def prepare():
    decision=selected();name=SUFFIX+'test'
    if not Path('manifests/scenes-'+name+'.lock').exists():worlds('test')
    verify_lock('scenes-'+name)
    ref=decision['ref'];methods=decision['methods']
    for k,opt,exe in [('test',methods,SIM),('veto',{ref:methods[ref],'Veto':dict(methods[ref],consistency=True)},FILTER)]:
        spec=experiment(opt,vers=NEXT,split=name,program=exe)
        fixed('config/'+SUFFIX+k+'.json',encode(dict(worlds={},batches={SUFFIX+k:spec}))+b'\n')
    locks('hull-held',['manifests/hull-next.lock','manifests/hull-choice.lock','manifests/scenes-'+name+'.lock',
             'config/curve_hull_test.json','config/curve_hull_veto.json'])
    print('PASS',stamp(),'HG02 held',ref,digest('manifests/hull-held.lock'),flush=True)
def test(j):
    decision=selected();verify_lock('hull-held');install()
    name=SUFFIX+'test'
    perform('hull_test','hull_test',decision['methods'],j,release=NEXT,exe=SIM)
    audit_order(name)
    evaluate.stats(name,decision['ref'],official=True)
    print('PASS',stamp(),name,'primary analysis ready',flush=True)
def veto(j):
    decision=selected();verify_lock('hull-held');install()
    assert Path('analysis/results/curve_hull_test/trace.json').exists()
    t=decision['ref'];p=decision['methods'][t]
    perform('hull_veto','hull_test',{t:p,'Veto':dict(p,consistency=True)},j,release=NEXT,exe=FILTER)
    import veto_trial
    veto_trial.compute(t)
if __name__=='__main__':
    os.chdir(root)
    k=sys.argv[1]
    if k=='controls':control_tests()
    elif k=='lock':lock()
    elif k=='prepare':prepare()
    elif k=='angle':audit_order(sys.argv[2])
    else:{'val':val,'test':test,'veto':veto}[k](int(sys.argv[2]))

