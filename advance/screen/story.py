#!/usr/bin/python3
"""Generate exact simulation data for the paired presentation."""
from selection import *
SPECS=[
 (0,'port',2,76,'新旧选向','开题法移植与短程前视'),
 (1,'port',2,68,'已有绳驱臂准则','点云总功与短程前视'),
 (2,'port',5,68,'障碍数量增至五道','强触须对照与短程前视'),
 (3,'coil',8,82,'弯管中的八根横杆','前视距离是否越长越好'),
 (7,'port',5,68,'整臂间隙修正','给下一姿态留出余量'),
 (6,'elbow',4,72,'换视后进入偏孔','入口试验的验证集'),
 (6,'far',4,72,'撤去近门','入口验证集的远孔诊断')]
def select(which):
    u,kind,n,w,label,desc=SPECS[which]
    selected=[q for q in source(*controls[u]) if q['kind']==('elbow' if kind=='far' else kind) and q['count']==n and q['width']==w and
              (q['index']==9 if kind=='far' else kind!='elbow' or q['index']<8)]
    assert len(selected)==(48 if kind=='far' else 96 if kind=='elbow' else 200)
    bins={s:[] for s in ('upper','lower','both','none')}
    for q in selected:
        a=q['outcome']=='success';b=q['reference']=='success'
        bins['both' if a and b else 'upper' if a else 'lower' if b else 'none'].append(q)
    rows=[]
    options=['upper','lower'] if kind not in ('elbow','far') else ['upper','both'] if kind=='elbow' else ['lower']
    for key in options:
        a=bins[key][0]
        rows.append(dict(**a,story=which+1,bucket=key,whole=len(selected),**{k:len(v) for k,v in bins.items()},label=label,desc=desc))
    return rows
def exact(q,tag):
    run=q['run'];s=q['set'];i=q['index'];ident=q['id']
    w=fpath(s,ident);cfg=read('data/'+run+'/run.json')
    digest1=q['sha1'] if tag==q['first'] else q['sha2']
    p=path(run,s,ident,tag)
    assert digest(p)==digest1
    mark=read(p.with_suffix('.ok'));raw=read(p)[i]
    assert mark['hash']==digest1 and mark['key']==sha(encode([digest('data/'+run+'/run.json'),s,digest(w),tag]))
    where,h=verify(cfg['version']);assert h==cfg['lock']
    g=read(w)['scenes'][i]
    task=task_request(cfg,tag,s,dict(id=ident),i,g)
    assert task['stream']==raw['stream']
    with Pipe(cfg['program'],cwd=where) as simulate:detail=simulate(dict(task,full=True))
    subset(raw,detail)
    rows=[]
    for t,x in enumerate(detail['steps']):
        validate_state(x['state'],True)
        assert 'masked' not in x and len(x['range'])==3072
        movements=[]
        for item in x.get('execution',[]):
            goal=item.get('stop',item['command'])
            validate_state(goal,True);movements.append(goal)
        if t+1<len(detail['steps']):assert movements[-1]==detail['steps'][t+1]['state']
        plan=x.get('plan',{})
        rows.append(dict(state=x['state'],path=movements,ranges=x['range'],seen=x['seen'],points=x['points'],
            feed=plan.get('ds'),trials=plan.get('trials',0),score=plan.get('score'),source=plan.get('origin'),status=plan.get('status')))
    last=rows[-1]
    end=last['path'][-1] if last['path'] else last['state']
    assert abs(raw['summary']['y']-end['tip'][1])<1.e-8
    assert raw['summary']['frames']==len(rows)
    return dict(frames=rows,summary=raw['summary'],version=cfg['version'],build=h,
            path=str(p),hash=digest1,geometry=digest(w),stream=raw['stream'],tag=tag)
def build():
    chosen=[];log=[]
    for j,spec in enumerate(SPECS):
        for pick in select(j):
            idx=len(chosen)+1
            fname=Path('data/film')/('%02d.json.gz'%idx)
            scene=family(pick['set'],pick['id'])['scenes'][pick['index']]
            ent=dict(number=idx,**pick,source=str(fname))
            token=sha(encode([digest('screen/story.py'),digest('screen/selection.py'),digest('scripts/replays.py'),pick,scene]))
            if fname.exists() and read(fname)['lock']==token:
                got=read(fname)
                assert sha(encode(got['data']))==got['hash']
                sample=got['data']
            else:
                a,b=exact(pick,pick['first']),exact(pick,pick['second'])
                assert a['stream']==b['stream'] and a['frames'][0]['ranges']==b['frames'][0]['ranges']
                assert a['frames'][0]['state']==b['frames'][0]['state']
                sample=dict(episode=ent,geom=scene['geom'],methods=[a,b],entrance=scene.get('entrance'))
                dump(fname,dict(lock=token,hash=sha(encode(sample)),data=sample))
            for method in sample['methods']:
                for t,x in enumerate(method['frames']):
                    a=x['state'];h=x['path'][-1] if x['path'] else a
                    log.append(dict(number=idx,id=pick['id'],idx=pick['index'],tag=method['tag'],t=t,feed=a['feed'],
                            camera_y=a['cam']['p'][1],y=a['tip'][1],after=h['tip'][1],delta=h['feed']-a['feed'],
                            seen=x['seen'],points=x['points'],rays=sum(v>0 for v in x['ranges']),segments=len(x['path']),
                            angles=a['max_deg'],spool=a['peak_mm'],file=method['path'],hash=method['hash']))
            print(stamp(),idx,pick['id'],pick['index'],pick['outcome'],pick['reference'],pick['upper'],pick['lower'],pick['whole'],flush=True)
            chosen.append(dict(**ent,trace=digest(fname)))
    save_csv('analysis/film/selection.csv',chosen);save_csv('analysis/film/steps.csv',log)
    print('PASS',stamp(),len(chosen),'paired examples, all states and measurements',len(log),'observations',flush=True)
if __name__=='__main__':os.chdir(root);build()
