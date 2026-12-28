#!/usr/bin/python3
"""Time-accounted replay of a fixed proposal stream with paired parameter sweeps."""
from pathlib import Path
import sys,random,math,fcntl
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
os.chdir(root)
controls='P0 A AR ARflex B C noFK noGuide H0 R2'.split()
specfile=Path('probe/laws.json')
d=Path('data/probe')
manifest=Path('manifests/probe.lock')
def setup():
    opt=read('snapshot/plan.json')['selectors']
    variants=[dict(tag=k,**opt[k]) for k in controls]
    for key,knob,left,right in [
        ('Lambda','lambda',.04,.64),('Noise','perturb',.0175,.07),
        ('Step','step',.16,.48),('Scale','scale_mm',50,200),('Top','top',2,16),
        ('Clusters','clusters',2,8),('Hazard','hazard_per_8mm',0,.14)]:
        for marker,v in (('Low',left),('High',right)):
            variants.append(dict(tag=key+marker,method='P0',custom={knob:v}))
    for mark,w in (('Low',8),('High',32)):
        variants.append(dict(tag='Grid'+mark,method='P0',custom=dict(pred_width=w,pred_height=w*3//4)))
    for i,key in enumerate('GFPQ'):
        for mark,r in (('Low',.5),('High',2)):
            w=read('baseline/config/p0.json')['policy']['w'];w[i]*=r
            variants.append(dict(tag=key+mark,method='P0',custom=dict(w=w)))
    variants+=[dict(tag='EndF',method='P0',custom={'endF':True}),dict(tag='BothF',method='P0',custom=dict(w=[0,1.5,0,0])),
               dict(tag='NoG',method='P0',custom=dict(w=[0,1.5,.12,.08])),dict(tag='Metre',method='P0',metres=True)]
    assert len({v['tag'] for v in variants})==38
    if specfile.exists():assert read(specfile)==variants
    else:dump(specfile,variants)
    return variants
def seal():
    setup()
    files=sorted([p for p in Path('probe').rglob('*') if p.is_file() and '__pycache__' not in str(p)])
    files+=list(map(Path,['snapshot/inputs.lock','archive/F01/code.lock','scripts/common.py','scripts/metrics.py',
                          'data/pose_frames/index.json','data/scenes/poses/worlds.json','docs/开题参数与分阶段耗时复算.md']))
    assert Path('probe/clocked') in files
    fixed(manifest,''.join(digest(p)+'  '+str(p)+'\n' for p in files).encode())
    print(stamp(),'profile lock',digest(manifest),len(files))
def verify():
    for line in manifest.read_text().splitlines():
        h,p=line.split('  ')
        assert digest(p)==h,p
    return digest(manifest)
def compare(before,now):
    for k in ['tick','seen','nroi','state','points','sigma','prior','stream']:assert before[k]==now[k],k
    for tag in controls:
        f=before['methods'][tag];z=now['methods'][tag]
        for k in ['attempts','valid','solved','iterations','plan']:
            assert f[k]==z[k],(tag,k,f[k],z[k])
        i=f['plan']['chosen']
        if i>=0:
            for k in ['check','score','end','order']:
                assert z[k]==f['options'][i][k],(tag,k)
        if tag=='P0':
            for a,b in [('guides','guide'),('proposals','q')]:
                assert z[a]==[r[b] for r in f['trials']]
            assert z.get('scores',[])==[r['score'] for r in f.get('options',[])]
    x,y=(now['methods'][key] for key in ['P0','Metre'])
    def diff(a,b):
        if type(a)==list:
            assert len(a)==len(b)
            return max((diff(v,w) for v,w in zip(a,b)),default=0.)
        return abs(a-b)
    p=x.get('check',{});q=y.get('check',{})
    delta={key:diff(x[key],y[key]) for key in ['guides','proposals']}
    delta.update(endpoint=x['codes']==y['codes'],pick=x.get('order',-1)==y.get('order',-1),outcome=p.get('status')==q.get('status') and p.get('gain',0)==q.get('gain',0))
    delta['scores']=diff(x.get('scores',[]),y.get('scores',[])) if delta['endpoint'] else ''
    return delta
def execute(sim,r,geo,settings):
    name=r['id']
    scene=Path('data/scenes/poses',name+'.json.gz')
    assert digest(scene)==geo[name] and digest(r['file'])==r['hash']
    world=read(scene)['scenes'][0];ref=read(r['file']);x=ref['output']
    stream=x['stream']-x['tick']*1000033
    methods=list(settings)
    random.Random(85264+stream+x['tick']+int(r['slot']=='limit')).shuffle(methods)
    start=stamp();usage=os.getloadavg()
    now=sim(dict(history=ref['history'],scene=dict(geom=world['geom']),limit=r['slot']=='limit',
                  stream=stream,timed=False,methods=methods))
    check=compare(x,now)
    assert all(p['stages']['reads'] for p in now['methods'].values())
    return dict(data=now,units=check,start=start,end=stamp(),load=usage,order=[m['tag'] for m in methods])
def run(smoke=False):
    settings=setup()
    ix=[r for r in read('data/pose_frames/index.json') if r['mode']=='count'];assert len(ix)==512
    geo={r['id']:r['hash'] for r in read('data/scenes/poses/worlds.json')}
    d.mkdir(parents=True,exist_ok=True)
    handle=(d/'running').open('a')
    fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
    random.Random(42581).shuffle(ix)
    if smoke:
        ix=[next(r for r in ix if r['slot']==stage and r['id'].startswith(t))
            for t in ['duct','matrix'] for stage in ['entry','first','middle','limit']]
        version='validation'
    else:version=verify()
    total=[];last=0.
    with Pipe('probe/clocked') as sim:
        for j,r in enumerate(ix):
            member=r['id']+'_'+r['slot'];dest=d/'parts'/(member+'.json.gz')
            key=sha(encode([version,r]));ok=dest.with_suffix('.ok')
            if not smoke and ok.exists():
                saved=read(ok);assert saved['key']==key and saved['hash']==digest(dest)
                total.append(saved)
                continue
            y=execute(sim,r,geo,settings)
            if smoke:
                print(stamp(),member,y['units'],len(y['data']['methods']),'laws',flush=True)
                continue
            dump(dest,y)
            saved=dict(key=key,id=r['id'],slot=r['slot'],file=str(dest),hash=digest(dest),source=r['hash'])
            dump(ok,saved);total.append(saved)
            with (d/'events.jsonl').open('ab') as f:f.write(encode(dict(saved,done=j+1,utc=stamp()))+b'\n')
            if time.time()-last>50:
                print(stamp(),member,j+1,'/',len(ix),flush=True);last=time.time()
    if not smoke:dump(d/'index.json',total)
    print('PASS',stamp(),len(ix),'histories and controls',len(controls))
if __name__=='__main__':
    {'smoke':lambda:run(True),'run':run,'seal':seal}[sys.argv[1]]()

