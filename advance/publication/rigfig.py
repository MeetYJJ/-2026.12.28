#!/usr/bin/python3
"""Physical geometry and measurement illustrations from the archived records."""
from chart import *
from scipy.spatial import ConvexHull
from replays import fk

def hull(a,x,y,r,**opts):
    t=np.linspace(0,2*np.pi,100)[:-1]
    v=r*np.stack([np.cos(t),np.sin(t)],axis=1)
    pts=np.r_[np.asarray(x)[None,:]+v,np.asarray(y)[None,:]+v]
    edge=ConvexHull(pts).vertices
    return a.add_patch(patches.Polygon(pts[edge],closed=True,**opts))
def axis(a,x,y,r=30,fill=SEA,c=TEAL,alpha=1):
    hull(a,x,y,r,fc=fill,ec=c,lw=1.25,alpha=alpha)
    a.plot([x[0],y[0]],[x[1],y[1]],color=c,ls='--',lw=1.1)
def measure(a,x,y,caption,c=GRAY,offset=(0,4)):
    a.annotate('',x,y,arrowprops=dict(arrowstyle='<->',lw=1.05,color=c,shrinkA=0,shrinkB=0))
    a.text((x[0]+y[0])/2+offset[0],(x[1]+y[1])/2+offset[1],caption,ha='center',va='bottom',fontsize=10.4,color=c)
def trace(run,scene,num,tag='R2'):
    path=Path('data')/run/'parts'/'test'/scene/(tag+'.json.gz')
    o=jget(path)[num]
    assert digest(path)==jget(path.with_suffix('.ok'))['hash']
    return o
def rays_at(depth):
    m=jget('config/arm.json')['sensor'];u,v=m['width'],m['height']
    d=np.asarray(depth).reshape(v,u)
    y,x=np.indices((v,u))
    V=np.stack([m['tan_x']*((2*x+1)/u-1),np.ones_like(y),m['tan_z']*(1-(2*y+1)/v)],axis=2)
    V/=np.linalg.norm(V,axis=-1)[:,:,None]
    return d,V
@figure('arm','等效臂外形、导孔角度与一次真实前进')
def arm():
    cfg=jget('config/arm.json')['arm']
    fig=plt.figure(figsize=(9.5,5.7))
    gs=GridSpec(2,2,height_ratios=[.95,1.],width_ratios=[2.76,1.],hspace=.33,wspace=.22)
    a=fig.add_subplot(gs[0,0]);a.axis('off');a.set_aspect('equal')
    title(a,'(a)  直态外形与轴线长度 / mm')
    p=np.array(cfg['base']);r=cfg['radius'];L=cfg['length'];start=p[1];tip=start+5*L
    axis(a,[start,0],[tip,0],r)
    a.set_xlim(-538,48);a.set_ylim(-100,97)
    for i in range(6):
        y=start+L*i
        a.add_patch(patches.Circle((y,0),11,fc='white',ec=TEAL,lw=1.2))
        a.add_patch(patches.Circle((y,0),3.4,fc=TEAL,ec='none'))
        if i<5:a.text(y,-22,str(i+1),ha='center',va='center',fontsize=9.8,color=TEAL)
    a.add_patch(patches.Circle((-10,0),10,fc=BLUE,ec='none'))
    a.plot(0,0,'o',ms=4.8,color=OCHRE)
    for x in [start-r,tip+r]:a.plot([x,x],[0,75],color=ASH,lw=.8,ls=':')
    measure(a,[start-r,66],[tip+r,66],'500')
    for x in [start,start+L,tip]:a.plot([x,x],[-35,-74],color=ASH,lw=.8)
    measure(a,[start,-62],[start+L,-62],'88')
    measure(a,[start+L,-62],[tip,-62],'4 × 88')
    measure(a,[24,-30],[24,30],'60',offset=(9,33))
    a.annotate('光心',xy=(0,0),xytext=(-38,-89),va='baseline',ha='center',color=BLUE,
        arrowprops={'arrowstyle':'-','color':BLUE,'lw':1.})
    b=fig.add_subplot(gs[0,1]);b.axis('off');b.set_aspect('equal');title(b,'(b)  截面与导孔 / mm')
    b.set_xlim(-35,35);b.set_ylim(-35,35)
    for rr,cc in [(30,TEAL),(20,ASH)]:
        b.add_patch(patches.Circle((0,0),rr,fill=False,ec=cc,ls='-' if rr==30 else ':',lw=1.15))
    for i,c in enumerate([TEAL,BLUE,RED,PURPLE,OCHRE]):
        for j in range(4):
            phi=(i-2)*cfg['stagger_rad']+j*np.pi/2
            x,y=cfg['guide_r']*np.array([math.cos(phi),math.sin(phi)])
            b.add_patch(patches.Circle((x,y),1.23,fc=c,ec='none'))
    t=np.pi/4
    for rr,aa in [(20,-t),(30,t)]:
        b.plot([0,rr*np.cos(aa)],[0,rr*np.sin(aa)],color=GRAY,lw=.95)
        b.text(4.3,10 if aa>0 else -11,str(rr),ha='center',va='center',fontsize=10,color=GRAY)
    b.scatter([0],[0],s=8,c=INK)
    c=fig.add_subplot(gs[1,:]);title(c,'(c)  错孔隔板一次插入的水平投影')
    traj=trace('confirm','matrix_510011',12)
    c.set_aspect('equal');c.set_xlim(-513,425);c.set_ylim(-121,114)
    c.axvspan(260,420,ymin=(21/235),ymax=(221/235),color=LIGHT,zorder=-5)
    c.axvline(0,c=GRAY,lw=.95,ls='--');c.axvline(310,c=RED,lw=.95,ls='--')
    c.text(-9,83,'入口',color=GRAY,ha='right',va='center')
    c.text(306,83,'目标球心纵深',color=RED,ha='right',va='center')
    tips=np.array([t['state']['tip'] for t in traj['steps']])
    for j,cc in [(0,ASH),(8,SKY),(-1,TEAL)]:
        st=traj['steps'][j]['state'];path=np.asarray(fk(st['q'],st['feed'],False)[0])
        assert np.linalg.norm(path[-1]-st['tip'])<1e-7
        pp=path[:,[1,0]]
        for x,y in zip(pp[:-1],pp[1:]):
            hull(c,x,y,r,ec=None,fc=cc,lw=0,alpha=.115)
        c.plot(pp[:,0],pp[:,1],color=cc,marker='o',mfc='white',ms=4.1,lw=1.65)
        c.text(pp[0,0],-68,'s = %d'%st['feed'],color=cc,ha='left',fontsize=10.35)
    c.plot(tips[:,1],tips[:,0],c=OCHRE,marker='.',ms=3.7,lw=1.45)
    c.text(130,-89,'末端轨迹',color=OCHRE,ha='center',fontsize=10.4)
    c.set_xlabel('前进方向 Y / mm');c.set_ylabel('X / mm')
    c.set_yticks([-100,0,100])
    return fig


@figure('entry_views','同一入口下嵌套障碍与首帧量程')
def views():
    fig,axs=lattice(2,4,width=10.1,height=3.15,space=.12,vertical=.43)
    maps=ramp('#112d48','#1e6286','#188d89','#71bd98','#f1d081','#fedda5')
    maps.set_bad('#c7cfd6')
    for row,(scene,label) in enumerate([('matrix_510011','隔板'),('duct_520025','横管')]):
        cells0=jget('data/entry/confirm/'+scene+'.json.gz')['rows']
        for col,j in enumerate((3,0,15,12)):
            z=cells0[j]
            reg=one('entry/confirm/axis',id=scene,idx=j)
            d,_=rays_at(z['depth'])
            ax=axs[row,col]
            im=ax.imshow(np.where(d<0,np.nan,d),origin='upper',cmap=maps,vmin=0,vmax=600,aspect='equal')
            ax.set_xticks([]);ax.set_yticks([])
            for sp in ax.spines.values():sp.set_visible(False)
            n=reg['n'];width=reg['width'];quant=' 片' if row==0 else ' 根'
            title(ax,n+quant+' · '+width+' mm',7)
            if not col:ax.set_ylabel(label+'数' if row==0 else '突出'+label+'数')
            assert np.count_nonzero(d>0)==int(z['valid'])
            assert int(z['valid'])==int(reg['valid'])
    bar=fig.add_axes([.24,-.026,.54,.038])
    cd=fig.colorbar(im,cax=bar,orientation='horizontal',ticks=np.arange(0,601,100))
    cd.set_label('深度射线首交量程 / mm')
    return fig
@figure('difficulty','按轴向扫掠判断必须绕开障碍的变体数')
def straight_gap():
    fig,axes=lattice(1,2,width=8.65,height=2.93,space=.31)
    for j,(f,metric,ylabel) in enumerate([('matrix','孔短边 / mm','隔板数'),('duct','管道宽度 / mm','横管数')]):
        a=axes[0,j];title(a,['(a)  错位孔板','(b)  弯折管道'][j])
        r=rows('entry/confirm/cells',family=f,tag='R2')
        ns=sorted({int(x['n']) for x in r});ws=sorted({int(x['width']) for x in r})
        data=np.array([[int(one('entry/confirm/cells',family=f,tag='R2',n=n,width=w)['obstructed']) for w in ws] for n in ns])
        assert all(int(x['episodes'])==200 for x in r)
        cell(a,data,DEEP,(90,200),ws,ns,'{:.0f}')
        a.set_xlabel(metric);a.set_ylabel(ylabel)
    return fig
@figure('path_limits','相同相机位姿的不同构型及薄板插值间隙')
def limits():
    res=jget('analysis/mechanisms/same_pose.json')
    cfg=jget('config/arm.json')['arm']
    r=cfg['radius']
    fig=plt.figure(figsize=(9.5,6.0))
    gs=GridSpec(2,2,hspace=.63,wspace=.34,height_ratios=[1.,1.25])
    a=fig.add_subplot(gs[0,:]);a.set_aspect('equal')
    title(a,'(a)  相机位姿相同，臂身与立柱的间隙不同')
    a.set_xlim(-223,310);a.set_ylim(-56,56)
    o=res['scene']['geom'][0]
    a.add_patch(patches.Rectangle((o['c'][1]-o['h'][1],o['c'][0]-o['h'][0]),2*o['h'][1],2*o['h'][0],fc=OCHRE,ec=INK,lw=.7,zorder=10))
    for i,(end,co) in enumerate(zip(res['ends'],[TEAL,RED])):
        p=np.asarray(end['line'])[:,[1,0]]
        for x,y in zip(p[:-1],p[1:]):hull(a,x,y,r,ec=co,fc=co,lw=.85,alpha=.125)
        a.plot(p[:,0],p[:,1],color=co,marker='o',lw=1.6,mfc='white',ms=4.9)
        a.text(-174,(-1 if i==0 else 1)*41,('正向' if i==0 else '镜像')+'    %+.2f mm'%end['truth_gap'],color=co,va='center')
    a.annotate('立柱',xy=(80,34),xytext=(140,42),color=OCHRE,ha='center',va='center',
               arrowprops={'arrowstyle':'->','color':OCHRE,'lw':1.})
    a.scatter([res['ends'][0]['cam']['p'][1]],[0],s=36,c=INK)
    a.text(282,19,'光心',color=INK,ha='center')
    a.set_xlabel('Y / mm');a.set_ylabel('X / mm');a.set_yticks([-40,0,40])
    b=fig.add_subplot(gs[1,0]);title(b,'(b)  薄板转向的最小间隙 / mm')
    seq=rows('mechanisms/edge_profile',scale=1)
    t=np.array([float(x['t']) for x in seq])
    b.axhspan(-1.0,0,color='#fbefeb',zorder=-9)
    b.axhline(0,c=GRAY,lw=1)
    b.plot(t,[float(x['real']) for x in seq],label='解析几何',c=RED,lw=2.3)
    b.plot(t,[float(x['map']) for x in seq],label='历史点云',c=BLUE,ls='--',lw=1.55)
    touch=float(rows('mechanisms/edge_resolution',scale=1)[0]['analytic'])
    b.scatter([touch],[0],c=RED,s=26,zorder=6)
    b.annotate('首触 %.3f'%touch,xy=(touch,0),xytext=(.47,.57),color=RED,
              arrowprops=dict(arrowstyle='-',lw=.88,color=RED),ha='center',fontsize=10)
    b.set_xlabel('直连插值参数');b.set_xlim(0,1);b.set_ylim(-.9,1.6);b.set_xticks([0,.25,.5,.75,1]);frame(b,'y')
    b.legend(loc='upper center',ncol=2,bbox_to_anchor=(.5,-.26),columnspacing=.95,handlelength=1.8)
    c=fig.add_subplot(gs[1,1]);title(c,'(c)  同一转向命令的路径结果')
    ys=['64 × 48','128 × 96','256 × 192','仅末帧']
    names(c,ys);v=[one('mechanisms/edge_cases',scale=i,mode='full') for i in [1,2,4]]
    v.append(one('mechanisms/edge_cases',scale=1,mode='single'))
    acc=np.zeros(4)
    for tag,label,co in [('arrived','绕行',TEAL),('path_budget','未解',GRAY),('contact','接触',RED)]:
        uu=np.array([int(r[tag]) for r in v])
        c.barh(np.arange(4),uu,left=acc,height=.65,color=co,label=label)
        for i,n in enumerate(uu):
            if n:c.text(acc[i]+n/2,i,str(n),ha='center',va='center',color='white',fontsize=10.4)
        acc+=uu
    assert np.all(acc==128)
    c.set_xlim(0,128);c.set_xticks([0,32,64,96,128]);c.set_xlabel('同一实例的多次路径尝试')
    c.legend(ncol=3,loc='upper center',bbox_to_anchor=(.5,-.26),columnspacing=.96,handlelength=1.3)
    return fig


@figure('mirror_probe','首帧不可分的入口、换视后的近回波与见证轨迹')
def mirror():
    streams={wall:jget('data/twin_follow/peek_pos/'+wall+'.json.gz') for wall in ['right','left']}
    v={k:w['episode']['steps'] for k,w in streams.items()}
    assert v['left'][0]['range']==v['right'][0]['range']
    assert v['left'][1]['state']==v['right'][1]['state']
    fig=plt.figure(figsize=(9.45,5.9))
    gs=GridSpec(2,3,height_ratios=[1.,1.25],wspace=.22,hspace=.55)
    cmap=ramp(RED,'#f2bb8b','#d6e4e3','#648caa',BLUE)
    cmap.set_bad('#f1f4f6')
    for i,(name,t,cap) in enumerate([('right',0,'(a)  两侧的首帧'),('right',1,'(b)  右探 · 障碍在右'),('left',1,'(c)  右探 · 障碍在左')]):
        ax=fig.add_subplot(gs[0,i])
        title(ax,cap)
        d,V=rays_at(v[name][t]['range'])
        im=ax.imshow(np.where(d<0,np.nan,d),cmap=cmap,vmin=0,vmax=600,aspect='equal')
        ax.set_xticks([]);ax.set_yticks([])
        for s in ax.spines:s and ax.spines[s].set_visible(False)
        near=np.sum((d>0)&(d<30))
        assert near==int(one('mechanisms/twin_poses',key='peek_pos',wall=name,tick=t)['near'])
        ax.set_xlabel('30 mm 内回波    %d'%near)
    a=fig.add_subplot(gs[1,:])
    title(a,'(d)  探视后按新图选向，分四步横移')
    for wall,c,s,what in [('right',TEAL,1,'右障碍，向左行进'),('left',BLUE,-1,'左障碍，向右行进')]:
        obs=streams[wall]['input']['scene']['geom']
        geom=next(o for o in obs if o['c'][1]<10)
        x0,y0=(np.array(geom['c'])-geom['h'])[:2]
        x1,y1=(np.array(geom['c'])+geom['h'])[:2]
        a.add_patch(patches.Rectangle([y0,x0],y1-y0,x1-x0,fc=c,alpha=.8,ec='none'))
        points=np.array([r['state']['tip'] for r in v[wall]])
        a.plot(points[:,1],points[:,0],'-o',c=c,lw=1.7,ms=4.8,mfc='white',label=what)
        a.text(167,-38*s,what,color=c,ha='center',va='center',fontsize=10.6)
        assert streams[wall]['episode']['summary']['status']=='success'
    a.axvline(310,ls='--',color=GRAY,lw=1)
    a.text(302,0,'目标深度',ha='right',va='center',color=GRAY,fontsize=10.6)
    segment=np.array([t['state']['tip'] for t in v['right'][:2]])
    a.annotate('首次换视',xy=segment[-1,[1,0]],xytext=(59,3),color=OCHRE,
           arrowprops=dict(arrowstyle='->',color=OCHRE,lw=1.),ha='center')
    a.plot(segment[:,1],segment[:,0],'-o',c=OCHRE,lw=2.2,ms=4,zorder=7)
    a.set_ylabel('球心 X / mm');a.set_xlabel('球心纵深 Y / mm')
    a.set_xlim(-50,335);a.set_ylim(-46,46);a.set_yticks([-40,-20,0,20,40]);a.set_xticks([-30,0,50,100,150,200,250,310])
    frame(a,'y')
    return fig
@figure('circular','三腔圆孔的板后观测与末端纵深')
def chamber():
    keys=['small','nominal','narrow','clear62','wider','chamber','large','front','straight']
    stats=[one('chamber/nominal',world=k,tag='R2') for k in keys]
    labels=['%s / %s'%(r['front'],r['gate'])+(' 同轴' if r['offset']=='0' else '') for r in stats]
    fig,axes=lattice(1,2,width=9.4,height=4.6,space=.23)
    a,b=axes[0]
    title(a,'(a)  首个内隔板后的有效测线覆盖')
    title(b,'(b)  回合结束时的末端纵深')
    frame(a);frame(b);names(a,labels);names(b,labels);b.set_yticklabels([])
    a.set_ylabel('入口直径 / 隔板孔径  (mm)')
    acc=np.zeros(len(stats))
    for part,c in [('post0',ASH),('added',TEAL)]:
        v=np.array([100.*int(x[part])/int(x['post_total']) for x in stats])
        a.barh(np.arange(len(stats)),v,left=acc,color=c,height=.58)
        acc+=v
    for i,end in enumerate(acc):a.text(end+1.1,i,'%.1f'%end,va='center',fontsize=10.5)
    a.set_xlim(0,91);a.set_xlabel('板后任务格 / %')
    for j,co,ls in [(0,GRAY,'-'),(800./3.,GRAY,':'),(310,GRAY,'--')]:
        b.axvline(j,color=co,ls=ls,lw=1.05)
    marks={'success':('o',TEAL,'抵达'),'contact':('X',RED,'接触'),'no_endpoint':('s',OCHRE,'无端点'),'budget':('^',PURPLE,'耗尽')}
    for i,r in enumerate(stats):
        x=float(r['y'])
        m,c,_=marks[r['status']]
        b.plot([0,x],[i,i],c=c,lw=2.2,alpha=.54)
        b.plot(x,i,marker=m,c=c,ms=7.3,mew=.52,mec='white',zorder=4)
        b.text(x+11,i,'%.1f'%x,color=c,va='center',fontsize=10.4)
    b.set_xlim(-28,400);b.set_xticks([0,100,200,310]);b.set_xlabel('球心纵深 Y / mm')
    legend(fig,[swatch(ASH,'初始'),swatch(TEAL,'新增')]+[key(co,tag,m) for m,co,tag in marks.values()],-.118,n=6)
    return fig
@figure('circular_scales','三腔圆孔在七组数值条件下的复算')
def chamber_check():
    keys=['small','nominal','narrow','clear62','wider','chamber','large','front','straight']
    x=['half','base','twice','v4','v12','coarse','fine']
    r=[[one('chamber/all',world=k,tag='R2',variant=v) for v in x] for k in keys]
    y=['%s / %s'%(q[0]['front'],q[0]['gate'])+(' 同轴' if q[0]['offset']=='0' else '') for q in r]
    fig,aa=lattice(width=9.0,height=4.3)
    a=aa[0,0]
    m=np.array([[100.*float(v['post'])/float(v['post_total']) for v in line] for line in r])
    label={'contact':'接触','no_endpoint':'无解','budget':'耗尽','success':'抵达'}
    cell(a,m,DEEP,(0,85),['32×24','基准','128×96','4 mm','12 mm','0.02 mm','2×10⁻⁶ mm'],y,
         lambda v,i,j:label[r[i][j]['status']]+' %.1f'%v,size=10.35)
    a.set_ylabel('入口直径 / 孔径  (mm)')
    for x0,lab in [(1,'成像像素数'),(3.5,'体素边长'),(5.5,'细分阈值')]:
        a.text(x0,-.118,lab,ha='center',va='top',transform=a.get_xaxis_transform())
    return fig

