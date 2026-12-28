#!/usr/bin/python3
"""Run new user-defined 60 mm simulations with the archived binaries.
Generated worlds are not drawn from the registered test partitions.
"""
import argparse,collections,contextlib,copy,csv,io,math,os,random,re,shutil,sys,tempfile
from pathlib import Path
import numpy as np
import special_replays as rep
from common import root,stamp,digest,encode,sha,read,dump,atomic,Pipe
from batch import safe,stream,task_request,fixed,resource
from freeze import verify
from metrics import save_csv
LAB=Path('review/lab')
models=dict(pcc='连续弧',joint='万向节')
ORDER=[89,234,45,278,133,190,67,256,111,212,155,300]
I=np.eye(3).tolist()
def rotated(a):
    c,s=math.cos(a),math.sin(a)
    return [[c,0.,-s],[0.,1.,0.],[s,0.,c]]
def box(x,y,z,hx,hy,hz,angle=0.,tag='panel'):
    r=rotated(angle)
    c=(np.array([x,y,z])@np.asarray(r)).tolist()
    return dict(c=c,h=[hx,hy,hz],r=r,tag=tag,radius=0)
def plate(y,width,dx,dz,angle):
    # Four true solids with a square inner aperture. The geometry, not the
    # occupancy resolution, sets the plate thickness at 4 mm.
    a=width/2;b=270;l=(b-a)/2
    for sign in [-1,1]:
        yield box(dx+sign*(a+l),y,dz,l,2,b,angle)
        yield box(dx,y,dz+sign*(a+l),a,2,l,angle)
def create(kind,seed,n,width,offset,roll):
    gen=random.Random(seed)
    items=[];features=[]
    if kind=='ribs':
        # Side length of the unoccupied duct, before the rods intrude.
        a=width/2
        for sign in (-1,1):
            items+=[box(sign*(a+5),222,0,5,218,a+10,tag='wall'),
                    box(0,222,sign*(a+5),a,218,5,tag='wall')]
    phase=gen.uniform(-math.pi,math.pi)
    for i,y in enumerate(ORDER[:n]):
        y+=gen.uniform(-3,3)
        roll0=math.radians(roll)*gen.uniform(-1,1)
        v=phase+y/89+gen.uniform(-.65,.65)
        d=offset*gen.uniform(.48,1)
        if kind=='plates':
            x,z=d*math.cos(v),d*math.sin(v)
            items.extend(plate(y,width,x,z,roll0))
            features.append(dict(y=y,local_center=[x,z],roll=roll0))
        else:
            side=gen.randrange(4)*math.pi/2;theta=side+roll0
            r=gen.uniform(3.,6.5)
            a=width/2
            end=np.array([[a-d+r,y,-1.6*a],[a-d+r,y,1.6*a]])@np.asarray(rotated(theta))
            items.append(dict(c=end[0].tolist(),h=end[1].tolist(),r=I,radius=r,tag='cross'))
            features.append(dict(y=y,depth=d,angle=theta,radius=r))
    # A distant wall supplies finite measurements without enclosing rear space.
    items.append(box(0,448,0,265,4,265,tag='back'))
    return dict(kind=kind,n=n,width=width,seed=seed,offset=offset,roll=roll,geom=items,features=features)
def check_world(scene):
    g=scene.get('geom')
    if not isinstance(g,list) or len(g)>300:raise ValueError('geom 应为不超过 300 个实体的列表')
    def vec(a):
        if type(a)!=list or len(a)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>10000 for v in a):
            raise ValueError('坐标、尺寸、旋转列应为有限三维向量，坐标绝对值不超过 10 m')
    for i,obj in enumerate(g):
        if not isinstance(obj,dict) or set(obj)-set('r c h radius tag'.split()):raise ValueError('未知几何字段 '+str(i))
        vec(obj.get('c'));vec(obj.get('h'))
        r=obj.setdefault('r',I)
        if not isinstance(r,list) or len(r)!=3:raise ValueError('r 应列出局部三个坐标轴')
        for v in r:vec(v)
        if np.linalg.norm(np.asarray(r)@np.transpose(r)-np.eye(3))>1.e-9 or np.linalg.det(r)<0:raise ValueError('r 须为右手正交基')
        radius=obj.setdefault('radius',0)
        if type(radius) not in (float,int) or not 0<=radius<=1000:raise ValueError('radius 应在 0–1000 mm 内')
        if radius==0 and min(obj['h'])<=0:raise ValueError('长方体半边长须均为正数')
        if not re.fullmatch(r'[\w.-]{1,48}',obj.setdefault('tag','obstacle')):raise ValueError('tag 限制为汉字、字母、数字、短横线、下划线或点')
    return scene
def make_cases(a):
    if a.geometry:
        loaded=read(a.geometry)
        if not isinstance(loaded,dict) or 'geom' not in loaded:raise ValueError('自定义文件需包含 geom 列表')
        return [check_world(dict(kind='imported',n=-1,width=-1,seed=a.seed,geom=loaded['geom']))]
    result=[]
    for n in a.counts:
        if not 0<=n<=len(ORDER):raise ValueError('障碍数应在 0–12 之间')
        for width in a.widths:
            if not 24<=width<=200:raise ValueError('宽度应在 24–200 mm 之间')
            result.append(check_world(create(a.family,a.seed,n,width,a.offset,a.roll)))
    if not 1<=len(result)<=32 or len({(x['n'],x['width']) for x in result})!=len(result):raise ValueError('要求 1–32 个不重复的组合')
    return result
def choices():
    # Read only the method parameters. Never use prior outcomes to generate
    # or pre-screen the new trial. Multiple programs share the motion monitor.
    out={}
    for model,keys in [('pcc',['curve_dev','curve_sight_dev','curve_look_dev','curve_nav','workarc_test','shift',
                              'curve_transit_dev','curve_junction_dev','curve_area','curve_plane','curve_retreat_val',
                              'curve_hull_test','curve_cross','curve_transit_test']),
                       ('joint',['confirm','comparison','stop_val','nav','goal'])]:
        out[model]={}
        for key in keys:
            path=Path('data',key,'run.json')
            if not path.is_file():continue
            cfg=read(path)
            for t,v in cfg['methods'].items():
                if t not in out[model]:
                    out[model][t]=(key,cfg)
    return out
def methods(args,opts):
    selected=[];both=args.model=='both'
    use=list(models) if both else [args.model]
    pool=args.methods or ['R2','TBSc','Contour','R4','Q8']
    for tag in pool:
        for m in use:
            if ':' in tag:
                kind,k=tag.split(':',1)
                if kind not in use:raise ValueError('方法指定的本体不在 --model 范围内')
                if m!=kind:continue
            else:k=tag
            if k not in opts[m]:raise ValueError('%s 不支持 %s。执行 ./research.sh lab --list 查看可用方法。'%(models[m],k))
            display=(('Arc_' if m=='pcc' else 'UJ_') if both else '')+k
            run,cfg=opts[m][k]
            selected.append((display,m,k,run,cfg))
    if len({i[0] for i in selected})!=len(selected):raise ValueError('方法重复')
    return selected
def recipe(m):
    display,model,tag,k,cfg=m
    return dict(label=display,model=model,tag=tag,parameter_source=k,configuration=digest(Path('data',k,'run.json')),
                version=cfg['version'],lock=cfg['lock'],executable=cfg.get('program','bin/sim'),
                method=cfg['methods'][tag],options=cfg.get('options',{}))
def cpu_call(pipe,ask):
    out=pipe(ask)
    if 'steps' not in out:raise ValueError('仿真拒绝输入 '+str(out)[:200])
    return out


def view_core(folder):
    for k in 'viewer.css view.js index.html pair.js pair.css pair.html'.split():
        s=Path('viewer',k).read_text()
        s=s.replace('<a href="choices.html">单步检验 ↗</a>','').replace('<a href="../index.html">实验报告 ↗</a>','<a href="summary.csv">结果表 ↗</a>')
        s=s.replace('离线仿真回放 · 深度观测与全臂运动','独立试跑 · 未纳入论文统计')
        atomic(folder/k,s.encode())
    atomic(folder/'adhoc.js',b'window.extraTrial=null;\n')
def play(folder,caseid,i,scene,item,sim,source,stream0):
    label,model,k,run,cfg=item
    ask=task_request(cfg,k,'lab',dict(id=caseid),i,scene)
    ask['stream']=stream0
    assert set(ask['scene'])=={'geom'} and 'override' not in ask.get('policy',{})
    assert not ask.get('override',{}).get('sensor')
    base=folder/'raw'/caseid
    key=sha(encode([ask,cfg['version'],cfg['lock']]))
    p=base/(label+'.json.gz');detailed=base/(label+'.full.json.gz')
    commit=base/(label+'.ok')
    if commit.is_file():
        h=read(commit)
        if h!={'key':key,'raw':digest(p),'full':digest(detailed)}:raise ValueError('已有记录与当前参数不符 '+str(commit))
        result=read(p);detail=read(detailed)
    else:
        result=cpu_call(sim,ask)
        detail=cpu_call(sim,dict(ask,full=True))
        rep.validate(result);rep.validate(detail);rep.subset(result,detail)
        dump(p,result);dump(detailed,detail)
        dump(commit,dict(key=key,raw=digest(p),full=digest(detailed)))
    first=detail['steps'][0]
    assert result['stream']==stream0 and ('arc' in first['state'])==(model=='pcc')
    s=result['summary'];gain=(s['roi_after']-s['roi_init'])/s['roi_total']
    q=dict(run='lab',set='自定义',id=caseid,idx=i,method=label,arm=rep.real['arm'],sensor=rep.grid,
        task=rep.real['task'],overrides=ask.get('override',{}),kind='pcc' if model=='pcc' else 'uj',
        world=scene['geom'],n=scene['n'],width=scene['width'],source=str(p.relative_to(folder)),hash=digest(p),
        geometry=digest(source),version=cfg['version'],settings=ask['policy'])
    info=rep.generate_trace(caseid+'_'+label,q,result,detail)
    row=dict(scene=caseid,model=model,tag=k,obstacles=scene['n'],width_mm=scene['width'],status=s['status'],
        success=s['success'],risk=int(s['status'] in ('contact','uncertified')),y_mm=s['y'],gain_pp=100*gain,
        q_rad=s['q_motion'],cables_mm=s['sum_abs_spool'],peak_deg=s['max_deg'],spool_mm=s['max_spool'],
        frames=s['frames'],feed=s['feed'],looks=s['looks'],stream=stream0,raw=info['file'],sha=info['file_sha'])
    print('%-8s %-6s %-16s %-16s y=%7.2f mm  ROI=+%6.2f pp'%(caseid,model,k,s['status'],s['y'],100*gain),flush=True)
    return info,row,sha(encode([first['range'],first['free'],first['hit']]))
def run(args,opts):
    worlds=make_cases(args);use=methods(args,opts)
    LAB.mkdir(exist_ok=True,parents=True)
    if args.name:
        folder=LAB/safe(args.name)
        if folder.is_symlink() or (folder.exists() and not (folder/'experiment.json').is_file()):
            raise ValueError('该目录已占用，请另选 --name')
        folder.mkdir(exist_ok=True)
    else:folder=Path(tempfile.mkdtemp(prefix='sim_',dir=LAB))
    print('路径',folder,flush=True)
    spec=dict(software=digest(__file__),study='supplement only',parameter_seed=args.seed,worlds=worlds,policies=[recipe(k) for k in use])
    fixed(folder/'experiment.json',encode(spec)+b'\n')
    rep.viewroot=folder
    view_core(folder)
    summary=[];entries=[]
    with contextlib.ExitStack() as stack:
        pipes={}
        for _,_,_,_,cfg in use:
            key=cfg['version'],cfg.get('program','bin/sim')
            if key not in pipes:
                base,lock=verify(key[0]);assert lock==cfg['lock'] and read(base/'config/arm.json')==rep.real
                pipes[key]=stack.enter_context(Pipe(key[1],cwd=base))
        for ix,scene in enumerate(worlds):
            resource()
            cid='trial%02d'%(1+ix)
            sp=folder/'raw'/cid/'world.json'
            fixed(sp,encode(scene)+b'\n')
            same={}
            # One stream per family, identical across all widths and counts too.
            stream0=stream(558381,'custom_'+str(args.seed),0)
            info=[]
            for m in use:
                c=m[-1];exe=c['version'],c.get('program','bin/sim')
                r,row,lens=play(folder,cid,ix,scene,m,pipes[exe],sp,stream0)
                assert same.setdefault(m[1],lens)==lens,(m[1],cid,'different first frames')
                info.append(r);summary.append(row)
            title={'imported':'导入几何','plates':'错位方孔','ribs':'横管侵入'}[scene['kind']]
            if scene['n']>=0:title+=' · %d 件 · %g mm'%(scene['n'],scene['width'])
            entries.append(dict(group='用户试跑',key=cid,title=title,set='lab',id=cid,index=ix,tick=0,start=info[0]['method'],
                              n=scene['n'],width=scene['width'],options=info))
            dump(folder/'catalog.json',entries)
            atomic(folder/'catalog.js',b'window.trials='+encode(entries)+b';\n')
            save_csv(folder/'summary.csv',summary)
    files=sorted(f for f in folder.rglob('*') if f.is_file() and f.name!='hashes.sha256')
    atomic(folder/'hashes.sha256',''.join(digest(p)+'  '+str(p.relative_to(folder))+'\n' for p in files).encode())
    print('已核对精简与完整记录、首帧、正解、地图和新增量。自定义试跑不计入论文统计。')
    print((root/folder/'index.html').as_uri())
    if len(use)>1:print((root/folder/'pair.html').as_uri()+'?left='+use[0][0]+'&right='+use[1][0]+'&jump=fork&view=tip')
def main():
    os.chdir(root)
    parser=argparse.ArgumentParser(description='以归档控制器运行新几何，生成本地三维回放。样本与正式结果分开。')
    parser.add_argument('--model',choices=['pcc','joint','both'],default='pcc',help='连续弧、万向节或同时比较')
    parser.add_argument('--family',choices=['plates','ribs'],default='plates',help='错位方孔或横管侵入')
    parser.add_argument('--counts',nargs='+',type=int,default=[5],help='障碍数量，0 至 12，采用嵌套障碍')
    parser.add_argument('--widths',nargs='+',type=float,default=[76.],help='方孔边长或横管侵入前的方管宽度，mm')
    parser.add_argument('--offset',type=float,default=15.,help='孔心偏置或横管侵入的幅值上限，mm')
    parser.add_argument('--roll',type=float,default=17.,help='孔板或横杆绕推进轴旋转的附加范围，度')
    parser.add_argument('--seed',type=int,default=40102,help='场景随机种子')
    parser.add_argument('--methods',nargs='+',help='方法名，如 R2 R4 TBSc，或 pcc:Dual joint:P0')
    parser.add_argument('--name',help='输出到 review/lab/名称，同参数与程序的完整记录可复用')
    parser.add_argument('--geometry',type=Path,help='读取含 geom 数组的自定义 JSON 或 JSON.GZ，代替内置场景')
    parser.add_argument('--list',action='store_true',help='列出本体支持的已冻结配置')
    args=parser.parse_args()
    opts=choices()
    if args.list:
        for k in models:print(k,models[k],*sorted(opts[k]))
        return
    if not (0<=args.seed<2**31 and 0<=args.offset<=100 and 0<=args.roll<=180):parser.error('种子、偏心或旋转角超出范围')
    try:run(args,opts)
    except (RuntimeError,ValueError,OSError,TypeError,KeyError) as e:parser.error(str(e))
if __name__=='__main__':main()

