"""Entry, transfer and bending after a near aperture. Figures use actual histories."""
from chart import *

def face(p):
    n=p['facets'];r=.5*p['diameter']/np.cos(np.pi/n)
    x=np.asarray(p['transverse'])
    z=np.cross(x,p['normal'])
    a=(np.arange(n+1)+.5)*2*np.pi/n
    return np.asarray(p['c'])+r*(np.cos(a)[:,None]*x+np.sin(a)[:,None]*z)

@figure('joint_geom','同一组近远孔的初始视锥、偏轴量及倾斜孔边界')
def joint_geom():
    g=jget('data/scenes/curve_junction_dev/elbow_1821000.json.gz')
    a,b=g['scenes'][2],g['scenes'][7]
    fig,axes=lattice(1,2,width=11.25,height=4.2,space=.28,gridspec_kw={'width_ratios':[1,1.59]})
    q=axes[0,0]
    q.set_aspect('equal')
    for s,ink in [(b,SKY),(a,TEAL)]:
        p=s['ports'][0]
        f=face(p)
        q.plot(f[:,0],f[:,2],color=ink,lw=1.9,label='%d mm'%p['diameter'])
    q.add_patch(patches.Circle((0,0),radius=30,edgecolor=RED,facecolor='#fcf1f1',lw=1.8,zorder=-1))
    y=p['c'][1]+p['thickness']*.5
    dx=y*1.1;dz=y*.825
    q.add_patch(patches.Rectangle((-dx,-dz),2*dx,2*dz,facecolor='#f6ddb6',edgecolor=OCHRE,lw=1.3))
    q.scatter([0],[0],s=25,color=INK,zorder=5)
    q.scatter([p['c'][0]],[p['c'][2]],s=54,color=TEAL,marker='+',zorder=6)
    q.set_xlim(-43,60);q.set_ylim(-62,46)
    q.set_xticks([-40,-20,0,20,40,60]);q.set_yticks([-40,-20,0,20,40])
    q.set_xlabel('横坐标 x / mm');q.set_ylabel('高程 z / mm')
    q.legend(loc='lower center',ncol=2,frameon=True,facecolor='white',edgecolor='none',framealpha=1.,fontsize=10)
    title(q,'（a）首帧看不见偏心孔')
    ax=axes[0,1]
    d=np.array(g['direction']);d=d/np.linalg.norm(d)
    y=np.array([v['tip'] for v in g['witnesses'][a['path']]])
    for j,t in enumerate(sorted(a['ports'],key=lambda m:m['c'][1])):
        v=face(t);delta=.5*np.array(t['normal'])*t['thickness']
        for sign in [-1,1]:
            p=v+sign*delta
            r=p[:,[0,2]]@d
            color=TEAL if j==0 else BLUE
            ax.plot(p[:,1],r,lw=1.2,color=color,alpha=.83)
        ax.scatter([t['c'][1]],[np.array(t['c'])[[0,2]]@d],facecolor='white',edgecolor=color,s=22,linewidth=1.4,zorder=5)
    ax.plot(y[:,1],y[:,[0,2]]@d,color=OCHRE,lw=1.7,marker='o',ms=3.7,zorder=4)
    ax.axhline(0,lw=1,ls='--',color=GRAY)
    frame(ax,'y')
    ax.set_xlim(-45,340);ax.set_ylim(-60,96)
    ax.set_yticks([-40,-20,0,20,40,60,80]);ax.set_xlabel('纵坐标 y / mm');ax.set_ylabel('沿转向平面的投影 / mm')
    ax.legend(handles=[key(TEAL,'入口','',1.7),key(BLUE,'远孔','',1.7),key(OCHRE,'见证臂头','o',1.7)],
        loc='upper left',frameon=False,fontsize=10.3,ncol=2,columnspacing=1.,handletextpad=.45)
    title(ax,'（b）通过入口后还需沿深处的错孔转弯')
    return fig

@figure('joint_hold','前两段保持不动时，臂头已前出而入口处第五段接触')
def joint_hold():
    sys.path.insert(0,str(root/'audit'))
    import hold_gap as hh
    source('audit/hold_gap.py')
    sel='curve_junction_val'
    ident='elbow_1822000';idx=0
    base=Path('data')/sel/'parts'/sel/ident
    k0,k1='UniformKeep','UniformHand'
    w=jget('data/scenes/'+sel+'/'+ident+'.json.gz')['scenes'][idx]
    events=[jget(base/(t+'.json.gz'))[idx]['steps'][14] for t in (k0,k1)]
    assert events[0]['state']==events[1]['state']
    f=events[0]['execution'][-1]
    t=f['until_t'];o=w['geom'][f['obj']]
    normal=np.array(o['r'][0])
    gate=w['ports'][0]
    y0=gate['c'][1];h=.5*gate['thickness'];r=.5*gate['diameter']
    fig,a=lattice(1,2,width=11.3,height=4.3,space=.35)
    q=a[0,0]
    states=[events[0]['state'],events[1]['execution'][0]['command'],
           hh.blend(events[0]['state'],f['command'],t)]
    yy=np.linspace(-11,30,420)
    reach=r-np.sqrt(900-np.maximum(0,np.abs(yy-y0)-h)**2)
    q.fill_between(yy,reach,22,facecolor='#f8e6df',alpha=.95,zorder=-2)
    q.plot(yy,reach,color=OCHRE,lw=1.4,ls='--')
    q.text(10.2,6.27,'该侧接触区',color='#8e461b',fontsize=10.,ha='center')
    for state,c,lab in zip(states,[GRAY,TEAL,RED],['转弯前','全段拟合终点','保持两段的触壁证据']):
        sh=hh.Shape(state)
        j=np.repeat(np.arange(5),441);v=np.tile(np.linspace(0,1,441),5)
        p,d=sh.value(j,v)
        q.plot(p[:,1],(p-gate['c'])@normal,color=c,lw=2,label=lab)
    m=one(sel+'/held_brackets',tag=k0,id=ident,idx=0,where='monitored')
    near=float(m['y'])
    radial=(np.array([float(m[k]) for k in ('x','y','z')])-gate['c'])@normal
    q.scatter(near,radial,s=42,facecolor=RED,edgecolor='white',lw=1,zorder=6)
    q.set_xlim(-9,28);q.set_ylim(-1.3,8.3);q.set_xticks([-5,0,5,10,15,20,25])
    q.set_xlabel('纵坐标 y / mm');q.set_ylabel('沿碰撞侧法向的中心线投影 / mm')
    q.legend(loc='lower right',fontsize=9.8,frameon=True,facecolor='white',edgecolor='none',framealpha=.92)
    title(q,'（a）入口处的局部臂形')
    q=a[0,1]
    for tag,c,label in [(k1,TEAL,'全段拟合'),(k0,RED,'保持前两段')]:
        z=rows(sel+'/held_edge',tag=tag)
        x=np.array([float(r['time']) for r in z])
        y=np.array([float(r['hi']) for r in z])
        did=np.array([r['executed']=='1' for r in z])
        q.plot(x[did],y[did],lw=2.2,color=c,label=label)
        if not did.all():
            cond=x>=x[did][-1]
            q.plot(x[cond],y[cond],lw=1.8,color=c,ls='--')
            q.scatter([x[did][-1]],[y[did][-1]],facecolor=RED,edgecolor='white',s=47,zorder=5)
        q.annotate('%.3f'%y[-1],xy=(1,y[-1]),xytext=(3,0),textcoords='offset points',color=c,va='center',fontsize=10.5)
    q.axhline(0,color=INK,lw=1.1)
    q.set_xlabel('各自请求的关节插值参数');q.set_ylabel('整臂到入口的净距 / mm')
    q.set_xlim(-.02,1.22);q.set_ylim(-.37,2.7)
    q.set_xticks(np.linspace(0.,1.,6));frame(q,'y')
    q.legend(loc='upper right',fontsize=10.,frameon=True,facecolor='white',edgecolor='none')
    title(q,'（b）同一时刻发出的两条请求')
    return fig


@figure('trn_sectors','同九帧、同候选圆盘下改变入口层厚的逐扇区影响')
def trn_sectors():
    z1,z5=[rows('transit_layers/sectors',tag=k) for k in ('U1','U5')]
    need=np.array([float(r['needed']) for r in z5]);assert len(need)==144
    u1,u5=[np.array([float(q['measured']) for q in z])-need for z in (z1,z5)]
    j=np.arange(144)
    assert (u5<=0).sum()==8 and (u1>0).all()
    col=np.array([float(q['near'])<=11 and int(q['y'])==6 for q in z1]);assert col.sum()==98
    fig,slot=lattice(1,2,width=11.45,height=3.66,space=.27,gridspec_kw={'width_ratios':[1.95,1.]})
    q,t=slot[0]
    for a in (q,t):
        a.axhspan(-1.,0.,color='#f9e6e4',zorder=-1)
        a.axhline(0.,color=INK,lw=1.2)
        a.set_xlabel('扇区编号')
        frame(a,'y')
    q.set_ylabel('余量下界 / mm')
    q.plot(j,u5,color=OCHRE,lw=1.6,label='5 mm 层')
    q.plot(j,u1,color=TEAL,lw=1.6,label='1 mm 层')
    q.scatter(j[u5<=0],u5[u5<=0],color=RED,edgecolor='white',linewidth=.45,s=32,zorder=4)
    q.set(xticks=[0,24,48,72,96,120,143],xlim=(-1,144),ylim=(-.8,8))
    q.legend(ncol=2,frameon=False,loc='upper right',fontsize=10.5)
    title(q,'（a）固定 5 mm 层选出的最优圆盘')
    title(t,'（b）第 103 扇区邻域')
    t.set(xticks=[100,102,104,106],xlim=(99.5,106.5),ylim=(-.64,2.25))
    t.plot(j,u5,color=OCHRE,marker='o',lw=1.55,mec='white',mew=.65)
    t.plot(j,u1,color=TEAL,marker='o',lw=1.55,mec='white',mew=.65)
    t.axvline(103,color=GRAY,ls=':',lw=1.15,zorder=1)
    for val0,c,xy in [(u5[103],RED,(104.75,-.42)),(u1[103],TEAL,(103.,1.67))]:
        t.annotate(('%+.3f'%val0).replace('-','−'),(103,val0),xytext=xy,color=c,ha='center',va='center',fontweight='bold',
           bbox=dict(boxstyle='round,pad=.17',fc='white',ec='none'),arrowprops=dict(arrowstyle='-',lw=1.15,color=c))
    return fig


def xfr_rect(v,h):
    p=np.asarray(v['center'])+np.asarray(v['axis'])*h
    a=np.asarray(v['x'])*v['width']/2
    b=np.asarray(v['z'])*v['long']/2
    return np.vstack((p+a+b,p-a+b,p-a-b,p+a-b,p+a+b))
@figure('xfr_geom','首个斜缝与杆对场景的入口投影与实际可行见证')
def xfr_geom():
    fig,a=lattice(2,2,width=11.5,height=7.55,space=.20,vertical=.44,gridspec_kw={'width_ratios':[1,1.95]})
    for i,(code,start) in enumerate([('blindslot',2200000),('blindrod',2210000)]):
        g=jget('data/scenes/curve_external/%s_%d.json.gz'%(code,start))
        v=g['scenes'][2];near=v['aperture'];assert near['width']==66 and v['width']==70 and v['n']==5
        ax,b=a[i]
        ax.set_aspect('equal')
        ax.add_patch(patches.Circle((0,0),30,facecolor='#fcf1f1',edgecolor=RED,lw=1.8))
        x=xfr_rect(near,0.)
        ax.plot(x[:,0],x[:,2],color=TEAL,lw=1.9)
        y=near['center'][1]+near['thickness']/2
        ax.add_patch(patches.Rectangle((-y*1.1,-y*.825),y*2.2,y*1.65,facecolor='#f8ddb8',edgecolor=OCHRE,lw=1.2))
        ax.scatter([near['center'][0]],[near['center'][2]],s=59,marker='+',c=TEAL)
        ax.scatter([0],[0],s=20,c=INK,zorder=5)
        ax.set_xlabel('横向 x / mm');ax.set_ylabel('高程 z / mm')
        ax.set_xlim(-72,72);ax.set_ylim(-72,72)
        ax.set_xticks([-60,-30,0,30,60]);ax.set_yticks([-60,-30,0,30,60]);frame(ax,'both')
        title(ax,'（%s）入口投影    %d'%('ac'[i],start))
        d=np.array(g['direction']);d/=np.linalg.norm(d)
        def line(y,c,lw=1.25,**kw):b.plot(y[:,1],y[:,[0,2]]@d,color=c,lw=lw,**kw)
        t=np.array([o['tip'] for o in g['witnesses'][0]])
        b.axhline(0,c=GRAY,lw=1.,ls='--')
        for w in [near]+v['distal']:
            col=TEAL if w is near else BLUE
            if 'radius' in w:
                for sig in (-1,1):
                    x0=np.array(w['center'])+(w['width']/2+w['radius'])*np.array(w['x'])*sig
                    z=.5*w['long']*np.array(w['z'])
                    y=np.vstack((x0-z,x0+z))
                    line(y,col,3.1)
                    b.scatter(y[:,1],y[:,[0,2]]@d,s=12,fc=col,ec=col,zorder=4)
            else:
                for sig in (-1,1):line(xfr_rect(w,.5*sig*w['thickness']),col,1.)
            b.scatter([w['center'][1]],[np.array(w['center'])[::2]@d],s=25,marker='o',fc='white',ec=col,lw=1.4,zorder=4)
        line(t,OCHRE,1.95,ms=4.,marker='o',zorder=6)
        title(b,'（%s）%s与可行的臂尖轨迹'%('bd'[i],['斜缝边缘','成对杆轴'][i]))
        b.set_xlabel('纵向 y / mm');b.set_ylabel('沿弯曲方向投影 / mm')
        b.set_xlim(-45,335);b.set_xticks([0,50,100,150,200,250,300]);frame(b,'y')
        b.set_ylim(-110,150);b.set_yticks([-100,-50,0,50,100,150])
    return fig

