#!/usr/bin/python3
"""Measured RGB-D and 3-D geometry for an offline presentation. No solver calls."""
import sys,os,math,ctypes as C,subprocess
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('scripts','studio')]
from common import *
from replays import fk
import numpy as np
from scene import scan,RAMP,pen,font,poly
from PyQt5.QtCore import Qt,QPointF,QRectF
from PyQt5.QtGui import QImage,QColor,QPainter,QLinearGradient,QFontMetrics
from PyQt5.QtWidgets import QApplication
os.chdir(root)
def lib():
    target=Path('screen/layer.so')
    if not target.exists() or any(Path(x).stat().st_mtime>target.stat().st_mtime for x in ('screen/layer.cpp','studio/brush.cpp')):
        subprocess.run(['make','-C','screen'],check=True)
    f=C.CDLL(str(target))
    P=C.c_void_p;I=C.c_int;D=C.c_double
    for k,ts in [('film_world',[P,P,I,I,P,D,P,I]),('snake_render',[P,P,I,I,P,I,D]),('film_merge',[P,P,I,I,P,P])]:
        fun=getattr(f,k);fun.argtypes=ts;fun.restype=I
    return f
engine=lib()
INK='#ecf6ff';PALE='#abc2d6';DIM='#7f9bb6';TEAL='#52e5cd';AMBER='#ffc781';FAIL='#ff977f';GRAY='#aec0cf'
BASE='#081727';FIELD='#102337';LINE='#294257';BLUE='#87beff'
NAMES={'R2':'R2   短程前视','Active':'R2   短程前视','P0':'P0   开题法移植','TBSc':'TBSc   触须评分','Dual':'Dual   双距离前视',
       'VisualWork':'VisualWork   视觉目标总功','Area':'Area   整臂间隙扣分','U5':'U5   粗分层与短程前视','D1':'D1   细分层与双距离前视'}
STATUS=dict(success='抵达',contact='执行遇阻',uncertified='区间未证',budget='帧数用尽',no_endpoint='无合规端点',
            feed_cap='行程耗尽',stuck='主动停止',path_budget='路径预算用尽',no_direction='未找到方向',no_reference='无参考位姿')
W,H=1600,960
def text(p,x,y,s,size,color=INK,bold=False,limit=0):
    p.setFont(font(size,bold));p.setPen(QColor(color))
    if limit:assert QFontMetrics(p.font()).horizontalAdvance(str(s))<=limit,(str(s),limit)
    p.drawText(QPointF(x,y),str(s))
def tile(p,x,y,w,h,c,r=12):
    p.setPen(Qt.NoPen);p.setBrush(QColor(c));p.drawRoundedRect(QRectF(x,y,w,h),r,r)
def dot(p,x,y,r,c):
    p.setPen(Qt.NoPen);p.setBrush(QColor(c));p.drawEllipse(QPointF(x,y),r,r)
def drawline(p,x,y,u,v,c=LINE,width=1,style=Qt.SolidLine):
    p.setPen(pen(c,width,style));p.drawLine(QPointF(x,y),QPointF(u,v))
def ramp(p,x,y,w):
    g=QLinearGradient(x,y,x+w,y)
    for k,c in enumerate(RAMP):
        g.setColorAt(k/(len(RAMP)-1),QColor(*c.tolist()))
    p.fillRect(QRectF(x,y,w,7),g)
def interpolate(frame,f):
    path=frame['path']
    if not path:return frame['state']
    if f<=0:return frame['state']
    if f>=1:return path[-1]
    i=min(int(f*len(path)),len(path)-1);a,b=(path[i-1] if i else frame['state']),path[i]
    v=f*len(path)-i
    q=(1-v)*np.asarray(a['q'])+v*np.asarray(b['q'])
    s=(1-v)*a['feed']+v*b['feed']
    geom,line,o,d,up,l=fk(q,s,True)
    return dict(tip=geom[-1],arc=line,q=q,cam=dict(p=o,f=d,up=up),feed=s,peak_mm=abs(l).max(),
                max_deg=np.degrees(np.max(np.linalg.norm(q.reshape(-1,2),axis=1))))
def info(method,t):
    frames=method['frames'];n=len(frames)
    j=max(0,min(n-1,int(t)));row=frames[j]
    # Reserve the first 1/6 of each interval to show the measured pose.
    f=min(1.,max(0.,(t-j)*1.2-.2))
    end=j==n-1 and (not row['path'] or f>=1)
    u=interpolate(row,f);track=frames[:j+1]
    return row,u,track,end
def rangeview(row):
    z,_,_=scan(row['ranges'],row['state']['cam'])
    v=np.ascontiguousarray(z)
    return QImage(v.data,64,48,64*3,QImage.Format_RGB888).copy()
class Scene:
    def __init__(self,geom,w=970,h=258,mult=1,az=22,elev=17):
        self.w=w;self.h=h;self.mult=mult
        self.W=w*mult;self.H=h*mult
        self.scale=.996*mult
        a,b=np.radians([az,elev])
        x,y,s,t=math.cos(a),math.sin(a),math.cos(b),math.sin(b)
        self.v=np.array([[y,x,0],[t*x,-t*y,-s],[s*x,-s*y,t],[0.,-63.,0.]],dtype=np.float64)
        assert abs(np.linalg.det(self.v[:-1]))>.999999
        objects=[]
        for obj in geom:
            tag=obj.get('tag','')
            if tag in ('wall','end'):continue
            objects.append([*obj['c'],*obj['h'],*np.ravel(obj['r']),obj['radius'],float(tag in ('sleeve','flange'))])
        self.geometry=np.ascontiguousarray(objects,dtype=np.float64)
        assert self.geometry.shape[1]==17
        self.paint=np.zeros((2,self.H,self.W),np.uint32)
        self.distance=np.zeros(self.paint.shape,np.float32)
        self.image=np.zeros((self.H,self.W),np.uint32)
        self.depth=np.zeros((self.H,self.W),np.float32)
        assert engine.film_world(self.paint.ctypes.data,self.distance.ctypes.data,self.W,self.H,self.v.ctypes.data,self.scale,
                                self.geometry.ctypes.data,len(self.geometry))
    def project(self,pos):
        return (np.asarray(pos)-self.v[3])@self.v[:3].T*(self.scale/self.mult)+[self.w/2,self.h/2,0.]
    def layer(self,pose):
        line=np.ascontiguousarray(self.mult*self.project(pose['arc']))
        self.image.fill(0);self.depth.fill(-1.e7)
        assert len(line)==61
        assert engine.snake_render(self.image.ctypes.data,self.depth.ctypes.data,self.W,self.H,line.ctypes.data,61,self.scale)
        assert engine.film_merge(self.image.ctypes.data,self.depth.ctypes.data,self.W,self.H,self.paint.ctypes.data,self.distance.ctypes.data)
        return QImage(self.image.data,self.W,self.H,self.W*4,QImage.Format_ARGB32)
    def draw(self,p,pose,track,tone):
        w,h=self.w,self.h
        p.setClipRect(QRectF(0,0,w,h))
        for k in np.arange(-500,401,50):
            vx,vy,z=self.project([0,k,0])
            drawline(p,vx,8,vx,h-27,'#1b334a',.75)
        for k in (-100,-50,0,50,100):
            v1,v2=[self.project([0,y,k]) for y in (-550,435)]
            drawline(p,*v1[:2],*v2[:2],'#1b334a',.75)
        p.setRenderHint(QPainter.SmoothPixmapTransform,self.mult>1)
        p.drawImage(QRectF(0,0,w,h),self.layer(pose))
        a=self.project([0.,0.,0.]);b=self.project([0.,310.,0.])
        drawline(p,*a[:2],*b[:2],'#8093a9',1.4,Qt.DashLine)
        pts=self.project([v['state']['tip'] for v in track]+[pose['tip']])
        p.setPen(pen(tone,1.9));p.setBrush(Qt.NoBrush)
        p.drawPolyline(poly(pts))
        for x,y,v in pts[:-1]:dot(p,x,y,2.9,tone)
        c=pose['cam'];o=np.asarray(c['p']);f=np.asarray(c['f']);u=np.asarray(c['up']);x=np.cross(f,u)
        end=o+48*f
        z=self.project([o,end,end+6*u-10*f,end-6*u-10*f])
        drawline(p,*z[0,:2],*z[1,:2],AMBER,2.8)
        p.setPen(Qt.NoPen);p.setBrush(QColor(AMBER));p.drawPolygon(poly(z[1:]))
        dot(p,*z[0,:2],5,BASE);dot(p,*z[0,:2],3.6,AMBER)
        # This bar is driven by the exact longitudinal coordinate, not by
        # projected optical centre or apparent position in the oblique view.
        y=pose['tip'][1]
        left=58;right=w-63;bar=h-12
        drawline(p,left,bar,right,bar,'#40566f',4)
        j=left+min(1.,max(0.,(y+30.)/340.))*(right-left)
        drawline(p,left,bar,j,bar,tone,4.5)
        dot(p,j,bar,5,tone)
        text(p,0,h-6,'−30',16,PALE)
        text(p,right+13,h-6,'310',16,PALE)
    def panel(self,p,method,t,base_y,tone):
        row,u,track,end=info(method,t)
        tag=method['tag']
        p.save();p.translate(38,base_y)
        tile(p,0,0,1524,338,FIELD,16)
        tile(p,0,0,6,338,tone,3)
        drawline(p,1012,20,1012,314)
        drawline(p,1312,20,1312,314)
        text(p,26,39,NAMES[tag],25,tone,True,380)
        status=method['summary']['status']
        if end:
            value=STATUS[status];color=TEAL if status=='success' else FAIL
        else:
            step=row['feed']
            if step is None:value='观测'
            elif step<.001:value='原地换视'
            else:value='计划送进  '+format(step,'.0f')+' mm'
            color=INK
        text(p,417,38,'观测   %02d'%len(track),21,PALE,False,145)
        text(p,592,38,value,21,color,True,228)
        text(p,815,38,'尖端纵深进度  /  mm',17,DIM,False,184)
        p.save();p.translate(26,57);self.draw(p,u,track,tone);p.restore()
        text(p,1035,39,'末端测距   64 × 48',21,INK,True,250)
        p.setRenderHint(QPainter.SmoothPixmapTransform,False)
        p.drawImage(QRectF(1034,59,256,192),rangeview(row))
        ramp(p,1034,269,256)
        text(p,1034,302,'0',16,PALE);text(p,1198,302,'600 mm',16,PALE)
        tile(p,1058,289,14,14,'#0d1c2b',2)
        text(p,1078,302,'无回波',15,DIM)
        for k,(s,val,unit) in enumerate([('尖端球心',u['tip'][1],'mm'),('滑座进给',u['feed'],'mm'),
                                       ('最大段偏折',u['max_deg'],'°'),('已见目标体素',row['seen'],'格')]):
            y=35+76*k;text(p,1337,y,s,18,PALE,False,173)
            text(p,1337,y+32,format(val,'.1f' if k<3 else '.0f')+' '+unit,25,INK,True,176)
        p.restore()

class Shot:
    def __init__(self,num,mult=1):
        item=read('data/film/%02d.json.gz'%num)
        assert sha(encode(item['data']))==item['hash']
        data=self.data=item['data'];event=self.event=data['episode']
        self.methods=data['methods']
        self.num=event['number']
        self.level=data.get('entrance')
        self.tag=self.methods[0]['version']
        self.span=max(len(m['frames'])-int(not m['frames'][-1]['path']) for m in self.methods)
        self.view=Scene(data['geom'],mult=mult,az=26 if event['kind']=='coil' else 19,elev=17)
        self.static={}
    def frame(self,t):
        pic=QImage(W,H,QImage.Format_ARGB32)
        pic.fill(QColor(BASE));p=QPainter(pic)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            a=self.event
            text(p,39,44,'末端视觉    /    蛇形臂前进方向',20,DIM,True)
            text(p,38,99,a['label'],35,INK,True,433)
            sub='弯管宽' if a['kind']=='coil' else ('远孔内径' if a['kind']=='elbow' else '内切直径')
            count=('横杆' if a['kind']=='coil' else '远板' if a['kind']=='elbow' else '斜板')
            text(p,489,48,a['desc'],22,INK,True,490)
            text(p,489,93,'%s  %d     %s  %.0f mm'%(count,a['count'],sub,a['width']),20,PALE,False,439)
            text(p,1002,47,'样例   %02d / 13'%self.num,19,TEAL,True)
            text(p,1002,91,'%s    ·    %s  [%d]'%(self.tag,a['id'],a['index']),20,PALE,False,536)
            text(p,1315,47,'深度观测   %02d / 26'%max(1,min(max(len(m['frames']) for m in self.methods),1+int(t))),19,PALE,False,243)
            self.view.panel(p,self.methods[0],t,128,TEAL)
            self.view.panel(p,self.methods[1],t,484,BLUE)
            text(p,41,869,'同工况  %d 例'%a['whole'],20,INK,True,219)
            q=244
            for name,key,col in [('仅上方抵达','upper',TEAL),('仅下方抵达','lower',BLUE),('均抵达','both',PALE),('均未抵达','none',PALE)]:
                text(p,q,869,'%s   %d'%(name,a[key]),19,col,False,185)
                q+=194
            drawline(p,1058,863,1538,863,LINE,6)
            end=1058+480*min(1.,max(0.,t/max(1.,self.span)))
            drawline(p,1058,863,end,863,AMBER,6)
            dot(p,end,863,5,AMBER)
            drawline(p,39,893,1558,893,LINE,1.)
            text(p,40,931,'环境真值仅供复核，已隐藏外壁并剖开前侧。',18,DIM,False,446)
            text(p,486,931,'橙色箭头为光轴，折线追踪臂尖球心。',18,AMBER,False,421)
            text(p,970,931,'观测间按执行边插值，深度图保留上次仿真测量。',18,PALE,False,587)
        finally:p.end()
        return pic
def boot():
    os.environ['XDG_RUNTIME_DIR']='/tmp/nbv-film-'+str(os.getuid())
    Path(os.environ['XDG_RUNTIME_DIR']).mkdir(mode=0o700,parents=True,exist_ok=True)
    return QApplication.instance() or QApplication(['NBV'])
if __name__=='__main__':
    app=boot()
    for idx in sys.argv[1:]:
        shot=Shot(int(idx),2)
        for x in (1.,shot.span/2,shot.span+.1):
            pic=shot.frame(x)
            folder=Path('review/film');folder.mkdir(exist_ok=True,parents=True)
            target=folder/('trial_%02d_%02d.png'%(shot.num,int(x)))
            assert pic.save(str(target),'png')
            print('PASS',str(target),flush=True)
