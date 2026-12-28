#!/usr/bin/python3
from worlds import *
def freeze_pilot():
    verify_lock('hull-plan')
    verify_lock('hull-pilot')
    verify_lock('scenes-curve_hull_pilot')
    files=['hull/'+k for k in ['sim.cpp','sim','support.hpp','choice.hpp','Makefile','pilot.py','worlds.py']]
    files+=['config/arm.json','baseline/config/p0.json','baseline/config/comparison.json','curve/base.py',
            'scripts/batch.py','scripts/metrics.py','analysis/curve_fits/selected.json','manifests/hull-plan.lock',
            'docs/凸入口的连续弧主动探视.md','manifests/scenes-curve_hull_pilot.lock']
    files+=[str(f) for path in ['archive/CUR01/curve/overlay','archive/F01/baseline'] for f in Path(path).glob('*.hpp')]
    snapshot('HG00',files)
    locks('hull-pilot-code',files+['archive/HG00/code.lock'])
def main():
    freeze_pilot()
    choices={t:setup(t) for t in ('Hull','Even','Rim')}
    choices.update(HullTry=setup(attempt=True),EvenTry=setup('Even',attempt=True),R2=bases()['R2'])
    perform('hull_pilot','hull_pilot',choices,1,release='HG00',exe='hull/sim')
    details('curve_hull_pilot')
def details(name):
    cfg,idx=check_all(name);rows=[]
    for item in idx:
        ident=item['id'];key=item['set'];k=item['tag']
        w=read(fpath(key,ident))['scenes']
        assert item['hash']==digest(item['file'])
        for j,r in enumerate(read(item['file'])):
            plans=[u['plan'] for u in r['steps'] if 'plan' in u]
            m=r['summary'];terms=[p['extra'] for p in plans]
            u=next((v for v in terms if 'gate_ok' in v),{})
            rows.append(dict(id=ident,idx=j,tag=k,n=w[j]['n'],width=w[j]['width'],kind=w[j]['kind'],
                positive=int(u.get('gate_ok',False)),surplus=u.get('surplus',''),status=m['status'],
                success=m['success'],risk=int(m['status'] in ('contact','uncertified')),looks=m['looks'],
                sequence=' '.join(str(p['terms']['sector']) for p in plans if p.get('extra',{}).get('peek') and p['chosen']>=0),
                estimate=u.get('predicted',''),solution=u.get('certified_d',''),axis=u.get('axis',''),
                file=item['file'],file_sha=item['hash']))
    save_csv(Path('analysis')/name/'aperture.csv.gz',rows)
    for k in sorted(cfg['methods']):
        for kind in ['convex','open','closed','pin']:
            a=[x for x in rows if x['tag']==k and x['kind']==kind]
            print(k,kind,len(a),sum(x['positive'] for x in a),dict(collections.Counter(x['status'] for x in a)),flush=True)
if __name__=='__main__':
    os.chdir(root);main()

