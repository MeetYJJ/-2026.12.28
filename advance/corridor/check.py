#!/usr/bin/python3
from laws import *
from examples import examples
from tests import prefix,plain
def verify_gates():
    examples()
    walls=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
    count=full=pairs=identity=blind=stops=0
    with Pipe(exe) as pi,Pipe('workarc/sim') as src,Pipe('bin/unfiltered') as maker:
        for k in ['Dense','Line','Arc','Ray']:
            s=laws(k)
            for i in range(3):
                w=maker(dict(type='plain',seed=8180+i))['scenes'][(7*i+2)%16]
                row={}
                for label in ['R2',*controls,*algos]+['G'+t for t in controls]:
                    t=task_request(s,label,'unit',dict(id='plain_'+str(i)),0,w)
                    o=pi(t);validate(o);count+=1;row[label]=o
                    if label not in s['gates']:
                        orig=src(t)
                        assert plain(orig)==plain(o)
                        identity+=1
                    else:
                        before=row[s['gates'][label]]
                        stop=prefix(before,o,deep=False);stops+=int(bool(stop));pairs+=1
                        if stop:assert stop==t['policy']['rule']
                        if label=='Ray':
                            b=src(t)
                            assert len(b['steps'])==len(o['steps'])
                            for step in o['steps']:
                                z=step.get('plan',{}).get('extra',{})
                                if z:z.pop('gate',None)
                            assert plain(b)==plain(o)
                            identity+=1
                    if i==0:
                        check=pi(dict(t,full=True))
                        assert plain(check['summary'])==plain(o['summary']);full+=1
                for a,b in [('Ray','Dense'),('Ray','Line'),('Line','Arc')]:
                    x,y=row[a],row[b]
                    if y['summary']['status']=='stuck':
                        assert x['summary']['status']=='stuck' and len(x['steps'])<=len(y['steps'])
            hidden=walls['geom']+[dict(c=[1,260,1],h=[25,8,20],r=[[1,0,0],[0,1,0],[0,0,1]],tag='blind',radius=0)]
            for label in s['methods']:
                t=task_request(s,label,'unit',dict(id='plain_22'),0,walls)
                f=pi(dict(t,one=True,full=True));g=pi(dict(t,scene=dict(geom=hidden),one=True,full=True))
                assert f['steps'][0]['seen']==g['steps'][0]['seen']==0
                assert plain(f)==plain(g);blind+=1
    assert 0<stops<pairs
    print('PASS',stamp(),count,'episodes',full,'expanded',pairs,'prefixes',stops,'early',identity,'archived identical',blind,'hidden checks',flush=True)
if __name__=='__main__':
    os.chdir(root)
    verify_gates()
