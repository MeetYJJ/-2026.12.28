#!/usr/bin/python3
"""Carry the predeclared tuning winners, not hand-picked settings, into development."""
from metrics import *
from design import experiment,save
def choices(name):
    cfg=read(Path('data')/name/'run.json');selected=read(Path('analysis')/name/'selected.json')
    extra={}
    for x in get_csv('analysis/'+name+'/choices.csv'):
        winner=cfg['methods'][x['selected']]
        assert winner==selected[x['group']]
        if x['selected']!=x['max_success_id']:
            extra[x['group']+'_peak']=cfg['methods'][x['max_success_id']]
    return selected,extra
def dev(name,to,ver,extras=False):
    selected,additional=choices(name)
    if extras:selected.update(additional)
    if Path('config',to+'.json').exists():
        assert read('config/'+to+'.json')['batches'][to]==experiment(selected,vers=ver,split='dev')
    else:save(to,{to:experiment(selected,vers=ver,split='dev')})
    print(to,'<-',name,'primary',list(selected),'secondary',list(additional))
if __name__=='__main__':
    os.chdir(root)
    dev(*sys.argv[1:4],extras='--extra' in sys.argv)

