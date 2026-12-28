#!/usr/bin/python3
"""FOV01. Freeze before generating geometries. No selection stage."""
from common_fov import *
from check_geometry import check as check_geom
from batch import task_request
DEPS=['fov-plan','curve-base','curve-final','matched']
CFG='config/'+NAME+'.json'
def seal():
    for k in DEPS:verify_lock(k)
    prior='ASK01 F01 CUR01 CUR02 CUR03'.split()
    for v in prior:verify(v)
    fixed(CFG,encode(config())+b'\n')
    files=[p for p in Path('fov').rglob('*') if p.is_file() and p.suffix!='.pyc']
    files+=[Path('archive')/v/'code.lock' for v in prior]
    files+=['manifests/'+f+'.lock' for f in DEPS]
    files+=['scripts/'+f+'.py' for f in 'common freeze metrics batch inference formal design equivalence paired_build promote replays'.split()]
    files+='analysis/curve_val/selection.json analysis/fov_smoke/control.csv'.split()
    files+='docs/中央裁切与补看方向的连续弧配对试验.md config/arm.json baseline/config/p0.json baseline/config/comparison.json curve/base.py curve/check_geometry.py audit/entry audit/arc_guard audit/confirmation.py audit/prove_arcs.py curve/generator'.split()
    files+=[CFG,'logs/fov-pilot.txt']
    assert Path(files[-1]).read_text().splitlines()[-1].startswith('PASS')
    snapshot(RULE,files)
    locks('fov',files+['archive/'+RULE+'/code.lock'])
    print('PASS',stamp(),RULE,digest('manifests/fov.lock'),flush=True)
def prepare():
    verify_lock('fov')
    a=config();assert a==read(CFG)
    spec=a['worlds'][NAME]
    assert [(k['start'],k['size']) for k in spec['design']]==[(2100000,160),(2110000,160)]
    scenes(NAME,spec);integrity(NAME);check_geom(NAME)
    locks('scenes-'+NAME,['data/scenes/'+NAME+'/'+t+'.json' for t in ['worlds','spec']])
    locks('fov-held',['manifests/fov.lock','manifests/scenes-'+NAME+'.lock','analysis/curve_geometry/'+NAME+'.csv'])
    print('PASS',stamp(),'held',digest('manifests/fov-held.lock'),flush=True)
def settings():
    for k in ['fov','fov-held','scenes-'+NAME]:verify_lock(k)
    a=config();assert a==read(CFG)
    return a['batches'][NAME]
def execute(j):
    a=settings()
    if not Path('analysis',NAME,'summary.lock.json').is_file():
        run(NAME,a,j)
        process(NAME,j)
    assert checked(NAME)['n']==76800
    cfg,index=check_all(NAME)
    assert all(cfg[k]==v for k,v in a.items())
    assert len(index)==12800 and all(digest(v['file'])==v['hash'] for v in index)
    print('PASS',stamp(),'closed loops',len(index)*6,flush=True)
def rays():
    a=settings();where,h=verify(RULE)
    rows=[]
    with Pipe(EXE,cwd=where) as sim:
        for i,(s,e) in enumerate(cases(a)):
            group=family(s,e['id'])
            key=sha(encode([h,s,e,a]))
            out=Path('review/fov_rays')/(key+'.json.gz')
            if out.exists():
                q=read(out);z=q['rows']
                assert q['key']==key and sha(encode(z))==q['hash']
            else:
                z=[]
                for j,w in enumerate(group['scenes']):
                    values=[]
                    for tag in ['W64__R4','N40__R4']:
                        args=task_request(a,tag,s,e,j,w)
                        assert set(args['scene'])=={'geom'}
                        result=sim(dict(args,full=True,one=True))
                        values.append(result['steps'][0])
                    wide,narrow=values
                    assert wide['state']==narrow['state']
                    c=np.array(wide['range']).reshape(48,64)[9:39,12:52].ravel()
                    assert np.array_equal(c,narrow['range'])
                    z.append(dict(id=e['id'],idx=j,n=len(c),seed=group['seed'],stream=args['stream'],
                                  returns=int((c>0).sum()),center_sha=sha(encode(c.tolist())),
                                  wide=wide['new'],crop=narrow['new']))
                dump(out,dict(key=key,hash=sha(encode(z)),rows=z))
            rows.extend(z)
            if (i+1)%20==0:print(stamp(),i+1,'matched initial depth',len(rows),flush=True)
    assert len(rows)==1920 and all(t['n']==1200 for t in rows)
    save_csv(Path('analysis')/NAME/'first_crop.csv',rows)
    print('PASS',stamp(),len(rows),'initial views',len(rows)*1200,'equal central distances',flush=True)
if __name__=='__main__':
    os.chdir(root)
    op=sys.argv[1]
    if op=='freeze':seal()
    elif op=='prepare':prepare()
    elif op=='run':execute(int(sys.argv[2]))
    elif op=='rays':rays()
    else:raise ValueError(op)

