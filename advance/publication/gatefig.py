"""Published plots of aperture scanning and movement. No synthetic rendering of evidence."""
from chart import *
HUE={'Hull':OCHRE,'Even':TEAL,'Rim':BLUE,'Fixed':GRAY,'Cycle':PURPLE}
def example(i,k,t):
    r=jget('analysis/curve_hull_recheck/details/hull_%s_%s_%s.json.gz'%(i,k,t))
    assert digest(source(r['original']))==r['digest']
    w=jget('data/scenes/curve_hull_recheck/hull_%s.json.gz'%i)['scenes'][k]
    return w,r
def rays(r):
    c=jget('config/arm.json')['sensor']
    v,u=np.indices((c['height'],c['width']))
    x=c['tan_x']*((u.ravel()+.5)/(c['width']*.5)-1.)
    z=c['tan_z']*(1.-(v.ravel()+.5)/(c['height']*.5))
    out=[]
    o=read(r['original'])[r['idx']]
    for t,dep in enumerate(r['obs']['depth']):
        a=o['steps'][t]['state']['cam']
        assert a['p']==r['frames'][t]['eye']
        eye=np.array(a['p']);axis=np.array(a['f']);up=np.array(a['up'])
        d=axis+x[:,None]*np.cross(axis,up)+z[:,None]*up
        d=d/np.linalg.norm(d,axis=1)[:,None]
        ret=eye+d*np.array(dep)[:,None]
        out.append((eye,d,ret,np.asarray(dep)>0))
    return out
def convex(pts):
    # Plane convex hull of known pixel intersections for one slice.
    p=sorted(set(map(tuple,pts)))
    def half(seq):
        q=[]
        for v in seq:
            while len(q)>1:
                a,b=q[-2:]
                cross=(b[0]-a[0])*(v[1]-b[1])-(b[1]-a[1])*(v[0]-b[0])
                if cross>0:break
                q.pop()
            q.append(v)
        return q[:-1]
    return np.array(half(p)+half(p[::-1]))
def close(x):return np.vstack([x,x[0]])
def plane(ax):
    frame(ax,'both');ax.set_aspect('equal','box')
    ticks=np.arange(-40,41,20)
    ax.set_xticks(ticks);ax.set_yticks(ticks)
    ax.set_xlabel('X / mm')
    ax.set_xlim(-47,47);ax.set_ylim(-40,54)
def footprint(r):
    d=np.array(r['obs']['profile'][-1]['d']);R=30.02+.11*np.linalg.norm(d)
    return d,R
@figure('gate_blind','三层入口的同预算比较。光心、实测自由点凸包及逐方向证据余量')
def blind():
    f,a=lattice(2,3,height=6.35,width=10.35,space=.21,vertical=.40,gridspec_kw=dict(height_ratios=[1.0,.61]))
    for j,k in enumerate(['Hull','Rim','Even']):
        w,r=example(982040,3,k)
        ax=a[0,j];plane(ax)
        if j==0:ax.set_ylabel('Z / mm')
        c=HUE[k]
        layer=w['layers'][0]
        n=layer['n'];ang=layer['psi']+2*np.pi*(np.arange(n)+.5)/n
        x=np.column_stack([np.cos(ang),np.sin(ang)])*(w['width']*.5/np.cos(np.pi/n))+[layer['x'],layer['z']]
        ax.plot(*close(x).T,color=GRAY,ls='--',lw=1.3)
        pts=[];cam=[]
        for eye,d,ret,valid in rays(r):
            cam.append(eye[[0,2]])
            keep=valid&(ret[:,1]>11.+1.e-7)
            p=eye+(layer['depth']-eye[1])*d[keep]/d[keep,1,None]
            pts.extend(p[:,[0,2]])
        x=convex(pts)
        ax.fill(*x.T,fc=c,alpha=.14)
        ax.plot(*close(x).T,c=c,lw=1.55)
        d,R=footprint(r)
        ax.add_patch(patches.Circle(d,R,fill=False,ec=INK,lw=1.3))
        ax.plot(*d,'+',ms=8,c=INK)
        cam=np.array(cam[1:])
        ax.scatter(*cam.T,s=32,c=c,ec='white',lw=.6,zorder=5)
        ax.plot(0,0,'x',c=GRAY,ms=6)
        title(ax,'（%s）%s   %d / 144'%('abc'[j],k,144-r['summary']['missing']))
        ax=a[1,j];frame(ax,'y')
        z=np.asarray(r['obs']['lower'])-r['obs']['needed']
        ang=np.arange(len(z))*360/len(z)
        ax.axhline(0,color=GRAY,lw=1.1)
        ax.fill_between(ang,0,z,where=z<0,interpolate=True,color=RED,alpha=.6)
        ax.plot(ang,z,c=c,lw=1.4)
        ax.set_xlim(0,360);ax.set_xticks([0,90,180,270,360]);ax.set_ylim(-3.4,8.)
        ax.set_xlabel('扇区起始角 / (°)')
        if j==0:ax.set_ylabel('最薄弱层余量 / mm')
        ax.text(.98,.945,'最小值  %+.3f'%np.min(z),transform=ax.transAxes,ha='right',va='top',
                color=(RED if min(z)<0 else INK),fontsize=10.5,bbox=dict(fc='white',ec='none',alpha=.96,pad=1.))
    f.legend(handles=[key(GRAY,'首孔边界',None,1.25,'--'),key(INK,'拟证圆盘',None,1.3),
                      key(BLUE,'探视光心'),patches.Patch(fc=SEA,ec=TEAL,label='首层实测凸包'),
                      patches.Patch(fc=RED,alpha=.6,label='支持缺口')],
               loc='upper center',bbox_to_anchor=(.515,1.04),ncol=5,columnspacing=1.5)
    return f



@figure('pin_bend','非凸柱反例。已有反射、查询圆盘及后方弯曲段的解析净距')
def pin_bend():
    w,r=example(982042,8,'Hull')
    f,a=lattice(1,2,height=3.85,width=9.55,space=.36,gridspec_kw=dict(width_ratios=[1.,1.26]))
    ax=a[0,0];plane(ax)
    ax.set_ylabel('Z / mm');ax.set_ylim(-49,45)
    p=w['geom'][-1];c=np.asarray(p['c'])[[0,2]];v=c/np.linalg.norm(c)
    t=np.array([-v[1],v[0]])*p['radius']
    poly=np.stack([c-t,c+t,c+t+v*120,c-t+v*120])
    ax.fill(*poly.T,color='#ecc4c5',lw=0)
    ax.add_patch(patches.Circle(c,p['radius'],fc='#ecc4c5',ec='none'))
    d,R=footprint(r)
    ax.add_patch(patches.Circle(d,R,fc=SEA,ec=TEAL,lw=1.7,zorder=-1))
    ax.plot(*d,'+',c=TEAL,ms=9)
    obs=[]
    for eye,direction,ret,valid in rays(r):
        hit=valid&(ret[:,1]>=6)&(ret[:,1]<=36)
        obs.extend(ret[hit][:,[0,2]])
    obs=np.asarray(obs)
    nr=np.argmin(np.linalg.norm(obs-d,axis=1));h=obs[nr]
    assert abs(np.linalg.norm(h-d)-R-float(r['summary']['nearest']))<1.e-7
    ax.scatter(*obs.T,c=RED,s=9,alpha=.72)
    ax.plot([d[0],h[0]],[d[1],h[1]],ls='--',c=GRAY,lw=1.1)
    ax.annotate('最近回波',h,(3,31),color=RED,arrowprops=dict(arrowstyle='->',lw=1.05,color=RED))
    ax.text(5,-27,'拟证圆盘',color=TEAL,ha='center')
    ax.annotate('小柱端部',c,(-44,-6),ha='left',color=INK,arrowprops=dict(arrowstyle='->',lw=1.,color=INK))
    title(ax,'（a）探视结束时的横截面投影')
    ax=a[0,1]
    t=one('hull_profile/first_contact',id='hull_982042')
    b=rows('hull_profile/geometric_gap',id=t['id'])
    x=np.array([float(q['feed']) for q in b]);keep=x>=298
    for key,lab,col,style in [('straight','末端三段',BLUE,'--'),('arc','第 2 段弧',OCHRE,'-')]:
        y=np.array([float(q[key]) for q in b])
        ax.plot(x[keep],y[keep],color=col,ls=style,lw=2.,label=lab)
    ax.set_xlim(298,342);ax.set_xticks([300,310,320,330,340]);ax.set_ylim(-1.8,18.)
    ax.set_xlabel('送进量 / mm');ax.set_ylabel('与小柱的最小净距 / mm')
    ax.axhline(0,color=INK,lw=1.)
    h=float(t['feed']);ax.axvline(h,c=RED,ls=':',lw=1.3)
    ax.plot(h,0,'o',c=RED,ms=6,mec='white',mew=.65,zorder=4)
    ax.annotate('首次相切\n%.3f mm'%h,(h,0),(314,6.6),ha='center',color=RED,
                arrowprops=dict(arrowstyle='->',color=RED,lw=1.))
    ax.legend(ncol=1,loc='upper left')
    title(ax,'（b）末段插入指令的解析检验')
    frame(ax,'y')
    return f


@figure('blind_fan','十个连续视锥在共同反例处的截面与拟执行末端球')
def blind_fan():
    f,a=lattice(2,2,height=6.75,width=8.15,space=.10,vertical=.35)
    q=jget('data/hidden_rod/spec.json')
    h=q['scenes'][4]['hidden'];y=h['c'][1];c=np.array(h['c'])[::2];r=h['radius']
    sensor=jget('config/arm.json')['sensor']
    u=c/np.linalg.norm(c);n=np.array([-u[1],u[0]])*r
    cells=np.asarray([[1.,1.],[-1.,1.],[-1.,-1.],[1.,-1.]])
    for j,t in enumerate(['Hull','Rim','Even','Cycle']):
        o=one('hidden_rod/results',tag=t+'Plus',idx=4)
        raw=jget(o['file']);assert digest(o['file'])==o['source']
        assert len(raw['steps'])==10 and o['targeted']=='1'
        ax=a[j//2,j%2];plane(ax)
        ax.set_xlim(-49,49);ax.set_ylim(-47,46)
        if j<2:ax.set_xlabel('')
        if j%2==0:ax.set_ylabel('Z / mm')
        for i,x in enumerate(raw['steps']):
            v=x['state']['cam'];eye,forward,up=[np.array(v[k]) for k in ('p','f','up')]
            d=forward+cells[:,0,None]*sensor['tan_x']*np.cross(forward,up)+cells[:,1,None]*sensor['tan_z']*up
            assert eye[1]<y and all(d[:,1]>0)
            poly=(eye+(y-eye[1])*d/d[:,1,None])[:,::2]
            shade=BLUE if i in [0,9] else TEAL
            ax.fill(*poly.T,color=shade,alpha=.125)
            ax.plot(*close(poly).T,c=shade,lw=.95)
        p=raw['steps'][-1]['plan']
        v=p['candidates'][p['chosen']]['end']
        assert v['feed']==24
        tip=np.array(v['tip']);R=math.sqrt(30.**2-(y-tip[1])**2)
        ax.add_patch(patches.Circle(tip[::2],R,fill=False,ls='--',ec=OCHRE,lw=1.7,zorder=4))
        body=np.array([c-n,c+n,c+n+u*40,c-n+u*40])
        ax.fill(*body.T,color=RED,zorder=5);ax.add_patch(patches.Circle(c,r,color=RED,zorder=5))
        ax.annotate('柱端',tuple(c),(41,-39),fontsize=10,color=RED,ha='center',
            arrowprops=dict(arrowstyle='->',color=RED,lw=1.25),zorder=6)
        title(ax,'（%s）%s　证据余量 %.2f mm'%('abcd'[j],t,float(o['asserted'])),pad=6.)
    f.legend(handles=[patches.Patch(fc=SEA,ec=TEAL,label='探视 1 至 8'),key(BLUE,'首帧与移轴后',None,1.4),
                      key(OCHRE,'指令末端球',None,1.55,'--'),key(RED,'隐藏实物',None,2.6)],
        loc='upper center',bbox_to_anchor=(.511,.992),ncol=4,columnspacing=1.3,fontsize=10.2)
    return f


@figure('hg_accuracy','共同凸孔中判据、探视轨迹与风险数量')
def hgaccuracy():
    tags='Hull Cycle Even Rim Fixed EvenTry FixedTry DropTry R2 R4 TBSc'.split()
    src='results/curve_hull_test/cells'
    M=np.zeros((2,len(tags),6),int)
    for j,t in enumerate(tags):
        for k,v in enumerate(rows(src,tag=t)):
            assert int(v['count'])==[1,3][k//3] and int(float(v['width']))==[68,76,92][k%3] and int(v['episodes'])==320
            M[:,j,k]=320-int(v['success_n']),int(v['risk_n'])
    fig,a=lattice(1,2,width=8.75,height=4.64,space=.14)
    def label(v,_,__):return str(int(v))
    for i,(base,talk,shade) in enumerate([('未达','(a)  未抵达数（含风险）',TEAL),('风险','(b)  风险事件数',RED)]):
        ax=a[0,i]
        cell(ax,np.sqrt(M[i]),ramp('#f2f5f6','#cbe0e9' if not i else '#ffe4c9',shade,INK),
             (0,math.sqrt(320)),['68','76','92']*2,tags if not i else [],lambda z,k,j:label(M[i,k,j],k,j),10.8)
        ax.axvline(2.5,color=INK,lw=1.2)
        for y in (4.5,7.5):ax.axhline(y,color=INK,lw=.85)
        title(ax,talk)
        for x,txt in [(1,'一板孔径 / mm'),(4,'三板孔径 / mm')]:
            ax.text(x,-.135,txt,ha='center',va='center',transform=ax.get_xaxis_transform(),fontsize=10,color=INK)
    return fig


@figure('support_swap','同一前板的两条真实探视轨迹和四种交叉余量')
def support_swap():
    k=dict(id='hull_983000',tag='Hull',width=68)
    x=one('support_add/pairs.csv.gz',**k)
    f='data/curve_hull_test/parts/curve_hull_test/hull_983000/Hull.json.gz'
    assert digest(source(f))==jget(f[:-2]+'ok')['hash']
    e=jget(f)
    fig,ax=lattice(1,3,9.5,3.52,.34,gridspec_kw={'width_ratios':[1,1,1.02]})
    m=np.zeros((2,2));P=[]
    for b,(src,c,lab) in enumerate([(1,BLUE,'一板原轨迹'),(3,TEAL,'三板原轨迹')]):
        v=ax[0,b];steps=e[b*3]['steps'][:9]
        p=np.array([t['state']['cam']['p'] for t in steps]);P.append(p)
        assert len(p)==int(x['ticks'+str(src)])==9
        assert e[b*3]['summary']['success']==int(x['y'+str(src)])
        frame(v,'both')
        for i,((u,_,z),(y,_,h)) in enumerate(zip(p[:-1],p[1:])):
            v.annotate('',xy=(y,h),xytext=(u,z),arrowprops={'color':c,'arrowstyle':'->','lw':1.3,'shrinkA':6,'shrinkB':7,'alpha':.75})
        v.scatter(p[:,0],p[:,2],s=[144 if i not in (5,6) else 41 for i in range(9)],c=[INK]+[c]*8,zorder=3,edgecolors='white')
        for i,(x0,_,z) in enumerate(p):
            off={(1,5):(-9,4),(1,6):(-3,-8),(3,5):(4,8),(3,6):(-3,8)}.get((src,i),(0,0))
            # Offset labels only, leaving all nine dots at the true camera positions.
            if off!=(0,0):
                u=x0+off[0];t=z+off[1]
                v.plot([x0,u],[z,t],lw=.85,c=c,zorder=2)
                v.text(u,t,str(i),ha='center',va='center',color=INK,fontsize=9.5,zorder=6,
                       bbox=dict(boxstyle='round,pad=.09',fc='white',ec='none'))
            else:v.text(x0,z,str(i),ha='center',va='center',color='white',fontsize=8.4,zorder=6)
        v.set(xlim=(-51,48),ylim=(-46,48),xticks=[-40,-20,0,20,40],yticks=[-40,-20,0,20,40],xlabel='光心横坐标 / mm')
        if not b:v.set_ylabel('光心高度 / mm')
        v.set_aspect('equal',adjustable='box')
        title(v,'（'+('a' if not b else 'b')+'）'+lab)
        r=one('support_add/exposures.csv.gz',source=src,**k)
        for i in [0,1]:
            c0='raw'+str(1+2*i)
            m[i,b]=float(r[c0+'_slack'])
            assert int(m[i,b]>1.e-6)==int(x[c0+str(src)])
    assert abs(np.max(np.linalg.norm(P[0]-P[1],axis=1))-float(x['max_shift']))<1.e-8
    v=ax[0,2]
    cell(v,m,DIV,(-1.36,1.36),['轨迹 a','轨迹 b'],['一板','三板'],'{:+.3f}',11.3)
    v.set_aspect(.94,adjustable='box')
    title(v,'（c）截面余量 / mm')
    v.set_xlabel('使用的探视序列')
    return fig

