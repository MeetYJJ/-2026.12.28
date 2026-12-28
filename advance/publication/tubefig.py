"""Mechanistic controls and finite slope sets for the local gate."""
from chart import *
@figure('missed_rays','两个停止反例及逐格上界。左图的等值线由局部测点逐一计算。')
def missed_rays():
    sys.path.insert(0,str(root/'corridor'))
    from examples import natural_controls,rays
    from common import Pipe
    source('corridor/examples.py');source('corridor/gate.hpp');source('config/arm.json')
    d=natural_controls()
    def call(name):
        with Pipe(str(source('corridor/fixture'))) as p:
            return p(dict(p=[0.,0.,0.],cloud=d[name][0].tolist(),h=80.,echo=True))
    a=call('misaligned');b=call('bend')
    q=one('corridor/check_cases',case='bend',method='line')
    assert len(b['line']['cells'])==int(q['leaves'])
    fig=plt.figure(figsize=(10.5,3.42))
    grid=fig.add_gridspec(1,3,width_ratios=(1,1.04,1),wspace=.5,left=.035,right=.992)
    ax,ay,az=[fig.add_subplot(grid[0,i]) for i in range(3)]
    title(ax,'(a) 偏孔遗漏的方向')
    pts=np.array(a['cloud'])
    x=np.linspace(.22,.56,181);z=np.linspace(-.06,.28,181)
    X,Z=np.meshgrid(x,z);u=np.c_[X.ravel(),np.ones(X.size),Z.ravel()]
    D=np.zeros(len(u));norms=np.sum(pts**2,axis=1)
    for i in range(0,len(u),500):
        w=u[i:i+500]
        s=w@pts.T;de=np.sum(w*w,axis=1)[:,None]
        t=np.clip(s/de,0.,80.)
        D[i:i+len(w)]=np.sqrt(np.min(norms+t*(t*de-2*s),axis=1))
    D=D.reshape(X.shape)
    ax.contourf(X,Z,D,levels=[28.5,31],colors=[SEA])
    ax.contour(X,Z,D,levels=[28.5],colors=[TEAL],linewidths=1.35)
    ds=np.array([v[::2] for v in rays()])
    dens=np.array([[r*math.cos(t),r*math.sin(t)] for r in (.235,.47,.705,.94) for t in np.arange(64)*math.pi/32])
    ax.scatter(*dens.T,s=21,marker='x',color=GRAY,zorder=3,lw=1.2)
    ax.scatter(*ds.T,s=38,color=BLUE,zorder=4)
    center=d['misaligned'][1][::2]
    ax.scatter(*center,s=38,marker='+',color=RED,zorder=6,lw=1.8)
    sample=a['line']['line']['open']
    ax.scatter(*sample,marker='D',s=18,color=TEAL,zorder=5)
    ax.annotate('未被排除',xy=sample,xytext=(.257,.027),color=TEAL,arrowprops=dict(arrowstyle='->',color=TEAL))
    ax.text(.258,.24,'● 原方向',color=BLUE,fontsize=10)
    ax.text(.258,.208,'× 加密方向',color=GRAY,fontsize=10)
    ax.axis([x[0],x[-1],z[0],z[-1]]);ax.set_aspect(1)
    ax.set_xticks([.25,.35,.45,.55]);ax.set_yticks([0,.08,.16,.24])
    ax.set_xlabel('横向斜率  x');ax.set_ylabel('横向斜率  z')
    title(ay,'(b) 允许弯曲后的空隙')
    t=np.linspace(0.,80.,241)
    h=.00493*t*(80-t)/2.
    ay.fill_between(t,-2.11*t/80,2.11*t/80,facecolor=LIGHT,edgecolor=ASH,linewidth=.8)
    ay.plot(t,h,c=TEAL,lw=2.4,zorder=5)
    ay.axhline(0,color=GRAY,lw=.75,ls='--')
    for m,L,B in [(40.,h.max(),1.52),(80.,0.,2.11)]:
        ay.plot([m,m],[L+B,7],lw=3.8,c=RED,solid_capstyle='butt')
        ay.plot([m,m],[-3.5,L-B],lw=3.8,c=RED,solid_capstyle='butt')
        ay.plot([m,m],[L+B,L-B],lw=1.2,c=RED,ls=':')
        ay.scatter(m,L,s=28,facecolor='white',edgecolor=TEAL,zorder=6,lw=1.45)
    ay.text(1,5.9,'弯曲中心线',color=TEAL,fontsize=10)
    ay.text(2,-2.88,'末环内侧直线束',color=GRAY,fontsize=10)
    ay.set_xlim(0,86);ay.set_ylim(-3.5,7)
    ay.set_yticks([-2,0,2,4,6]);ay.set_xticks([0,20,40,60,80])
    ay.set_xlabel('前进深度 t / mm');ay.set_ylabel('侧移 x / mm')
    ay.set_aspect(8.2)
    title(az,'(c) 全部直线的阻挡证据')
    cm1=colors.LinearSegmentedColormap.from_list('groups',[SEA,SKY,BLUE,INK],N=256)
    for leaf in b['line']['cells']:
        v=np.asarray(leaf['v']);r=leaf['a']
        az.add_patch(patches.Rectangle(v-r,2*r,2*r,color=cm1(min(1.,max(0.,(leaf['U']-19)/9.5))),lw=0))
        az.add_patch(patches.Rectangle(v-r,2*r,2*r,edgecolor='white',fill=False,lw=.9))
    az.add_patch(patches.Circle((0,0),.94,ec=OCHRE,lw=1.75,fill=False))
    az.set_aspect(1);az.set_xlim(-.94,.94);az.set_ylim(-.94,.94)
    az.set_xticks([-.94,0,.94]);az.set_yticks([-.94,0,.94])
    az.set_xlabel('横向斜率  x');az.set_ylabel('横向斜率  z')
    return fig

@figure('point_slack','验证直管中第一个带有全回波见证的新增风险状态。左图为连续斜率盘，两图同一方向。')
def slack_case():
    from scipy.spatial import cKDTree
    from batch import task_request,Pipe
    source('scripts/batch.py');source('config/arm.json')
    source('stop/spatial.py')
    sys.path.insert(0,str(root/'stop'))
    from spatial import rebuild
    name='curve_direct_val'
    row=next(r for r in rows('slack/main/'+name+'/details.csv.gz') if int(r['raw_valid']) and int(r['added']))
    cfg=jget('data/'+name+'/run.json')
    i=int(row['idx']);f=int(row['time'])
    w=jget('data/scenes/'+name+'/'+row['id']+'.json.gz')['scenes'][i]
    path=source('archive/YLD01/'+cfg['program'])
    item=jget(row['source'])[i]
    assert row['id']=='plain_2320000' and i==8 and f==0 and item['summary']['status']=='contact'
    with Pipe(path) as sim:
        out=sim(dict(task_request(cfg,'Arc',name,row,i,w),full=True))
    seq=out['steps'][:f+1];p=np.array(seq[-1]['state']['tip'])
    from replays import subset
    source('scripts/replays.py');subset(item,out)
    pts=rebuild(seq);assert len(pts)==int(row['all'])
    x=float(row['raw_x']);z=float(row['raw_z']);v=np.array([x,1.,z]);H=float(row['H'])
    t=np.linspace(0,H,8001);C=math.pi*5/36/88*(1+.94**2)**1.5
    a=cKDTree(pts,balanced_tree=False).query(p+t[:,None]*v[None,:])[0]
    e=.5*C*t*(H-t);b=a+e
    assert a.min()<28.5 and b.min()>float(row['raw_low'])-1.e-7
    fig=plt.figure(figsize=(10.5,3.37))
    grid=fig.add_gridspec(1,3,width_ratios=(.89,1.15,1.15),wspace=.32,left=.06,right=.99)
    ax,ay,az=[fig.add_subplot(grid[0,i]) for i in range(3)]
    title(ax,'(a) 固定平均方向')
    ax.add_patch(patches.Circle((0,0),.94,ec=BLUE,fc=LIGHT,lw=1.45))
    ax.plot([0,x],[0,z],c=RED,lw=1.7)
    ax.scatter(x,z,s=43,c=RED,zorder=4)
    ax.scatter(0,0,s=21,c=INK)
    ax.set_xlim(-1.03,1.03);ax.set_ylim(-1.03,1.03);ax.set_aspect(1)
    ax.set_xticks([-.94,0,.94]);ax.set_yticks([-.94,0,.94])
    ax.set_xlabel('横向斜率  x');ax.set_ylabel('横向斜率  z')
    ax.text(0,.42,'(−0.231, −0.911)',color=RED,fontsize=10,ha='center')
    title(ay,'(b) 首帧全部回波')
    title(az,'(c) 近壁区放大')
    for k in [ay,az]:
        k.fill_between(t,a,b,color=SEA,zorder=0)
        k.plot(t,a,c=BLUE,lw=2,label='最近距离')
        k.plot(t,b,c=TEAL,lw=2,label='加曲率余量')
        k.axhline(28.5,ls='--',lw=1.35,c=RED);k.set_xlabel('相对纵深  / mm')
        k.grid(axis='y')
    ay.legend(loc='upper right',fontsize=9.2)
    ay.set_xlim(0,80);ay.set_ylim(21,75)
    ay.set_xticks([0,20,40,60,80]);ay.set_ylabel('距离  / mm')
    ay.text(2,29.7,'28.5 mm',color=RED,fontsize=10)
    az.set_xlim(62,80);az.set_ylim(23.8,33.4);az.set_xticks([62,68,74,80])
    j=np.argmin(b)
    az.scatter(t[j],b[j],color=TEAL,s=36,ec='white',lw=.6,zorder=4)
    az.annotate('加余量后均超阈值',xy=(t[j],b[j]),xytext=(66.5,31.6),fontsize=10,color=TEAL,
               arrowprops=dict(arrowstyle='->',color=TEAL))
    az.text(62.5,25.7,'直线低至 %.2f mm'%a.min(),fontsize=9.8,color=BLUE)
    return fig


@figure('two_supports','两回波共同限制弯曲的方向。对每个间隔调用实算程序并独立复算。')
def two_supports():
    from common import Pipe
    source('duet/duet.hpp');source('corridor/gate.hpp');source('duet/check.py')
    ds=np.linspace(0.,40.,161);yp=40+ds;H=80.;a=.005;C=25*math.pi/180/88*(1+.94**2)**1.5
    vals=[]
    def kernel(x,s):return min(x,s)*(H-max(x,s))/H
    with Pipe(str(source('duet/fixture'))) as run:
        for y in yp:
            r=run(dict(probe=dict(x=40,y=y,v=[0.,0.],a=a,w=.5),p=[0.,0.,0.],h=H,
                        cloud=[[24.,40.,0.],[-24.,y,0.]]))
            vals.append([math.sqrt(r['B']),math.sqrt(min(r['one'],r['two'])),math.sqrt(r['separate'])])
            top=np.array([40.,y]);h=C*top*(H-top)/2
            knots=[0,40.,y,H]
            common=24*C*np.trapz([abs(kernel(y,s)-kernel(40,s)) for s in knots],knots)
            base=576+np.mean((np.sqrt(2)*a*top+h)**2)+24*a*(y-40)
            alone=(np.hypot(24+a*top,a*top)+h)**2
            assert np.allclose([base+common,base+24*sum(h),*alone],[r[k] for k in ['B','separate','one','two']],atol=3.e-9,rtol=0.)
    vals=np.array(vals)
    fig,ax=lattice(1,2,9.5,3.48,.34,gridspec_kw={'width_ratios':[1,1.28]})
    v,w=ax[0];frame(v,'y');frame(w,'y')
    s=np.linspace(0,80,401)
    p=12*np.minimum(s,40)*(H-np.maximum(s,40))/H
    q=-12*np.minimum(s,44)*(H-np.maximum(s,44))/H
    v.plot(s,p,color=BLUE,lw=2.25,label='首点')
    v.plot(s,q,color=OCHRE,lw=2.25,label='次点')
    v.axhline(0,color=ASH,lw=.8)
    v.fill_between(s,0,np.abs(p+q),color=TEAL,alpha=.18)
    v.plot(s,np.abs(p+q),color=TEAL,lw=2.1,label='合成后取模')
    v.set(xlim=(0,80),ylim=(-270,269),xticks=[0,20,40,60,80],xlabel='积分位置 s / mm',ylabel='横向分量 / mm²')
    v.text(13,156,'首点',color=BLUE);v.text(16,-231,'次点',color=OCHRE)
    v.text(39,46,'合成后取模',ha='center',color=TEAL,fontsize=10.6)
    v.axvline(40,lw=1,color=ASH,ls=':');v.axvline(44,lw=1,color=ASH,ls=':')
    title(v,'(a) 相差 4 mm 的两个深度')
    w.axhline(28.5,color=RED,lw=1.1,ls='--')
    for i,(c,ls,label) in enumerate([(TEAL,'-','双点联合'),(BLUE,'-','两单点择小'),(OCHRE,'--','偏移独立')]):
        w.plot(ds,vals[:,i],color=c,lw=2.2,ls=ls)
        w.scatter([4],[vals[16,i]],s=31,color=c,edgecolors='white',zorder=4)
    w.set(xlim=(0,40),ylim=(23.6,35.8),xticks=range(0,41,8),yticks=[24,26,28,30,32,34],
          xlabel='两点的纵深差 / mm',ylabel='距离上界 / mm')
    title(w,'(b) 第二个测点沿纵向远离')
    w.text(.7,28.85,'阈值 28.5',color=RED,fontsize=10.1)
    w.text(14,26.58,'双点联合',color=TEAL,ha='center')
    w.text(26,25.42,'两单点择小',color=BLUE,ha='center')
    w.text(31,33.27,'偏移独立',color=OCHRE,ha='center')
    return fig

