#!/usr/bin/python3
"""Require completed design audit. Seal inputs before the first F01 outcome."""
from formal import *
def seal():
    root_lock=Path('manifests/final-inputs.lock')
    if not root_lock.exists():
        assert not any((Path('data')/k).exists() for k in subsets(methods()))
    p,vers=verify(V)
    for k,v in configs().items():assert read('config/'+k+'.json')==v
    parts=['archive/'+V+'/code.lock','archive/'+V+'/release.json','config/arm.json',
           'analysis/val/final.json','analysis/val/adoption.csv','analysis/protocol/scenes.csv.gz',
           'analysis/protocol/split.csv','analysis/protocol/planned.csv','analysis/protocol/certificates.csv.gz']
    for q in ('design','external-plan','round1-plan','round2-plan','round3-plan','round4-plan',
              'validation-plan','selection','plain','inference-plan','legacy'):
        lock=Path('manifests/'+q+'.lock');parts.append(str(lock))
        for line in lock.read_text().splitlines():
            h,path=line.split('  ',1)
            assert digest(path)==h,path
            parts.append(path)
    for k in configs():parts.append('config/'+k+'.json')
    for k in structure():parts+=['data/scenes/'+k+'/'+j+'.json' for j in ('worlds','spec')]
    for line in (p/'code.lock').read_text().splitlines():
        h,path=line.split('  ',1)
        if path.startswith('scripts/') or path.startswith('src/'):
            assert digest(path)==h
            parts.append(path)
    fixed(root_lock,''.join(digest(k)+'  '+k+'\n' for k in sorted(set(parts))).encode())
    print('SEALED',stamp(),V,vers,digest(root_lock))
if __name__=='__main__':os.chdir(root);seal()

