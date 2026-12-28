#!/usr/bin/python3
"""Reuse the independent rigid-body verifier for supplementary selector binaries."""
import check_guard as rigid
from check_guard import check_all,validate_run,os,root,sys,digest,Path,read
def rigid_models(run,labels):
    cfg,_=check_all(run)
    binary=cfg['program']
    assert (cfg['version'],binary) in {('STOP01','stop/rigid'),('NAV01','centering/rigid')}
    assert not cfg.get('options')
    for v in cfg['methods'].values():
        if isinstance(v,dict):assert not v.get('options')
    p=Path('archive')/cfg['version']
    assert digest(p/'config/arm.json')==digest('config/arm.json')
    assert read(p/'config/arm.json')['arm']['radius']==30
    if labels=='all':labels=list(cfg['methods'])
    return cfg,sorted(labels)
if __name__=='__main__':
    os.chdir(root)
    # The selector binaries differ; verification receives identical rigid
    # states and commands. Preserve the independent edge checks unchanged.
    rigid.selected=rigid_models
    for name in sys.argv[1:]:validate_run(name,'all')

