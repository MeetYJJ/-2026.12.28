#!/usr/bin/python3
"""Create a browser-test gallery from a verified trace, away from the main catalogue."""
from pathlib import Path
import sys,os,shutil,importlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import special_replays as S
from metrics import *
def assemble():
    name='curve_plain_duet';folder=root;test=False
    if not Path('analysis',name,'certificates.csv').exists():
        debug=Path('logs/duet-flow.txt').read_text().splitlines()[-1]
        assert 'controls and every prefix' in debug
        folder=root/debug.split()[2];name='curve_duet_debug';test=True
        freeze_module=importlib.import_module('freeze')
        freeze_module.root=folder
    dest=root/'review/slope'
    dest.mkdir(parents=True,exist_ok=True)
    for f in ('view.js','viewer.css','pair.css','pair.js','pair.html','index.html'):
        shutil.copyfile(root/'viewer'/f,dest/f)
    atomic(dest/'adhoc.js',b'window.extraTrial=null;\n')
    os.chdir(folder)
    S.viewroot=dest
    rows=list(get_csv('analysis/'+name+'/certificates.csv'))
    line=next(r for r in rows if r['tag']=='Line')
    main=next((r for r in rows if r['tag']=='Joint' and int(r['joint'])),None)
    case=main or line;i=int(case['idx']);k=case['id']
    group=dict(group='联动显示核对',key='proof',set=name,id=k,index=i,tick=int(case['tick']),
              title='实测点与弯曲余量'+(' · 调试' if test else ''),start=case['tag'],options=[])
    for tag in ['Line','Solo','Arc','Joint','Dense','R2']:
        group['options'].append(S.pack(name,name,k,i,tag))
    atomic(dest/'catalog.js',b'window.trials='+encode([group])+b';\n')
    print('PASS',stamp(),name,k,i,case['tag'],case['tick'],case['cells'],case['joint'])
if __name__=='__main__':assemble()

