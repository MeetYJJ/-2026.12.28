#!/usr/bin/python3
"""Build the silent MP4 from verified, full-resolution ranges, preserving timestamps by frame index."""
from synthesis import *
from metrics import get_csv,save_csv
import shutil,argparse,contextlib
FR=24
HOLD=22
STRIDE=12
FINISH=35
master='蛇形臂主动选向_双方法回放.mp4'
def home():
    pic=QImage(W,H,QImage.Format_ARGB32);pic.fill(QColor(BASE));p=QPainter(pic)
    p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform)
    return pic,p
def start(shot):
    pic,p=home()
    try:
        text(p,88,96,'末端视觉    /    三维仿真记录',28,TEAL,True)
        text(p,86,210,'蛇形臂在狭窄通道中如何选向',62,INK,True)
        text(p,90,288,'五段常曲率弯曲     ·     总长 500 mm     ·     直径 60 mm     ·     合偏折上限 25°',28,PALE)
        preview=shot.frame(.48*shot.span)
        p.drawImage(QRectF(82,359,1422,316),preview,QRectF(38,128,1524,338))
        text(p,93,752,'13 组成对回放',29,TEAL,True)
        text(p,433,752,'同一场景与初态，每种方法独立观测，逐步对齐。',28,INK)
        text(p,93,815,'复核视角',29,AMBER,True)
        text(p,433,815,'选向器从 64 × 48 测距和历史地图了解环境。左侧剖面显示隐藏几何。',27,INK,False,1119)
        text(p,93,891,'播放节奏按观测次数编排，不能用于判断实际运动速度。所有演示均由冻结的仿真日志重放。',21,PALE)
    finally:p.end()
    return pic
def finish(rows):
    pic,p=home()
    try:
        text(p,74,88,'完整工况中的抵达次数',47,INK,True)
        text(p,76,148,'每类各取首个相应结局用于重放。下表包含这些工况的所有变体，数量不代表独立母场景数。',23,PALE)
        headers=['重放','上方 / 下方','工况','总数','仅上方','仅下方','均抵达','均未抵达']
        x=[77,216,545,905,1022,1150,1274,1400]
        for i,h in enumerate(headers):text(p,x[i],229,h,22,TEAL,True)
        for j,u in enumerate(rows[::2]):
            y=300+j*72
            if j%2==0:tile(p,61,y-45,1484,65,FIELD,8)
            i=int(u['number']);n=int(u['count']);w=int(float(u['width']))
            cond=['两板  76 mm','两板  68 mm','五板  68 mm','八杆  82 mm 弯管','五板  68 mm','含近门的四块远板','仅四块远板'][j]
            def legend(t):
                return 'R2' if t=='Active' else t
            vals=[('%02d–%02d'%(i,i+1)) if i<13 else '13',legend(u['first'])+' / '+legend(u['second']),cond,
                  u['whole'],u['upper'],u['lower'],u['both'],u['none']]
            assert int(u['whole'])==sum(map(int,vals[4:]))
            for k,h in enumerate(vals):text(p,x[k],y,h,24,TEAL if k==4 else BLUE if k==5 else INK,k in [4,5],(x+[1560])[k+1]-x[k]-4)
        text(p,78,824,'第 11 至 13 例为入口验证集演示。第 13 例撤去近门，单列为诊断条件。',22,AMBER)
        text(p,78,880,'原始索引见 analysis/film/selection.csv。完整估计、置信区间与风险结果见实验章节。',22,PALE)
    finally:p.end()
    return pic
def describe(path,frames=None,count=False):
    args=['ffprobe','-v','error','-of','json','-show_streams','-show_chapters']
    if count:args+=['-count_frames']
    r=json.loads(subprocess.check_output(args+[str(path)]))
    assert len(r['streams'])==1
    v=r['streams'][0];assert v['codec_name']=='h264' and v['width']==W and v['height']==H
    assert v['avg_frame_rate']==str(FR)+'/1'
    if frames is not None:
        assert int(v['nb_frames'])==frames
        if count:assert int(v['nb_read_frames'])==frames
    return v,r['chapters']
def commit(folder,key,token,render):
    ok=folder/(key+'.json');movie=folder/(key+'.mp4')
    if ok.exists():
        m=read(ok)
        if m['key']==token and movie.exists() and m['hash']==digest(movie):
            describe(movie,m['frames'])
            print(stamp(),key,'checked',m['frames'],flush=True)
            return m
    tmp=folder/(key+'-part.mp4')
    args=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgra','-s','%dx%d'%(W,H),
           '-r',str(FR),'-i','pipe:0','-an','-vcodec','libx264','-threads','2','-pix_fmt','yuv420p',
           '-vf','scale=out_color_matrix=bt709:out_range=tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
           '-preset','veryfast','-crf','16','-g','48','-sc_threshold','0','-movflags','+faststart','-video_track_timescale','24000',str(tmp)]
    n=0;when=time.monotonic()
    with subprocess.Popen(args,stdin=subprocess.PIPE) as ff:
        for pic,copies in render():
            assert pic.width()==W and pic.height()==H and pic.bytesPerLine()==4*W
            pixels=pic.constBits().asstring(4*W*H)
            for _ in range(copies):
                ff.stdin.write(pixels)
                n+=1
            if time.monotonic()-when>45:
                print(stamp(),key,n,'frames',flush=True);when=time.monotonic()
        ff.stdin.close();assert ff.wait()==0
    describe(tmp,n)
    os.replace(tmp,movie)
    receipt=dict(key=token,hash=digest(movie),frames=n)
    dump(ok,receipt)
    print('PASS',stamp(),key,n,'frames',flush=True)
    return receipt
def render_pair(q,mult,folder):
    n=int(q['number'])
    shot=Shot(n,mult)
    yield shot.frame(0.),HOLD
    for k in range(shot.span*STRIDE):
        t=k/STRIDE;picture=shot.frame(t)
        if k==int(shot.span*STRIDE*.52):
            assert picture.save(str(folder/('%02d.png'%n)),'png')
        yield picture,1
    yield shot.frame(shot.span+.05),FINISH
def version():
    return {p:digest(p) for p in ['analysis/film/selection.csv','screen/produce.py','screen/story.py','screen/selection.py','screen/synthesis.py',
     'screen/layer.cpp','screen/layer.so','screen/Makefile','scripts/replays.py','studio/scene.py','studio/brush.cpp']}
def produce(dir0,mult,just):
    out=Path(dir0)
    src=version();folder=out/'clips';folder.mkdir(parents=True,exist_ok=True)
    data=list(get_csv('analysis/film/selection.csv'))
    assert len(data)==13
    series=[];frame=0
    for n in range(15):
        if just and n not in just:continue
        r=None
        if n==0:fn=lambda:[(start(Shot(7,mult)),5*FR)];label='同场景独立观测'
        elif n==14:fn=lambda:[(finish(data),9*FR)];label='完整工况计数'
        else:
            r=data[n-1];assert int(r['number'])==n and digest(r['source'])==r['trace']
            fn=lambda:render_pair(r,mult,folder)
            label='%02d  %s  %s [%s]'%(n,r['label'],r['id'],r['index'])
        key='%02d'%n
        proof=sha(encode([src,r,mult,n]))
        receipt=commit(folder,key,proof,fn)
        series.append(dict(index=n,start=frame,end=frame+receipt['frames'],key=key,title=label,**{'hash':receipt['hash']}))
        frame+=receipt['frames']
    if just:return
    table=''.join("file '"+r['key']+".mp4'\n" for r in series)
    atomic(folder/'list.ffconcat',('ffconcat version 1.0\n'+table).encode())
    chapters=';FFMETADATA1\n'+'title=蛇形臂主动选向的双方法回放\n'
    chapters+=''.join('[CHAPTER]\nTIMEBASE=1/24000\nSTART=%d\nEND=%d\ntitle=%s\n'%(r['start']*1000,r['end']*1000,r['title']) for r in series)
    atomic(folder/'sections.txt',chapters.encode())
    # The concat demuxer reports fractional durations in microseconds.
    dest=out/master
    temp=out/'joined.mp4'
    subprocess.run(['ffmpeg','-y','-nostdin','-loglevel','error','-safe','1','-f','concat','-i',str(folder/'list.ffconcat'),
      '-i',str(folder/'sections.txt'),'-map','0:v:0','-map_metadata','1','-map_chapters','1','-c','copy','-movflags','+faststart',str(temp)],check=True)
    # A timed text bookmark track may be inserted by the MP4 muxer.
    probe=['ffprobe','-v','error','-of','json','-show_streams','-show_chapters',str(temp)]
    v=json.loads(subprocess.check_output(probe))
    assert [t['codec_type'] for t in v['streams']].count('video')==1
    assert all(t['codec_type'] in ('video','data') for t in v['streams'])
    vid=next(i for i in v['streams'] if i['codec_type']=='video')
    assert int(vid['nb_frames'])==frame and abs(float(vid['duration'])-frame/FR)<.005
    assert len(v['chapters'])==15
    assert all(abs(float(i['start_time'])-j['start']/FR)<.002 for i,j in zip(v['chapters'],series))
    os.replace(temp,dest);save_csv(out/'chapters.csv',series)
    dump(out/'film.json',dict(sources=src,frames=frame,rate=FR,mult=mult,chapters=series,master=master,hash=digest(dest)))
    print('PASS',stamp(),dest,frame,'frames',frame/FR,'s',digest(dest),flush=True)
if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--out',default='review/film')
    arg.add_argument('--release',action='store_true')
    arg.add_argument('--scale',type=int,choices=(1,2),default=2)
    arg.add_argument('--only',type=int,nargs='+')
    a=arg.parse_args()
    if a.release:
        assert not Path('manifests/delivery.sha256').exists() and a.scale==2
        a.out='film'
    else:assert (root/'review') in Path(a.out).resolve().parents
    app=boot()
    produce(a.out,a.scale,a.only)
