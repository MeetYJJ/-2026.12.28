"""Clearance decisions and physically occluded entrance rim."""
from chart import *
def wall_case(tag):
    path='data/workarc_plain/parts/workarc_plain/plain_968000/'+tag+'.json.gz'
    q=jget(path)[0]
    plan=q['steps'][0]
    assert len(plan['execution'])==1 and plan['state']['feed']==0
    command=plan['execution'][0]
    return command
def tip(s,t):
    from scipy.spatial.transform import Rotation
    p=np.array([0.,s['feed']*t-470.,0.]);r=np.eye(3)
    for a,b in np.reshape(s['q'],(5,2))*t:
        q=np.array([b,0,a]);angle=np.linalg.norm(q)
        p+=r@Rotation.from_rotvec(q*.5).apply([0.,88*np.sinc(angle/(2*np.pi)),0.])
        r=r@Rotation.from_rotvec(q).apply(np.eye(3)).T
    return p
@figure('lip_contact','直管入口旁第一次触壁与原计划端点')
def lip_contact():
    w=jget('data/scenes/workarc_plain/plain_968000.json.gz')['scenes'][0]
    assert w['width']==88 and w['n']==1
    p=wall_case('P0');r=wall_case('Active')
    assert not p['uncertified'] and not 'stop' in r
    t=p['until_t'];o=w['geom'][p['obj']]
    assert o['tag']=='wall' and np.array_equal(o['r'],np.eye(3))
    c=np.array(o['c']);h=np.array(o['h'])
    v=tip(p['command'],t);edge=np.clip(v,c-h,c+h)
    assert np.linalg.norm(edge-v)<=30
    assert abs(edge[1])<1.e-8 and abs(v[2]-edge[2])<1.e-8
    fig,axes=lattice(1,2,width=9.5,height=4.0,space=.33)
    a,b=axes[0]
    title(a,'(a)  首帧视锥与入口边缘')
    a.fill([-49.5,0,49.5],[45,0,45],color='#dbe9f5',lw=0,zorder=0)
    a.add_patch(patches.Rectangle((-50,0),6,46,color=INK,zorder=1))
    a.add_patch(patches.Rectangle((44,0),6,46,color=INK,zorder=1))
    for s0 in [-1,1]:a.plot([0,s0*44],[0,40],c=SKY,ls='--',lw=1)
    a.plot(0,0,marker='s',color=BLUE,ms=5)
    a.plot([edge[0],v[0]],[edge[1],v[1]],c=RED,lw=1.2,ls=':')
    a.add_patch(patches.Circle((v[0],v[1]),30,facecolor='#fdf0eb',edgecolor=RED,lw=1.35,alpha=.7,zorder=0))
    a.text(0,28,'首帧视锥',color=BLUE,ha='center',fontsize=10)
    a.annotate('触壁点',xy=edge[:2],xytext=(-84,17),color=RED,arrowprops={'arrowstyle':'->','color':RED,'lw':1.1})
    for e,cc,name in [(r,TEAL,'R2'),(p,BLUE,'P0')]:
        z=e['command'];pts=np.array([tip(z,u) for u in np.linspace(0,1,201)])
        assert np.linalg.norm(pts[-1]-z['tip'])<1.e-8
        a.plot(*pts[:,:2].T,c=cc,ls='--' if cc==BLUE else '-',lw=1.6)
        a.plot(*pts[-1,:2],marker='x' if cc==BLUE else 's',c=cc,ms=7)
        if cc==BLUE:
            a.text(pts[-1,0]-10,pts[-1,1]-13,'计划端点',ha='left',color=BLUE,fontsize=10)
        else:a.text(pts[-1,0]+6,pts[-1,1]-6,'R2',color=TEAL)
    pts=np.array([tip(p['command'],u) for u in np.linspace(0,t,81)])
    a.plot(*pts[:,:2].T,c=RED,lw=2.5)
    a.plot(*v[:2],marker='o',c=RED,ms=6)
    a.plot(*edge[:2],marker='o',c=RED,ms=6)
    a.text(-23,-40,'P0',color=RED);a.text(11,-37,'初态',ha='center',color=INK,fontsize=10)
    a.plot(0,-30,marker='o',c=INK,ms=5)
    a.set_aspect('equal');a.set_xlim(-91,59);a.set_ylim(-57,45)
    a.set_xlabel('横向 x / mm');a.set_ylabel('纵向 y / mm')
    title(b,'(b)  运动中臂头球与侧壁的间隙')
    def offsets(o):
        c=np.array(o['c']);h=np.array(o['h'])
        return np.array([c-h,c+h])
    boxes=[offsets(o) for o in w['geom'] if o['tag']=='wall']
    assert len(boxes)==4
    def gap(cmd,u):
        x=tip(cmd,u)
        return min(np.linalg.norm(x-np.clip(x,lo,hi)) for lo,hi in boxes)-30
    for v0,cc in [(p,BLUE),(r,TEAL)]:
        u=np.linspace(0,1,301);d=np.array([gap(v0['command'],q) for q in u])
        b.plot(u,d,c=cc,lw=1.7,ls='--' if cc==BLUE else '-')
        if cc==BLUE:
            uh=np.linspace(0,t,111)
            b.plot(uh,[gap(p['command'],q) for q in uh],color=RED,lw=2.2)
    b.axhline(0,color=GRAY,lw=.9)
    b.plot(t,gap(p['command'],t),'o',ms=7,color=RED)
    b.annotate('首次接触附近',xy=(t,0),xytext=(.43,7),color=RED,fontsize=10,arrowprops={'arrowstyle':'->','color':RED,'lw':1.1})
    b.set_xlim(0,1);b.set_xlabel('指令插值比例');b.set_ylabel('球面到侧壁 / mm');frame(b,'y')
    legend(fig,[key(RED,'P0 至接触',None,2),key(BLUE,'P0 未执行段',None,1.7,'--'),key(TEAL,'R2 首步',None,1.9)],-.18,3)
    return fig
