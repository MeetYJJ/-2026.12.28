#!/usr/bin/python3
"""Register the factorial comparison. No fitted constants are estimated here."""
from setup import *
from inference import checked

def study():
    return dict(methods=methods(),spec=dict(version='CUR01',generator='curve/generator',
             design=design(570000,200)),primary=PRIMARY,check=CHECKS)

def freeze_study():
    deps='crossing-plan workarc-final workarc-held workarc curve-base'.split()
    for k in deps:verify_lock(k)
    pred='F01 CUR01 CUR02 CUR03 STOP01 WAC01'.split()
    for v in pred:verify(v)
    log=Path('logs/crossing-test.txt').read_text().splitlines()[-1]
    assert log.startswith('PASS') and '144 trials' in log and '108 paired banks' in log
    fixed('crossing/study.json',encode(study())+b'\n')
    files=['crossing/'+s for s in 'order.hpp sim.cpp cross Makefile setup.py plan.py study.json'.split()]
    files+=['scripts/'+s+'.py' for s in 'metrics batch common freeze inference formal design grouped_comparisons promote'.split()]
    files+=['manifests/'+s+'.lock' for s in deps]
    files+=['archive/'+v+'/code.lock' for v in pred]
    files+='analysis/curve_fits/selected.json workarc/controllers.json config/arm.json baseline/config/p0.json baseline/config/comparison.json curve/base.py curve/check_geometry.py audit/entry audit/confirmation.py scripts/paired_build.py docs/连续弧候选库与打分的交叉试验.md'.split()
    snapshot(LABEL,files);locks('crossing',files+['archive/'+LABEL+'/code.lock'])

def prepare():
    verify_lock('crossing');a=study()
    assert encode(a)==encode(read('crossing/study.json'))
    scenes(NAME,a['spec']);integrity(NAME);check(NAME)
    locks('scenes-'+NAME,['data/scenes/'+NAME+'/'+k for k in ('worlds.json','spec.json')])
    c=experiment(methods(),vers=LABEL,split=NAME,program=EXE)
    cfg='config/'+NAME+'.json'
    fixed(cfg,encode(dict(worlds={},batches={NAME:c}))+b'\n')
    locks('crossing-held',[cfg,'manifests/crossing.lock','manifests/scenes-'+NAME+'.lock','analysis/curve_geometry/'+NAME+'.csv'])
    print('PASS',stamp(),NAME,digest('manifests/crossing-held.lock'),flush=True)

def confirm(j):
    verify_lock('crossing-held');verify_lock('crossing')
    perform('cross','cross',methods(),j,release=LABEL,exe=EXE)
    infer_grouped(NAME,[NAME],REF,PRIMARY,((200,200),6),['manifests/crossing-held.lock'])

def diagnostics():
    verify_lock('crossing-held');verify_lock('crossing')
    cfg,index=check_all(NAME);checked(NAME)
    assert cfg['methods']==methods() and len(index)==400*12
    roster={(v['id'],v['tag']):v for v in index}
    base=Path('analysis')/NAME;cache=Path('review/crossing')
    manifest=digest('manifests/crossing-held.lock')
    common=[];original=[];last=time.monotonic()
    for n,(k,s) in enumerate(cases(cfg),1):
        ident=s['id']
        refs=[roster[ident,t] for t in sorted(methods())]
        assert all(digest(v['file'])==v['hash'] for v in refs)
        h=sha(encode([manifest,s,refs]))
        dest=cache/(ident+'.json.gz')
        if dest.exists():
            saved=read(dest);a,b=saved['data']
            assert saved['input']==h and saved['result']==sha(encode([a,b]))
        else:
            full={v['tag']:read(v['file']) for v in refs}
            a=[];b=[]
            for i,w in enumerate(family(k,ident)['scenes']):
                key=dict(id=ident,idx=i,n=w['n'],width=w['width'])
                out={t:x[i] for t,x in full.items()}
                for z in out.values():validate(z)
                old,prefix=inspect(out)
                for r in old:a.append(dict(**key,**r))
                for r in prefix:b.append(dict(**key,**r))
            dump(dest,dict(input=h,result=sha(encode([a,b])),data=[a,b]))
        original.extend(a);common.extend(b)
        if time.monotonic()-last>40:
            last=time.monotonic();print(stamp(),n,'of 400',flush=True)
    assert len(common)==21600 and len(original)==7200
    save_csv(base/'banks.csv.gz',common);save_csv(base/'diagonal.csv.gz',original)
    save_csv(base/'diagonal_diff.csv',[x for x in original if not x['same']])
    rows=[]
    for u,v in sorted(set((x['ref'],x['other']) for x in common)):
        take=[x for x in common if (x['ref'],x['other'])==(u,v)]
        values={k:sum(x[k] for x in take) for k in ('same','decisions','different_target','endpoints','attempts')}
        rows.append(dict(ref=u,other=v,n=len(take),first=sum(x['diverge']==0 for x in take),**values))
    save_csv(base/'totals.csv',rows)
    print('PASS',stamp(),NAME,len(original),'old/new',sum(1-x['same'] for x in original),
          'divergences',len(common),'groups',sum(r['decisions'] for r in common),'common-state pairs',flush=True)
if __name__=='__main__':
    os.chdir(root);arg=sys.argv[1]
    if arg=='freeze':freeze_study()
    elif arg=='prepare':prepare()
    elif arg=='test':confirm(int(sys.argv[2]))
    elif arg=='compare':diagnostics()
    else:raise ValueError('freeze/prepare/test/compare')

