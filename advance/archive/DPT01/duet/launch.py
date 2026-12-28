#!/usr/bin/python3
"""DPT01 frozen, single independent experiment. Each gate is actually executed."""
from result import *
from prove_arcs import verify_arcs
import subprocess
def register():
    for k in ('duet-plan','corridor','slack'):verify_lock(k)
    old=['F01','CUR01','CUR02','CUR03','WAC01','STOP01','YLD01']
    for k in old:verify(k)
    assert 'hidden swaps' in Path('logs/duet-check.txt').read_text().splitlines()[-1]
    assert 'checks' in Path('logs/duet-stat.txt').read_text().splitlines()[-1]
    assert 'controls and every prefix' in Path('logs/duet-flow.txt').read_text().splitlines()[-1]
    fixed('duet/spec.json',encode(dict(setup=settings(),campaigns=campaigns()))+b'\n')
    files=['duet/'+k for k in 'Makefile choose.cpp fixture.cpp duet.hpp choose fixture check.py scheme.py result.py verify.py launch.py spec.json'.split()]
    files+=[k for h,k in (line.split('  ',1) for line in Path('manifests/corridor.lock').read_text().splitlines())]
    files+=['archive/'+k+'/code.lock' for k in old]
    files+=[k for h,k in (line.split('  ',1) for line in Path('manifests/duet-plan.lock').read_text().splitlines())]
    files+=['manifests/duet-plan.lock','analysis/duet/unit.csv','logs/duet-check.txt','logs/duet-stat.txt','logs/duet-build.txt']
    files+=['duet/check_flow.py','logs/duet-flow.txt','logs/duet-control.txt']
    snapshot(Z,files)
    locks('duet',files+['archive/'+Z+'/code.lock'])
    print('PASS',stamp(),Z,'frozen',digest('manifests/duet.lock'),flush=True)
def settings_ok():
    verify_lock('duet')
    verify(Z)
    assert read('duet/spec.json')==dict(setup=settings(),campaigns=campaigns())
def prepare():
    settings_ok()
    inputs=['manifests/duet.lock']
    for name,spec in campaigns().items():
        scenes(name,spec);integrity(name)
        if name=='curve_duet':check(name)
        seeds={o['seed'] for o in expand(spec)}
        for fp in Path('data/scenes').glob('*/worlds.json'):
            if fp.parent.name!=name:
                old={int(v['id'].split('_')[-1]) for v in read(fp) if v['id'].split('_')[-1].isdigit()}
                assert not seeds.intersection(old),(fp,seeds.intersection(old))
        locks('scenes-'+name,['data/scenes/'+name+'/'+t+'.json' for t in ['worlds','spec']])
        cfg=experiment(settings()['methods'],vers=Z,split=name,program=program)
        fixed('config/'+name+'.json',encode(dict(worlds={},batches={name:cfg}))+b'\n')
        inputs+=['manifests/scenes-'+name+'.lock','config/'+name+'.json']
    locks('duet-held',inputs)
    print('PASS',stamp(),Z,'independent inputs',digest('manifests/duet-held.lock'),flush=True)
def main(j):
    settings_ok()
    if not Path('manifests/duet-held.lock').exists():prepare()
    verify_lock('duet-held')
    paths=['manifests/duet-held.lock']
    for name in campaigns():
        verify_lock('scenes-'+name)
        cfg=read('config/'+name+'.json')['batches'][name]
        assert cfg==experiment(settings()['methods'],vers=Z,split=name,program=program)
        base=Path('analysis',name);r=Path('analysis/results',name)
        name_lock='duet-done-'+name
        if Path('manifests/'+name_lock+'.lock').exists():
            verify_lock(name_lock)
            checked(name);spec,parts=check_all(name)
            assert all(digest(x['file'])==x['hash'] for x in parts)
        else:
            if not (base/'summary.lock.json').exists():
                run(name,cfg,min(4,j));process(name,min(3,j))
            checked(name)
            if not (base/'stats.lock').exists():
                prepare_tables(name)
                fixed(base/'stats.lock',encode({str(f):digest(f) for f in [r/'trace.json',r/'effects.csv',base/'aligned.csv.gz',
                    base/'prefixes.csv.gz',base/'work.csv.gz',base/'increments.csv']})+b'\n')
            assert all(digest(p)==h for p,h in read(base/'stats.lock').items())
            if not (base/'cert.lock').exists():
                review(name)
                fixed(base/'cert.lock',encode({str(f):digest(f) for f in [base/'certificates.csv',base/'supports.csv.gz']})+b'\n')
            assert all(digest(p)==h for p,h in read(base/'cert.lock').items())
            verify_arcs(name)
            files=[p for p in base.glob('*') if p.is_file()]+list(r.glob('*.csv'))+[r/'trace.json',r/'paired.csv.gz']
            files+=[Path('analysis/arc_guard',name,'totals.csv')]
            locks(name_lock,files)
        paths.append('manifests/'+name_lock+'.lock')
    comparisons()
    paths+=['analysis/results/duet/'+name for name in ['primary.csv','bounds.csv','decision.json']]
    locks('duet-complete',paths)
    print('PASS',stamp(),Z,'all arms, supporting pixels, trajectories and hypotheses',flush=True)
def selftest():
    # Existing validation only. Check effect orientation, strict stop order
    # and complete family retention independently from the stored summaries.
    from assess import counts
    for n in ('curve_corridor_val','curve_direct_val'):
        c=counts(n);p=Paired([n])
        for x,y,f in [('Arc','Line','risk'),('Line','Arc','success'),('Ray','Dense','success')]:
            key='s' if f=='success' else 'r'
            v=score(p,x,y,f)
            assert v['count']==c[x][key]-c[y][key]
            assert v['n']==c[x]['n']
            if x!='Ray':assert v['minus']==0
        print('PASS',stamp(),n,'directional inference checks',flush=True)
    cfg,idx=check_all('curve_direct_val')
    from verify import verify as proof
    from spatial import rebuild
    count0=0
    with Pipe(exe) as replay:
        for r in get_csv('analysis/curve_direct_val/prefixes.csv.gz'):
            if r['reason'] not in ('arc','line'):continue
            key=r['id'];i=int(r['idx']);w=family('curve_direct_val',key)['scenes'][i]
            req=task_request(cfg,r['tag'],'curve_direct_val',dict(id=key),i,w)
            o=replay(dict(req,full=True))
            t=o['steps'];p=t[-1]['state']['tip'];h=min(80.,310.-p[1])
            z,_=proof(t[-1]['plan']['extra'],rebuild(t),p,h)
            assert z['slack']>0
            count0+=1
            if count0==20:break
    assert count0==20
    print('PASS',stamp(),Z,'existing validation',count0,'proof consistency checks',flush=True)
if __name__=='__main__':
    os.chdir(root)
    act=sys.argv[1]
    if act=='run':main(int(sys.argv[2]))
    else:{'freeze':register,'prepare':prepare,'selftest':selftest}[act]()

