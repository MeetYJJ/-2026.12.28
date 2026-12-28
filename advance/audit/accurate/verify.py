#!/usr/bin/python3
"""Parallel to the original arc audit. Old receipts stay in data/arc_guard."""
from runner import *
from pathlib import Path
def dispatch(name):
    key=Path('manifests/arc-refined.lock')
    for row in key.read_text().splitlines():
        h,f=row.split('  ',1)
        assert digest(f)==h,f
    verify_arcs(name)
    base=Path('analysis/arc_refined')/name
    legacy=Path('data/arc_guard')/name
    count=0;vfy=0
    fields='tag id idx steps unproved probes via contact uncertified source'.split()
    partial={}
    for f in sorted(legacy.glob('*.json.gz')):
        a=read(f);assert a['hash']==sha(encode(a['results']))
        for row in a['results']:
            idx=(row['tag'],row['id'],row['idx'])
            partial[idx]=tuple(str(row[k]) for k in fields)
    for row in get_csv(base/'episodes.csv.gz'):
        idx=(row['tag'],row['id'],int(row['idx']))
        if idx in partial:
            assert tuple(row[k] for k in fields)==partial.pop(idx)
            vfy+=1
        count+=1
    assert not partial
    measured=[a for a in get_csv(base/'witnesses.csv')]
    assert all(float(r['contact_low'])<=float(r['contact_high'])<=1.e-6 for r in measured)
    if name=='curve_fov':
        assert count==78720
        assert sum(1 for r in measured if r['id']=='port_2100142' and r['idx']=='3' and r['old_missed']=='True')>=2
    path=Path('analysis/arc_guard')/name
    if not (path/'totals.csv').exists() or (path/'method.json').is_file():
        for f in ['episodes.csv.gz','totals.csv','exceptions.csv']:
            atomic(path/f,(base/f).read_bytes())
        dump(path/'method.json',dict(directory=str(base),method='support subdivision',source=digest(key)))
    dump(base/'trace.json',dict(name=name,source=digest(key),n=count,matches=vfy,trial=checked(name),
         older=digest('audit/arc_guard'),outputs={f.name:digest(f) for f in base.glob('*.csv*')}))
    print('PASS',stamp(),name,count,'verified',vfy,'previous prefix checks agree')
if __name__=='__main__':
    os.chdir(root)
    for v in sys.argv[1:]:dispatch(v)

