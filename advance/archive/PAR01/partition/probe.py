#!/usr/bin/python3
"""Offline 2x2 intervention. No change to the planners. Test the sensor and
collision effects of nested rigid panels separately on an original stream."""
from pathlib import Path
import sys,os,fcntl
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'curve'))
from base import *
from paired_build import without_time
from structure import render
from contextlib import ExitStack
here=Path('data/partition')
out=Path('analysis/partition')
rules='R2 TBSc Contour Q8 Swap'.split()
widths=[70,80,94,112]
designs={'A':(0,0),'B':(1,0),'C':(0,1),'D':(1,1)} # physical, optical
def adapter():
    render()
    f01=verify('F01')[0]
    for f in list(Path('src').glob('*.hpp'))+list(Path('baseline').glob('*.hpp')):
        if (f01/f).is_file():assert digest(f)==digest(f01/f),f
    verify_lock('final-inputs')
def base_tables():
    def settings(name):
        return read('config/'+name+'.json')['batches'][name]['methods']
    p=settings('confirm');p.update(settings('opening'))
    assert all(not p[k].get('options') for k in rules)
    return {k:p[k] for k in rules}
def inputs():
    subjects={x['id']:x for x in keys('test') if x['id'].startswith('matrix_')}
    assert list(sorted(subjects))==['matrix_'+str(510000+i) for i in range(200)]
    origins={}
    for run in ('confirm','opening'):
        for row in read('data/'+run+'/index.json'):
            k=row['id'],row['tag']
            if k[0] in subjects and k[1] in rules:
                assert row['set']=='test' and k not in origins
                origins[k]=row
    assert len(origins)==1000
    return subjects,origins
def groups():
    for i in range(200):yield 'matrix_'+str(510000+i)
    yield 'pair'
def context(name,base,records):
    short=name=='pair'
    ident='matrix_510144' if short else name
    w=family('test',ident)
    assert digest(fpath('test',ident))==base[ident]['hash']
    assert w['type']=='matrix'
    blocks={}
    for k in (('R2','Swap') if short else rules):
        r=records[ident,k]
        assert r['hash']==digest(r['file'])
        blocks[k]=read(r['file'])
    for i in ([1] if short else range(4)):
        j=i+(4 if short else 12)
        thin,thick=w['scenes'][i],w['scenes'][j]
        assert thin['width']==thick['width']==widths[i]
        assert thin['n']==1 and thick['n']==(2 if short else 6)
        assert thin['geom']==thick['geom'][:len(thin['geom'])]
        assert len(geom:=thick['geom'])-len(thin['geom'])==4*(thick['n']-1)
        for p in ([i,j] if short else [i]):
            stream_id=blocks['R2'][p]['stream']
            for tag,raw in blocks.items():
                assert raw[p]['stream']==stream_id and raw[i]['stream']==blocks['R2'][i]['stream'] and raw[j]['stream']==blocks['R2'][j]['stream']
                info=dict(name=name,id=ident,width=widths[i],tag=tag,i=i,j=j,source=p,stream=stream_id,
                          original=records[ident,tag]['hash'],geometry=base[ident]['hash'])
                yield info,(thin,thick),(raw[i],raw[j])
def crossed(sim,pair,rule,seed):
    z={}
    for k,(env,opt) in designs.items():
        x=sim(request(pair[env],rule,seed,render=dict(geom=pair[opt]['geom'])))
        validate(x)
        assert x['stream']==seed and x['method']==rule
        z[k]=x
    return z
def command(u):
    p=u.get('plan',{})
    return [p.get('status'),p.get('extra',{}).get('slot'),p.get('bridges'),[x['command'] for x in u.get('execution',[])]]
def prefix(thin,dense):
    # Same sensing and recurrence. A step that terminates early is permitted
    # to omit further planned edges. No change to anything before execution.
    a,b=thin['steps'],dense['steps']
    for i,(p,q) in enumerate(zip(a,b)):
        for key in ('state','observation','seen','points','new','plan'):
            assert p.get(key)==q.get(key),(key,i)
        u,v=p.get('execution',[]),q.get('execution',[])
        for x,y in zip(u,v):
            assert x['command']==y['command']
            if 'stop' in x or 'stop' in y:
                assert ('stop' not in x or i+1==len(a)) and ('stop' not in y or i+1==len(b))
                return i
        assert len(u)==len(v)
    assert len(a)==len(b) and thin['summary']['status']==dense['summary']['status']
    return -1
def guard(check,pair,z):
    verified={}
    for phys in (0,1):
        labels=[k for k,s in designs.items() if s[0]==phys]
        items=[dict(summary=z[k]['summary'],steps=[dict(state=a['state'],execution=a.get('execution',[])) for a in z[k]['steps']]) for k in labels]
        resp=check(dict(geom=pair[phys]['geom'],items=items))
        assert len(resp)==len(items)
        for k,m,r in zip(labels,items,resp):
            st=m['summary']['status']
            assert r['contact']==int(st=='contact') and r['uncertified']==int(st=='uncertified')
            assert not r['unproved'] or not m['summary']['success']
            verified[k]=r
    return verified
def test():
    adapter()
    values=base_tables()
    n=0
    with Pipe('partition/sim') as sim, Pipe('audit/guard') as chk, Pipe() as normal, Pipe('opening/rigid') as second:
        for num in range(2):
            x=family('dev','matrix_'+str(210000+num))['scenes']
            for i in [0,3]:
                pair=x[i],x[i+12]
                assert pair[1]['geom'][:len(pair[0]['geom'])]==pair[0]['geom']
                for tag,rule in values.items():
                    seed=2210+num*20+i
                    z=crossed(sim,pair,rule,seed)
                    for m,key in enumerate('AD'):
                        ctrl=(second if tag=='Swap' else normal)(request(pair[m],rule,seed))
                        assert without_time(z[key])==without_time(ctrl),(tag,i,m)
                    prefix(z['A'],z['B']);prefix(z['C'],z['D'])
                    guard(chk,pair,z);n+=4
                    print(stamp(),'dev',num,i,tag,n,flush=True)
    print('PASS',stamp(),n,'development runs',n//2,'matched archives',n//2,'fixed-sensing prefixes',flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='test':test()

