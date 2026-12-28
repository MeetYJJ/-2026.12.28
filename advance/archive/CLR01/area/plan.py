#!/usr/bin/python3
"""Predefined whole-body clearance study. No adaptation after generation."""
from tests import controls
from geometry import design_slots,check_slots
from base import *
from inference import checked
from grouped_comparisons import infer_grouped
import numpy as np
LABEL='CLR01'
EXE='area/controller'
PRIMARY=[('Area',tag) for tag in ['R2','TBSc','Dual']]
SPLITS=('area','slots')
def study():
    return dict(methods=controls(),primary=PRIMARY,worlds={
              'curve_area':dict(version='CUR01',generator='curve/generator',design=design(750000,200)),
              'curve_slots':dict(version=LABEL,generator='area/generator',design=design_slots())})
def freeze_study():
    checks='area-plan workarc-final workarc curve-base curve-final'.split()
    for k in checks:verify_lock(k)
    prior='F01 CUR01 CUR02 CUR03 STOP01 WAC01'.split()
    for v in prior:verify(v)
    files=['area/'+t for t in 'controller.cpp assemble.py solve.hpp margin.hpp generator.cpp probe.cpp tests.py geometry.py plan.py controller generator probe Makefile study.json'.split()]
    files+=['scripts/'+s+'.py' for s in 'metrics batch common freeze inference formal design grouped_comparisons promote equivalence'.split()]
    files+=['manifests/'+s+'.lock' for s in checks]
    files+=['archive/'+v+'/code.lock' for v in prior]
    files+='analysis/curve_val/selection.json workarc/controllers.json config/arm.json baseline/config/p0.json baseline/config/comparison.json curve/base.py curve/check_fit.py curve/check_geometry.py audit/entry audit/confirmation.py docs/连续弧整臂间隙的面积扣分.md'.split()
    fixed('area/study.json',encode(study())+b'\n')
    for l in ['geotest','check','probe']:
        file='logs/area-'+l+'.txt'
        assert Path(file).read_text().splitlines()[-1].startswith('PASS'),file
        files.append(file)
    files+='analysis/curve_geometry/area_sample.csv analysis/area_sample/equivalent.csv analysis/area_sample/margins.csv'.split()
    snapshot(LABEL,files)
    locks('area',files+['archive/'+LABEL+'/code.lock'])
def prepare():
    verify_lock('area')
    a=study();assert encode(a)==encode(read('area/study.json'))
    hold=['manifests/area.lock']
    for name,spec in a['worlds'].items():
        scenes(name,spec);integrity(name)
        if name=='curve_area':check(name)
        else:check_slots(name)
        lines=list(get_csv('analysis/curve_geometry/'+name+'.csv'))
        pilot={x['geom_sha'] for x in get_csv('analysis/curve_geometry/area_sample.csv')}
        assert len(lines)==2400 and not pilot.intersection(x['geom_sha'] for x in lines)
        locks('scenes-'+name,['data/scenes/'+name+'/'+f for f in ('worlds.json','spec.json')])
        batch=experiment(a['methods'],vers=LABEL,split=name,program=EXE)
        p='config/'+name+'.json'
        fixed(p,encode(dict(worlds={},batches={name:batch}))+b'\n')
        hold.extend([p,'manifests/scenes-'+name+'.lock','analysis/curve_geometry/'+name+'.csv'])
    locks('area-held',hold)
    print('PASS',stamp(),'both cohorts',digest('manifests/area-held.lock'),flush=True)
def run_area(k,j):
    assert k in SPLITS
    verify_lock('area');verify_lock('area-held')
    perform(k,k,controls(),j,release=LABEL,exe=EXE)
    name='curve_'+k
    assert checked(name)['n']==26400
    infer_grouped(name,[name],['Area','R2'],PRIMARY,((200,200),6),['manifests/area-held.lock'])
    summarize(name)
def first(a,b):
    assert a['stream']==b['stream']
    for t,(x,y) in enumerate(zip(a['steps'],b['steps'])):
        for s in ('state','seen','points','observation','new'):assert x[s]==y[s]
        moves=lambda v:[r['command'] for r in v.get('execution',[])]
        if moves(x)!=moves(y):return t
    assert len(a['steps'])==len(b['steps'])
    assert a['summary']['status']==b['summary']['status']
    return -1
def detail(group,index):
    vals={e['tag']:read(e['file']) for e in index}
    w=family(index[0]['set'],group)
    body=[];pairs=[]
    for i,v in enumerate(w['scenes']):
        ident=dict(id=group,family=w['type'],idx=i,width=v['width'],n=v['n'])
        ref=vals['R2'][i]
        for tag,records in vals.items():
            q=records[i]
            validate(q)
            steps=[x for x in q['steps'] if 'plan' in x]
            same=first(q,ref)
            status=q['summary']['status']
            flag=lambda t:int(t in ('contact','uncertified'))
            pairs.append(dict(**ident,tag=tag,status=status,base=ref['summary']['status'],tick=same,
                  diff=q['summary']['success']-ref['summary']['success'],
                  risk=flag(status)-flag(ref['summary']['status']),decisions=len(steps),
                  dt_step=q['summary']['decision_ms']/len(steps),dt_observe=q['summary']['fusion_ms']/len(q['steps']),
                  path=sum(int(bool(x.get('execution'))) for x in steps)))
            if tag not in ('Area','Linear','Coarse','Heavy','Light','Tip'):continue
            for t,z in enumerate(steps):
                u=z['plan'];b=u['extra']
                chosen=int(b['slot']>=0)
                if chosen:
                    assert abs(b['score']+b['cost']-b['base_score'])<1.e-9
                    assert b['score']==u['score']
                    assert b['score0']+1.e-8>=b['base_score']
                body.append(dict(**ident,tag=tag,tick=t,same_state=int(same<0 or t<=same),changed=int(t==same),chosen=chosen,
                    **{h:b.get(h,'') for h in 'anchor score0 room0 cost0 step0 slot base_score room score cost coarse checks fine deferred'.split()},
                    replaces=int(chosen and b['slot']!=b['anchor']),step=u.get('ds',''),old_status=ref['summary']['status'],status=status))
    return body,pairs
def summarize(name):
    cfg,index=check_all(name);checked(name)
    lookup={(x['id'],x['tag']):x for x in index}
    store=Path('analysis')/name
    rows=[];pairs=[];start=time.monotonic()
    for num,(key,item) in enumerate(cases(cfg)):
        name0=item['id']
        files=[lookup[name0,k] for k in sorted(cfg['methods'])]
        assert all(digest(f['file'])==f['hash'] for f in files)
        h=sha(encode([digest(__file__),files,digest('manifests/area-held.lock')]))
        dest=Path('review/area')/name/(name0+'.json.gz')
        if dest.exists():
            record=read(dest)
            assert record['lock']==h and record['result']==sha(encode(record['content']))
            b,p=record['content']
        else:
            b,p=detail(name0,files)
            dump(dest,dict(lock=h,result=sha(encode([b,p])),content=[b,p]))
        rows.extend(b);pairs.extend(p)
        if (num+1)%80==0:print(stamp(),name,'prefix',num+1,'of 400',round(time.monotonic()-start,1),flush=True)
    assert len(pairs)==26400
    save_csv(store/'decisions.csv.gz',({k:x[k] for k in sorted(x)} for x in rows))
    save_csv(store/'outcomes.csv.gz',({k:x[k] for k in sorted(x)} for x in pairs))
    totals=[]
    for tag in cfg['methods']:
        for familyname in sorted({x['family'] for x in pairs})+['all']:
            use=lambda x:x['tag']==tag and familyname in ('all',x['family'])
            q=[x for x in pairs if use(x)]
            b=[x for x in rows if use(x)]
            totals.append(dict(family=familyname,tag=tag,n=len(q),diff=sum(x['tick']>=0 for x in q),
                    initial=sum(x['tick']==0 for x in q),gain=sum(x['diff']==1 for x in q),loss=sum(x['diff']==-1 for x in q),
                    risk_plus=sum(x['risk']==1 for x in q),risk_minus=sum(x['risk']==-1 for x in q),
                    calls=sum(x['decisions'] for x in q),charge=sum(x['cost'] not in ('',0.) for x in b),
                    anchors=sum(x['cost0'] not in ('',0.) for x in b),replaced=sum(x['replaces'] for x in b),
                    checks=sum(x['checks'] for x in b),ms=float(np.median([x['dt_step'] for x in q])),
                    fusion=float(np.median([x['dt_observe'] for x in q]))))
    save_csv(store/'timing.csv',totals)
    rate={x['tag']:x['ms'] for x in totals if x['family']=='all'}
    selected=[x for x in get_csv('analysis/results/'+name+'/effects.csv') if x['ref']=='Area' and x['other']=='R2']
    assert len(selected)==1 and selected[0]['confirmatory']=='1'
    advance=dict(performance=bool(int(selected[0]['passes'])),ratio=rate['Area']/rate['R2'],time_ok=rate['Area']<=1.25*rate['R2'])
    dump(store/'decision.json',advance)
    print('PASS',stamp(),name,'timing',advance,len(rows),len(pairs),flush=True)
if __name__=='__main__':
    os.chdir(root)
    cmd=sys.argv[1]
    if cmd=='freeze':freeze_study()
    elif cmd=='prepare':prepare()
    elif cmd=='describe':summarize('curve_'+sys.argv[2])
    else:run_area(cmd,int(sys.argv[2]))

