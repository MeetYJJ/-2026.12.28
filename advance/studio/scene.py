"""Local orthographic inspector. No geometry or display state enters a policy."""
import ctypes as C
import itertools
import math
import os
from pathlib import Path
import subprocess
import numpy as np
from PyQt5.QtCore import Qt,QPointF,QRectF,QSize
from PyQt5.QtGui import (QImage,QColor,QBrush,QPainter,QPen,QPolygonF,
                         QLinearGradient,QFont,QPainterPath)
from PyQt5.QtWidgets import QWidget

# These conventions match baseline/common.hpp Camera::grid and src/model.hpp.
U,V=np.meshgrid(1.10*((2*np.arange(64)+1)/64-1),.825*(1-(2*np.arange(48)+1)/48))
Z=np.stack([U,np.ones_like(U),V],axis=2)
RAYS=Z/np.linalg.norm(Z,axis=2,keepdims=True)
RAMP=np.array([[255,197,98],[243,129,83],[86,212,189],[37,145,173],[40,85,138],[31,54,96]])
START=dict(line=[[0,-470+k*88,0] for k in range(6)],cam=dict(f=[0,1,0],p=[0,0,0],up=[0,0,1]),
           tip=[0,-30,0],q=[0]*10,max_deg=0,feed=0,peak_mm=0)
def scan(d,cam):
    p,f,u=map(np.asarray,[cam['p'],cam['f'],cam['up']])
    g=np.stack([np.cross(f,u),f,u])
    depth=np.array(d,dtype=float).reshape(48,64)
    cloud=p+depth[:,:,None]*(RAYS@g)
    s=np.clip(depth/600,0,1)*4.99999
    ind=s.astype(int)
    c=(RAMP[ind]+(RAMP[ind+1]-RAMP[ind])*(s-ind)[:,:,None]).astype('uint8')
    c[depth<=0]=[13,28,43]
    return c,cloud[depth>0],c[depth>0]
def rasterizer():
    src=Path(__file__).parent.resolve()
    target=src/'brush.so'
    if not target.exists() or (src/'brush.cpp').stat().st_mtime>target.stat().st_mtime:
        subprocess.run(['make','-C',str(src)],check=True)
    f=C.CDLL(str(target)).snake_render
    f.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_int,C.c_void_p,C.c_int,C.c_double]
    f.restype=C.c_int
    return f
RENDER=rasterizer()
def font(size,bold=False):
    f=QFont('Noto Sans CJK SC');f.setPixelSize(size);f.setWeight(QFont.DemiBold if bold else QFont.Normal)
    return f
def pen(color,w=1,style=Qt.SolidLine):
    return QPen(QColor(color),float(w),style,Qt.RoundCap,Qt.RoundJoin)
def poly(pts):
    return QPolygonF([QPointF(x,y) for x,y,*_ in pts])
def clipface(pts,limit):
    if np.all(np.abs(pts[:,[0,2]])<=limit):return pts
    for axis in [0,2]:
        for sign in [1,-1]:
            if not len(pts):return pts
            out=[];a=pts[-1];da=limit-sign*a[axis]
            for b in pts:
                db=limit-sign*b[axis]
                if (da<0)!=(db<0):out.append(a+(b-a)*(da/(da-db)))
                if db>=0:out.append(b)
                a,da=b,db
            pts=np.array(out)
    return pts
def entities(items):
    faces=[];rods=[]
    for obj in items:
        if obj['tag']=='back':continue
        c,h,r=map(np.array,[obj['c'],obj['h'],obj['r']])
        if obj['radius']>0:
            rods.append((np.array([c,h]),obj['radius']));continue
        a,b,d=r*h[:,None]
        for p,q,t in [(a,b,d),(b,d,a),(d,a,b)]:
            for scale in [1,-1]:
                pts=c+p*scale+np.array([q+t,q-t,-q-t,-q+t])
                pts=clipface(pts,111)
                if len(pts)>2:faces.append((pts,p*scale/np.linalg.norm(p),obj['tag']=='wall'))
    return faces,rods

class Scene(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(505,319);self.setMouseTracking(True)
        self.last=None;self.path=[];self.faces=[];self.rods=[]
        self.show_truth=False;self.cone=True;self.cloud=True;self.key=''
        self.setFrame(None);self.reset()
        self.setToolTip('左键旋转，滚轮缩放，Shift 或右键平移，双击复位。实体示意透明，臂身按记录绘出。')
    def setFrame(self,frame,path=(),key='',title=''):
        self.key=key;self.frame=frame;self.title=title
        self.state=frame['state'] if frame else START
        self.path=list(path);self.depth=None
        if frame and frame.get('range'):
            self.depth=scan(frame['range'],self.state['cam'])
        self.update()
    def setEntities(self,items):
        self.faces,self.rods=entities(items);self.update()
    def reset(self,mode=0):
        self.mode=mode;self.pan=np.zeros(2);self.mag=1.
        self.phi,self.pitch=[(33,22),(40,21),(0,89.999),(-83,5)][mode]
        self.update()
    def mousePressEvent(self,e):
        self.last=np.array([e.x(),e.y()]);self.setCursor(Qt.ClosedHandCursor)
    def mouseMoveEvent(self,e):
        if not e.buttons() or self.last is None:return
        v=np.array([e.x(),e.y()]);dx,dy=v-self.last;self.last=v
        if e.buttons()&Qt.RightButton or e.modifiers()&Qt.ShiftModifier:self.pan+=np.array([dx,dy])
        else:
            self.phi=(self.phi+.36*dx)%360;self.pitch=max(-89.999,min(89.999,self.pitch+.32*dy))
        self.update()
    def mouseReleaseEvent(self,e):
        self.last=None;self.unsetCursor()
    def mouseDoubleClickEvent(self,e):
        self.reset(self.mode)
    def wheelEvent(self,e):
        prev=self.mag
        self.mag=np.clip(prev*1.15**(e.angleDelta().y()/120),.32,7.)
        a=np.array([e.x()-self.width()*.5,e.y()-self.height()*.52])
        self.pan=a+(self.pan-a)*self.mag/prev
        self.update()
    def paintEvent(self,evt):
        w,h=self.width(),self.height()
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        bg=QLinearGradient(0,0,0,h);bg.setColorAt(0,QColor('#0d2339'));bg.setColorAt(1,QColor('#132e43'))
        p.fillRect(self.rect(),bg)
        ca,sa=np.cos(math.radians(self.phi)),np.sin(math.radians(self.phi))
        cb,sb=np.cos(math.radians(self.pitch)),np.sin(math.radians(self.pitch))
        mat=np.array([[sa,ca,0],[ca*sb,-sa*sb,-cb],[ca*cb,-sa*cb,sb]])
        look=np.array(self.state['cam']['p'])
        close=self.mode in (1,3)
        scale=(min(w/420,h/260) if close else min(w/970,h/(465 if self.mode!=2 else 402)))*self.mag
        center=look+[0,42,0] if close else np.array([0,-36,0])
        anchor=np.array([w*.5+self.pan[0],h*.52+self.pan[1],0])
        def proj(points):return ((np.asarray(points)-center)@mat.T)*scale+anchor
        def line(pts,color,wd=1,style=Qt.SolidLine):
            p.setPen(pen(color,wd,style));p.setBrush(Qt.NoBrush);p.drawPolyline(poly(proj(pts)))
        def label(x,y,text,col='#acc5d4',size=12,bold=False):
            p.setPen(QColor(col));p.setFont(font(size,bold));p.drawText(QPointF(x,y),text)
        def marker(x,y,col,r):
            p.setPen(Qt.NoPen);p.setBrush(QColor(col));p.drawEllipse(QPointF(x,y),r,r)
        for x in range(-350,351,50):line([[x,-575,-96],[x,526,-96]],'#354f64' if not x else '#58768a',.7)
        for y in range(-550,526,50):line([[-350,y,-96],[350,y,-96]],'#354f64',.7)
        line([[0,-520,0],[0,427,0]],'#678a9c',1,Qt.DashLine)
        line([[-100,310,-96],[100,310,-96],[100,310,96],[-100,310,96],[-100,310,-96]],'#417982',1.4,Qt.DashLine)
        gx,gy,_=proj([-100,310,96])
        if 18<gx<w-112 and 54<gy<h-40:label(gx-4,gy-7,'目标  Y ≥ 310','#70c3bb',11,True)
        if self.show_truth or not self.frame:
            # The wall faces are translucent guides. Their true locations never
            # enter the command, which is read from the separate run.
            for pts,n,wall in sorted(self.faces,key=lambda a:a[0].mean(0)@mat[2]):
                angle=abs(float(n@mat[2]))
                fill=QColor('#dd935e' if not wall else '#92a9c0');fill.setAlpha(int((24 if not wall else 14)+angle*32))
                stroke=QColor('#f3bf84' if not wall else '#a9c5d4');stroke.setAlpha(113 if not wall else 59)
                p.setPen(pen(stroke,1));p.setBrush(fill);p.drawPolygon(poly(proj(pts)))
            for nodes,rad in self.rods:
                line(nodes,'#adbf8055',2*rad*scale+1)
                line(nodes,'#befbb175',max(1,2*rad*scale-2))
                line(nodes,'#fff0b5',.75)
        if self.cone:
            cam=self.state['cam'];u,f=np.array(cam['up']),np.array(cam['f'])
            focus=look+f*69;x=np.cross(f,u)
            ring=[focus+69*(a*1.10*x+b*.825*u) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            for xy in ring:line([look,xy],'#9f62c9d0',1,Qt.DashLine)
            line(ring+[ring[0]],'#9f62c9d0');line([look,look+f*94],'#6becd5',1.7)
        if len(self.path)>1:line(self.path,'#d8fef5',2.5)
        state=self.state
        seq=np.ascontiguousarray(proj(state.get('arc',state['line'])),dtype=np.float64)
        pix=np.zeros((h,w),np.uint32);dz=np.full((h,w),-1.e9,np.float32)
        ok=RENDER(pix.ctypes.data,dz.ctypes.data,w,h,seq.ctypes.data,len(seq),scale)
        if ok:p.drawImage(0,0,QImage(pix.data,w,h,w*4,QImage.Format_ARGB32))
        if self.depth and self.cloud:
            screen=np.floor(proj(self.depth[1])).astype(int)
            a,b,c=screen.T;good=(a>=1)&(a<w-2)&(b>=1)&(b<h-2)
            a,b,c=a[good],b[good],c[good];rgb=self.depth[2][good].astype('uint32')
            mask=c>dz[b,a]
            a,b,rgb=a[mask],b[mask],rgb[mask]
            val=(190<<24)|(rgb[:,0]<<16)|(rgb[:,1]<<8)|rgb[:,2]
            pix.fill(0)
            for dx,dy in [(0,0),(0,1),(1,0),(1,1)]:pix[b+dy,a+dx]=val
            p.drawImage(0,0,QImage(pix.data,w,h,w*4,QImage.Format_ARGB32))
        ox,oy,_=proj(look)
        marker(ox,oy,'#082433',6);marker(ox,oy,'#71f7db',3.7);marker(ox-1,oy-1,'#fffbe7',1.3)
        fade=QLinearGradient(0,0,0,62);fade.setColorAt(0,QColor('#ed0c2136'));fade.setColorAt(1,QColor('#000c2136'))
        p.fillRect(QRectF(0,0,w,63),fade)
        marker(21,23,'#65e8cd' if self.frame else '#f7bd77',4)
        label(33,28,self.key or '编辑预览', '#f1f7fb',14,True)
        x0=p.fontMetrics().horizontalAdvance(self.key or '编辑预览')+51
        label(x0,27,self.title if self.frame else '尚未运行  /  隐藏几何仅供编辑','#afc7d9',12)
        if self.show_truth or not self.frame:label(w-190,27,'实体仅作示意  ·  横向裁切 ±111','#f6bd7d',11)
        if self.depth:
            rgb=self.depth[0]
            p.setBrush(QColor('#e00a1d2d'));p.setPen(pen('#36576b'))
            p.drawRoundedRect(QRectF(w-158,h-145,144,130),5,5)
            p.drawImage(QRectF(w-150,h-137,128,96),QImage(rgb.data,64,48,192,QImage.Format_RGB888))
            label(w-149,h-24,'深度   0 — 600 mm','#d7e8f4',11)
        p.setPen(pen('#98bccf',1.2))
        length=min([5,10,20,50,100,200,500],key=lambda v:abs(v*scale-68))
        ox=113;ex=ox+scale*length
        p.drawPolyline(poly([[ox,h-32],[ox,h-27],[ex,h-27],[ex,h-32]]))
        label(112,h-36,'%d mm'%length,'#c0d7e4',11)
        origin=np.array([51,h-52])
        for j,c in enumerate(['#f5968e','#79d9b1','#75b7f6']):
            v=mat[:2,j];pos=origin+31*v
            p.setPen(pen(c,2));p.drawLine(QPointF(*origin),QPointF(*pos));marker(*pos,c,2.3)
            label(*(pos+10*v+[-4,4]),'XYZ'[j],c,11,True)
        marker(*origin,'#c6d9eb',2.3)
        p.end()
