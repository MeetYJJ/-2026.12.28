#!/usr/bin/python3
"""One common endpoint cost under a strict cumulative 2-rad budget."""
from pathlib import Path
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('curve','scripts','audit')]
from base import *
from grouped_comparisons import infer_grouped
from inference import checked
from verify import unpriced,cross,smoke
import check_guard as rigid
release='ECO01'
exe='economy/rigid'
labels=['R2','TBSc','Q8','Contour','Deep']
def unaltered():
    return {k:dict(cfg('confirm')[k],allowance=2.) for k in ('R2','TBSc')}
def params():
    laws={}
    for k in labels:
        law=cfg('confirm')[k]
        for i,c in enumerate((0.,1/32,1/16,1/8,1/4,1/2,1.,2.)):
            laws[k+'_%02d'%i]=dict(law,method={'R2':'H0','TBSc':'TBS'}.get(k,k),price=c,allowance=2.)
    return laws
def plans():
    return dict(sets={'eco_'+k:dict(version='S01',design=original_design.design(975000+i,976000+i,n))
              for k,i,n in [('tune',0,12),('val',2000,48),('test',4000,200),('reserve',6000,200)]},
               prices=params(),extra=unaltered())
def freeze_all():
    for k in ('final-inputs','economy-plan'):verify_lock(k)
    for k in ('S01','F01'):verify(k)
    assert 'PASS' in Path('logs/eco-test.txt').read_text().splitlines()[-1]
    fixed('economy/spec.json',encode(plans())+b'\n')
    files=['economy/'+t for t in 'penalty.hpp main.cpp rigid Makefile components.py plan.py verify.py spec.json'.split()]
    files+=['scripts/'+p+'.py' for p in 'metrics batch common freeze inference design grouped_comparisons paired_build'.split()]
    files+='config/arm.json config/confirm.json baseline/config/p0.json baseline/config/comparison.json curve/base.py curve/check_geometry.py audit/check_guard.py audit/guard audit/confirmation.py docs/限制关节总运动量的独立试验.md manifests/economy-plan.lock manifests/final-inputs.lock'.split()
    snapshot(release,files)
    locks('economy',files+['archive/'+release+'/code.lock'])
def generate(name):
    verify_lock('economy')
    spec=read('economy/spec.json')
    assert spec==plans()
    scenes(name,spec['sets'][name]);integrity(name)
    locks('scenes-'+name,['data/scenes/'+name+'/'+k+'.json' for k in ('spec','worlds')])
def conf(name,world,laws):
    b=experiment(laws,vers=release,split=world,program=exe)
    fixed('config/'+name+'.json',encode(dict(worlds={},batches={name:b}))+b'\n')
    return b
def lap(name,world,laws,threads):
    verify_lock('economy');verify_lock('scenes-'+world)
    spec=conf(name,world,laws)
    d=Path('analysis')/name
    if (d/'summary.lock.json').exists():
        checked(name);c,idx=check_all(name)
        assert all(c[k]==v for k,v in spec.items())
        assert all(digest(x['file'])==x['hash'] for x in idx)
    else:
        run(name,spec,threads)
        process(name,threads)
    return {r['tag']:r for r in get_csv(d/'overall.csv')}
def counts(z):
    return int(z['successes']),int(z['fail_contact'])+int(z['fail_uncertified'])
def best(z):
    a,r=counts(z)
    return -a+2*r,r,z['tag']
def tune(j):
    name='eco_tune'
    generate(name)
    v=lap(name,name,params(),j)
    chosen={k:min((r for r in v.values() if r['tag'].startswith(k+'_')),key=best)['tag'] for k in labels}
    fixed('analysis/eco_tune/picked.json',encode(chosen)+b'\n')
    locks('eco-tune',['analysis/eco_tune/'+p for p in ('overall.csv','summary.lock.json','picked.json')]+['config/eco_tune.json','manifests/economy.lock'])
    print('TRAIN',stamp(),chosen,flush=True)
def shortlist():
    verify_lock('eco-tune')
    chosen=read('analysis/eco_tune/picked.json')
    keep=sorted(set(chosen.values())|{k+'_00' for k in labels})
    return {**unaltered(),**{k:params()[k] for k in keep}}

def checks(name,unlimited=None):
    cfg0,idx=check_all(name)
    rows=[];pair=[]
    if unlimited:
        b,_=check_all(unlimited)
        assert cfg0['set']==b['set'] and set(cfg0['methods'])==set(b['methods'])
    for ds,x in cases(cfg0):
        raw={k:read(path(name,ds,x['id'],k)) for k in cfg0['methods']}
        for h in ('R2','TBSc'):
            for i,(a,b) in enumerate(zip(raw[h+'_00'],raw[h])):
                frames=unpriced(a,b)
                pair.append(dict(id=x['id'],idx=i,tag=h,frames=frames,status=b['summary']['status']))
        if unlimited:
            for tag in cfg0['methods']:
                normal=read(path(unlimited,ds,x['id'],tag))
                for i,(a,b) in enumerate(zip(raw[tag],normal)):
                    rows.append(dict(id=x['id'],idx=i,tag=tag,**cross(a,b)))
        if name!='eco_open':assert all(u['summary']['q_motion']<=2.+1.e-9 for v in raw.values() for u in v)
    d=Path('analysis')/name
    save_csv(d/'equality.csv',pair)
    if unlimited:
        assert len(rows)==6400*len(cfg0['methods'])
        save_csv(d/'affordability.csv.gz',rows)
    print('PASS',stamp(),name,len(pair),'zero-price pairs',len(rows),'funded prefixes',flush=True)
def decide(j):
    name='eco_val'
    generate(name)
    laws=shortlist()
    v=lap(name,name,laws,j)
    checks(name)
    m=read('analysis/eco_tune/picked.json')
    final={};deltas=[]
    for k in labels:
        x,y=k+'_00',m[k]
        n=int(v[x]['episodes']);assert n==1536
        a,b=counts(v[x]);s,r=counts(v[y]);ds=s-a;dr=r-b
        keep=100*ds>=3*n and 100*dr<=n or (100*ds>=-n and 100*dr<=-n)
        final[k]=y if keep else x
        deltas.append(dict(start=x,candidate=y,n=n,success=s,risk=r,start_success=a,start_risk=b,ds=ds,dr=dr,choice=final[k]))
    save_csv('analysis/eco_val/adoption.csv',deltas)
    selections=prespec(final)
    fixed('analysis/eco_val/chosen.json',encode(selections)+b'\n')
    conf('eco_test','eco_test',laws)
    conf('eco_open','eco_test',{k:dict(t,allowance=-1) for k,t in laws.items()})
    locks('eco-chosen',['analysis/eco_val/'+f for f in ('overall.csv','summary.lock.json','adoption.csv','chosen.json','equality.csv')]+
         ['config/eco_val.json','config/eco_test.json','config/eco_open.json','manifests/eco-tune.lock','manifests/economy.lock'])
    print('VALIDATION',stamp(),selections,flush=True)
def prespec(final):
    key=final['R2']
    primary=[[key,k] for k in ['R2_00']+[final[v] for v in labels[1:]] if k!=key]
    refs=list(dict.fromkeys([key,'R2_00']+[final[k] for k in labels[1:]]))
    return dict(selected=final,primary=primary,refs=refs)
def subset(runname,tags):
    c,idx=check_all(runname)
    assert (c['version'],c['program'])==(release,exe) and not c.get('options') and tags=='all'
    assert all(not v.get('options') for v in c['methods'].values())
    assert digest(Path('archive')/release/'config/arm.json')==digest('config/arm.json')
    return c,sorted(c['methods'])
def confirm(j):
    verify_lock('eco-chosen')
    z=read('analysis/eco_val/chosen.json')
    assert z==prespec(z['selected'])
    generate('eco_test')
    for k in ['eco_test','eco_open']:
        c=read('config/'+k+'.json')['batches'][k]
        lap(k,'eco_test',c['methods'],j)
def stats():
    verify_lock('eco-chosen');verify_lock('scenes-eco_test')
    z=read('analysis/eco_val/chosen.json')
    checks('eco_open')
    checks('eco_test','eco_open')
    for k in ['eco_test','eco_open']:
        primary=[tuple(p) for p in z['primary']] if k=='eco_test' else []
        infer_grouped(k,[k],z['refs'],primary,((200,200),16),['manifests/eco-chosen.lock','manifests/scenes-eco_test.lock'])
        rigid.selected=subset;rigid.validate_run(k,'all')
    print('PASS',stamp(),'ECO01 independent evaluation',flush=True)
if __name__=='__main__':
    os.chdir(root)
    t=sys.argv[1];n=int(sys.argv[2]) if len(sys.argv)>2 else 1
    if t=='smoke':smoke(exe,dict(params(),**unaltered()))
    elif t=='freeze':freeze_all()
    elif t=='stats':stats()
    else:{'tune':tune,'val':decide,'test':confirm}[t](n)

