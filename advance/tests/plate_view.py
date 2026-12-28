#!/usr/bin/python3
"""Local viewer fixture made from archived physics and depth logs."""
import sys,os,shutil,base64
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
import special_replays as S
def prepare():
    os.chdir(root)
    dest=root/'review/plate'
    dest.mkdir(parents=True,exist_ok=True)
    for f in ('view.js','viewer.css','pair.css','pair.js','pair.html','index.html'):shutil.copyfile(root/'viewer'/f,dest/f)
    atomic(dest/'adhoc.js',b'window.extraTrial=null;\n')
    S.viewroot=dest
    data=[]
    for k,i in [('aperture1',0),('aperture3',3),('crop',0)]:
        name,ident,tags=('curve_fov','port_2100000',['N40__R4','W64__R4']) if k=='crop' else ('curve_hull_test','hull_983000',['Hull','Fixed'])
        w=family(name,ident)['scenes'][i]
        t=dict(group='联动显示核对',key=k,set=name,id=ident,index=i,tick=1,title=k,
              start=tags[0],options=[],width=w['width'],n=w['n'])
        for tag in tags:
            v=S.pack(name,name,ident,i,tag)
            t['options'].append(v)
            js=dest/'records'/(v['token']+'.js')
            assert digest(js)==v['sha'] and digest(v['file'])==v['file_sha']
            r=json.loads(js.read_text().strip().split(',',1)[1][:-2])
            u=r['sensor']
            assert all(len(base64.b64decode(f['range']))==u['width']*u['height']*2 for f in r['frames'])
            if k=='crop':assert (u['width'],u['height'])==((40,30) if tag.startswith('N40') else (64,48))
        data.append(t)
    x=family('curve_hull_test','hull_983000')['scenes']
    assert x[0]['geom']==x[3]['geom'][:len(x[0]['geom'])]
    atomic(dest/'catalog.js',b'window.trials='+encode(data)+b';\n')
    print('PASS',stamp(),'two paired apertures and two optical settings')
if __name__=='__main__':prepare()

