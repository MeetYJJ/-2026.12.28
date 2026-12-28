#!/usr/bin/python3
"""A one-page, traceable progress note from two disjoint paired tests."""
from chart import *
import csv
dst=Path('stage')
dst.mkdir(exist_ok=True)
f=plt.figure(figsize=(8.27,11.69))
def text(x,y,s,size=10,color=INK,bold=False,align='left'):
    return f.text(x,y,s,fontsize=size,color=color,fontweight='bold' if bold else 'normal',ha=align,va='center')
def box(x,y,w,h,c):
    f.add_artist(patches.Rectangle((x,y),w,h,transform=f.transFigure,facecolor=c,edgecolor='none',zorder=-2))
def line(x,y,w,col=GRID):
    box(x,y,w,.001,col)
def summary(batch,tag):
    return one('results/'+batch+'/all',tag=tag)
def note(batch,tag):
    a=summary(batch,tag);b=summary(batch,'Dual')
    e=one('results/'+batch+'/primary',ref=tag,other='Dual')
    assert int(e['passes'])==1
    return '抵达率差 {:+.2f} 个百分点，95% 区间 [{:.2f}, {:.2f}]'.format(*(float(e[k])*100 for k in ('success_d','success_lo','success_hi')))
box(0,.987,1,.013,TEAL)
text(.068,.949,'主动视觉研究    /    阶段证据',10,TEAL,True)
text(.932,.949,'2026.12.28     ·     纯几何仿真',9,GRAY,False,'right')
text(.068,.896,'蛇形臂前进前，主动探视有什么用？',21,INK,True)
text(.068,.852,'五段连续圆弧    /    外包络长 500 mm    /    直径 60 mm    /    每段合偏折 ≤ 25°    /    限 26 帧',9,GRAY)
box(.067,.77,.866,.052,SEA)
text(.086,.796,'窄缝中，先上下各看一次能减少碰撞。旋转套管中，过久保持直送会错过转弯。',10.3,TEAL,True)
rows_out=[]
def calc(label,setting,a,b):
    def tot(v,k):return sum(int(r[k]) for r in v)
    k=tot(a,'episodes');assert k==tot(b,'episodes')
    m,n=tot(a,'success_n'),tot(b,'success_n')
    s,r=tot(a,'risk_n'),tot(b,'risk_n')
    rows_out.append([label,setting,k,n,m,r,s,(m-n)*100/k])
    return (setting,(m-n)*100/k,'%d → %d'%(n,m),'%d → %d'%(r,s))
def panel(y,title,callout,rs,xmin,xmax,step,n):
    text(.068,y,title,13,INK,True)
    text(.068,y-.034,callout,9.5,TEAL)
    yy=y-.071
    for x,t,align in [(.069,'条件','left'),(.485,'抵达率差 / 百分点','center'),(.726,'抵达次数','center'),(.871,'风险停止','center')]:
        text(x,yy,t,8.7,GRAY,True,align)
    line(.067,yy-.016,.865)
    origin=.314;right=.647
    conv=lambda x: origin+(right-origin)*(x-xmin)/(xmax-xmin)
    for i,(s,d,success,risk) in enumerate(rs):
        yc=yy-.034-i*step
        if not i%2:box(.067,yc-step*.46,.865,step*.92,'#f5f8f9')
        text(.074,yc,s,9.1)
        center=conv(0);u=conv(d)
        col=TEAL if d>=0 else OCHRE
        box(center-.0006,yc-step*.47,.0012,step*.94,ASH)
        box(min(center,u),yc-.005,max(.0013,abs(center-u)),.01,col)
        text(u+(.006 if d>=0 else -.006),yc,('%+.2f'%d).replace('-','−'),8.4,col,True,'left' if d>=0 else 'right')
        text(.726,yc,success,9,INK,False,'center');text(.87,yc,risk,9,INK,False,'center')
    text(.069,yc-.032,n,8.5,GRAY)
s='curve_sil_test'
a=rows('results/'+s+'/cells')
def cell(n,w,t):return [x for x in a if x['tag']==t and int(x['count'])==n and float(x['width'])==w]
rs=[calc(s,'%d 道   /   %d mm'%(n,w),cell(n,w,'Vertical'),cell(n,w,'Dual')) for w in (66,72,84) for n in (2,6)]
assert sum(r[4] for r in rows_out)==int(summary(s,'Vertical')['success_n'])
panel(.729,'01    长缝和杆对    ·    直接选向 → 上下探视后选向',note(s,'Vertical'),rs,-.3,25,.0305,
    '每行 400 个条件，长缝、杆对各半。同一母场景改变障碍数量和净宽。六行合计 2,400 个条件。')
r='curve_relay_test'
a=rows('results/'+r+'/group')
def get(t,q):return [x for x in a if x['tag']==t and x['family']==q]
rs=[calc(r,v,get('Serial',k),get('Dual',k)) for k,v in [('pairport','偏心门组与斜孔'),('pairslot','矩形门组与长缝'),('pairrod','矩形门组与杆对'),('port','普通斜孔'),('coil','旋转套管')]]
panel(.392,'02    混合入口    ·    直接选向 → 按实测截面决定转向时机',note(r,'Serial'),rs,-75,52,.0305,
    '每行 960 个条件。前三组包含有门和无门的配对干预。五行合计 4,800 个条件，各族等权。')
line(.067,.105,.866)
text(.068,.080,'两组独立测试均以末端球心达到 310 mm 为抵达。风险停止包括发生接触及未能认证下一小段运动。',8.3,GRAY)
text(.068,.059,'箭头左侧均为直接使用 Dual 的结果。区间按母场景配对重抽，分行差值仅描述样本。两幅图横轴比例不同。',8.3,GRAY)
text(.068,.032,'数据    SIL01  /  curve_sil_test     ·     RLY01  /  curve_relay_test',8,TEAL,True)
text(.931,.032,'01    /    01',8,GRAY,False,'right')
with open(dst/'场景分项.csv','w',encoding='utf-8-sig',newline='') as out:
    z=csv.writer(out)
    z.writerow(['批次','条件','每法回合数','直接抵达','探视抵达','直接风险','探视风险','抵达差_百分点'])
    z.writerows(rows_out)
import gi,cairo
gi.require_version('Rsvg','2.0')
from gi.repository import Rsvg
with mpl.rc_context({'svg.fonttype':'path'}):
    f.savefig(dst/'主动选向阶段结果.svg')
svg=Rsvg.Handle.new_from_file(str(dst/'主动选向阶段结果.svg'))
width,height=f.get_size_inches()*72
surface=cairo.PDFSurface(str(dst/'主动选向阶段结果.pdf'),width,height)
area=Rsvg.Rectangle()
area.width=width
area.height=height
assert svg.render_document(cairo.Context(surface),area)
surface.finish()
f.savefig(dst/'主动选向阶段结果.png',dpi=155)
print('PASS',len(rows_out),'strata',sorted(inputs))

