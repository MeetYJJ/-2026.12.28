#!/usr/bin/python3
"""Geometric checks and results for visual servo, stopping, and point work."""
from chart import *
@figure('half_column','末节位移的一阶导数与单一力下的动作顺序')
def half_column():
    cfg=jget('config/arm.json');L=float(cfg['arm']['length']);full=float(cfg['task']['step_mm'])
    h=full/2;degree=cfg['arm']['bend_deg'];theta=np.deg2rad(degree)
    assert L==88 and h==11 and degree==25
    c=cfg['task']['max_turn_rad'];assert c==.26
    fig,axes=lattice(1,2,9.35,3.65,space=.31,gridspec_kw={'width_ratios':[1,1.1]})
    a,b=axes[0]
    title(a,'(a)  同为 25° 的末段轴线')
    v=np.linspace(0,1,101)
    t=theta*v
    a.plot([0,L],[0,0],color=GRAY,ls=':',lw=1.4)
    a.plot(L*v*np.cos(theta),L*v*np.sin(theta),lw=2.6,color=BLUE)
    a.plot(L*np.sin(t)/theta,L*(1-np.cos(t))/theta,color=TEAL,lw=2.6)
    for i,(y,x,name,color) in enumerate([(L*np.cos(theta),L*np.sin(theta),'万向节',BLUE),
                                     (L*np.sin(theta)/theta,L*(1-np.cos(theta))/theta,'圆弧',TEAL)]):
        a.plot([y,y+16*np.cos(theta)],[x,x+16*np.sin(theta)],lw=1.7,ls='--',color=color)
        a.plot(y,x,'o',ms=6.5,color=color)
        a.annotate(name+'  %.2f'%x,xy=(y,x),xytext=(15,48) if not i else (55,-13),
                   ha='left',va='center',color=color,fontsize=10.7,
                   arrowprops=dict(arrowstyle='-',connectionstyle='arc3,rad=.11',color=color,lw=1.))
    a.text(3,-8,'零位',color=GRAY,ha='left',va='center',fontsize=10.1)
    a.set(xlim=(-1,105),ylim=(-20,61),xlabel='从段首量起的纵向坐标 / mm',ylabel='横向坐标 / mm')
    a.set_aspect('equal');frame(a,'both')
    title(b,'(b)  送进 11 mm 同时侧弯')
    t=np.linspace(0,c,261)
    for col,actual,linear,name in [(BLUE,L*(np.sin(t)+np.cos(t)-1),L*t,'万向节'),
                       (TEAL,L*(np.sinc(t/np.pi)+.5*t*np.sinc(.5*t/np.pi)**2-1),L*t/2,'圆弧')]:
        b.plot(t,h+linear,color=col,ls='--',lw=1.35)
        b.plot(t,h+actual,color=col,lw=2,label=name+'位移')
        b.plot(.17,h+linear[170],'o',color=col,ms=5)
        b.text(.164,h+linear[170]+1.03,'%.2f'%(h+linear[170]),ha='right',color=col,va='bottom',fontsize=10.3)
    b.axhline(full,ls=':',lw=1.4,color=GRAY)
    b.text(.005,full+.6,'直进 22 mm',color=GRAY,fontsize=10.1)
    b.axvline(.17,lw=.8,color=ASH)
    b.text(.17,9.25,'0.17',ha='center',fontsize=10,color=GRAY,bbox=dict(fc='white',ec='none',pad=.45))
    b.set(xlim=(0,.26),ylim=(8,35),ylabel='力与位移的内积 / 相对量',xlabel='弯角 / rad')
    b.set_xticks(np.arange(0,.251,.05))
    b.legend(loc='upper left',fontsize=10.1,handlelength=1.5)
    frame(b,'y')
    return fig


@figure('rescue_strip','单步替换后能抵达的候选占比与原轨迹的剩余决策窗口')
def rescue_strip():
    m=rows('redirect/timing')
    phases=['contact','budget','no_endpoint','path_budget']
    names=['接触','帧耗尽','无端点','局部失败']
    m=sorted(m,key=lambda r:(phases.index(r['original']),int(r['states']),r['key']))
    n=len(m);assert n==43
    T=max(int(r['states']) for r in m)
    assert T==25
    pos={r['key']:i for i,r in enumerate(m)}
    a=np.full((n,T),-2.)
    for x in rows('redirect/availability'):
        i=pos[x['key']];k=int(x['t']);count=int(x['others']);good=int(x['recover'])
        a[i,k]=good/count if count else -1
    assert (a>=-1).sum()==735 and (a>0).sum()==430
    f=plt.figure(figsize=(9.15,10.1))
    ax=f.add_axes([.252,.148,.718,.826])
    cmap=colors.LinearSegmentedColormap.from_list('through',['#c8ebe2','#7bc1b4','#28887e','#004d51'])
    ax.imshow(np.ma.masked_where(~(a>0),a),cmap=cmap,aspect='auto',vmin=0,vmax=1)
    for i,j in zip(*np.where((a==0)|(a==-1))):
        ax.add_patch(patches.Rectangle((j-.5,i-.5),1,1,fc='#dee4e8' if not a[i,j] else '#f3eeea',ec='none'))
        if a[i,j]<0:ax.plot(j,i,marker='x',markersize=5,markeredgewidth=1.,color=OCHRE)
    ax.set_xticks(np.arange(0,T,2))
    ax.set_yticks(range(n))
    lab=lambda r:('弯' if r['key'].startswith('duct') else '孔')+r['key'].split('_',1)[1].replace('_',' / ')
    ax.set_yticklabels([lab(r) for r in m],fontsize=9.)
    ax.tick_params(axis='y',length=0,pad=6)
    ax.set_xticks(np.arange(-.5,T),minor=True)
    ax.set_yticks(np.arange(-.5,n),minor=True)
    ax.tick_params(which='minor',length=0)
    ax.set_axisbelow(False);ax.grid(which='minor',color='white',lw=.65)
    ax.set_xlim(-.5,T-.5)
    ax.set_title('原轨迹的决策拍号（从 0 起）',fontsize=11.4,loc='right',pad=12.)
    ax.xaxis.tick_top()
    at=0
    for key,txt in zip(phases,names):
        size=sum(k['original']==key for k in m)
        y=at+(size-1)/2
        if at:ax.axhline(at-.5,c=GRAY,lw=1.1,xmin=-.308,xmax=1.,clip_on=False)
        ax.text(-5.5,y,txt,ha='right',va='center',fontsize=10.7,fontweight='bold',color=GRAY)
        at+=size
    ax.text(-.5,n+.4,'弯为管道，孔为隔板，斜线后为变体号',ha='left',va='center',fontsize=10.,color=GRAY)
    for k,(fc,label) in enumerate([('#dee4e8','有替代，无恢复'),('#f3eeea','无替代'),('white','已终止')]):
        x=.12+.322*k
        f.patches.append(patches.Rectangle((x,.075),.023,.017,transform=f.transFigure,fc=fc,ec=ASH,lw=.75))
        if k==1:f.text(x+.0115,.0835,'×',ha='center',va='center',fontsize=11,color=OCHRE)
        f.text(x+.033,.0835,label,ha='left',va='center',fontsize=10.7)
    ca=f.add_axes([.34,.027,.55,.017])
    c=f.colorbar(cm.ScalarMappable(cmap=cmap,norm=colors.Normalize(0.,1.)),orientation='horizontal',cax=ca)
    c.set_ticks(np.linspace(0,1,6));c.ax.set_xticklabels(['>0','20','40','60','80','100'])
    f.text(.12,.035,'可恢复占比 / %',ha='left',va='center',fontsize=10.7)
    for s in ax.spines.values():s.set_visible(False)
    return f

@figure('matched_picture','同一次补看触发时刻，选择不同方向相对 R4 的实得变化')
def matched_picture():
    fig,axes=lattice(1,3,9.55,3.87,space=.34,gridspec_kw={'width_ratios':[1.11,1,1.14]})
    cases=['R2','Align','Small','PF','PS','DrawMean'];labels=['直接前进','对准目标','最小变动','推进分 F','复评分 S','随机均值']
    a,b,d=axes[0]
    for ax,c,xlabel,bounds,fac,cap in [
        (a,'rim','环带格数差',(-1,12),1,'(a)  下一帧实测'),
        (b,'motion','关节运动差 / rad',(-.42,.68),1,'(b)  整回合运动'),
        (d,'success','抵达差 / 百分点',(-.68,4.7),100,'(c)  最终抵达')]:
        title(ax,cap)
        ax.set_yticks(range(len(cases)))
        ax.set_yticklabels(labels if ax is a else ['']*len(cases))
        ax.tick_params(axis='y',length=0,pad=6)
        ax.set_ylim(len(cases)-.42,-.58)
        ax.set_xlim(*bounds);ax.set_xlabel(xlabel)
        ax.axvline(0,lw=1.1,ls='--',color=GRAY)
        for j,t in enumerate(cases):
            r=one('matched/comparisons',family='all',section='active',ref='R4',other=t)
            v,lo,hi=floats(r,[c+'_'+z for z in ('d','lo','hi')],fac)
            col=TEAL if ax is a else OCHRE if ax is b else BLUE
            if j%2==0:ax.axhspan(j-.41,j+.41,color=LIGHT,lw=0,zorder=-3)
            ax.plot([lo,hi],[j,j],color=col,lw=2.1)
            ax.plot(v,j,marker='o',ms=6.3,mec='white',mew=.85,color=col)
        frame(ax,'x')
        ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
    return fig

@figure('section_law','对称截面的力抵消与离散转动幅度')
def section_law():
    cfg=jget('plane/spec.json')['tune']
    fig,axes=lattice(1,2,9.75,3.65,space=.34,gridspec_kw={'width_ratios':[.94,1.18]})
    a,b=axes[0]
    title(a,'(a)  横向位置相反的两个测点')
    a.add_patch(patches.Circle((0,0),30,fc=SEA,ec=TEAL,linewidth=1.4,alpha=.75))
    for d in [-1,1]:
        a.annotate('',xy=(16*d,0),xytext=(0,0),arrowprops=dict(arrowstyle='-|>',color=OCHRE,linewidth=2))
        a.plot(24*d,0,marker='o',color=RED,ms=7)
        a.text(24*d,5,'−24' if d<0 else '24',ha='center',color=RED,fontsize=10.7)
    a.text(0,-11,'合力为零',ha='center',va='center',fontsize=10,color=INK)
    a.text(0,16,'半径 30',ha='center',va='center',fontsize=10,color=TEAL)
    a.plot(0,0,'o',ms=3.8,color=INK)
    a.set_aspect('equal')
    a.set(xlim=(-38,38),ylim=(-37,37),xlabel='相机横向 / mm',ylabel='相机竖向 / mm',
          xticks=[-30,0,30],yticks=[-30,0,30])
    frame(a,'both')
    title(b,'(b)  首次仅见一个偏心测点')
    for i,col,ls in [(0,BLUE,'-'),(2,PURPLE,'--'),(4,OCHRE,'-'),(6,TEAL,'--')]:
        z=cfg['Plane_%02d'%i]
        x=np.linspace(z['b']+.00001,80,400)
        flt=(1.-z['delta'])/(x*x)
        y=np.degrees(np.minimum(.86,z['K']*(1./(1.+np.exp(-z['a']*flt))-.5)))
        b.plot(x,y,label='第 %d 档'%i,color=col,ls=ls,lw=2.1)
        b.scatter(x[0],y[0],facecolor='white',edgecolor=col,linewidths=1.3,s=21,zorder=4)
    b.set(xlim=(8,81),ylim=(-1.8,54.5),xlabel='测点到轴线的距离 / mm',ylabel='期望转动量 / 度')
    b.legend(loc='upper right',fontsize=9.9,handlelength=1.7,ncol=2,handletextpad=.65,columnspacing=1.35)
    frame(b,'y')
    return fig


@figure('covering','测点对局部横截面的覆盖和独立复核')
def covering():
    base='stop_detail/'
    z=jget('analysis/'+base+'proof.json');N=int(z['n'])
    assert digest(source('audit/stop_example.py'))==z['source']
    assert digest(source(z['example']['file']))==z['example']['sha']
    center=np.asarray(z['center']);R=z['radius']
    X,Z,gap=np.array([floats(r,'x z gap')for r in rows(base+'sample.csv.gz')]).T.reshape(3,N,N)
    X-=center[0];Z-=center[1]
    assert np.max(gap[np.hypot(X,Z)<=R])<0 and abs(z['offset']-40)<1e-8
    tiles=rows(base+'cover');assert len(tiles)==z['count']
    fig,axes=lattice(1,2,9.96,3.82,.46)
    a,b=axes[0]
    for u in [a,b]:
        u.add_patch(patches.Circle((0,0),R,fill=False,ec=INK,linewidth=1.5,ls='--',zorder=9))
        u.set_aspect('equal')
        u.set(xlabel='相对臂尖的横向位置 / mm',ylabel='竖向位置 / mm',xlim=(-53,53),ylim=(-53,53))
        u.set_yticks([-40,-20,0,20,40]);u.set_xticks([-40,-20,0,20,40])
        u.plot(0,0,'+',ms=11,markeredgewidth=2,color=INK,zorder=4)
        for side in u.spines:u.spines[side].set_visible(True)
    cmap=colors.LinearSegmentedColormap.from_list('slices',[TEAL,'#61b8aa','#e6f3e7','#ffe2ae','#ba512e'])
    img=a.pcolormesh(X,Z,gap,cmap=cmap,vmin=-30,vmax=0,shading='auto',rasterized=True)
    for r in tiles:
        x,v,h,m=floats(r,'x z half margin')
        rect=(x-h-center[0],v-h-center[1])
        b.add_patch(patches.Rectangle(rect,2*h,2*h,lw=.75,ec=INK,facecolor=cmap(1.-min(1.,m/30.))))
    for axis,t,lab in [(a,img,'点距减 30 / mm'),(b,img,'覆盖上界减 30 / mm')]:
        c=fig.colorbar(t,ax=axis,fraction=.0435,shrink=.88,pad=.043,ticks=[-30,-20,-10,0])
        c.ax.tick_params(labelsize=9.8,pad=2)
        c.set_label(lab,fontsize=10.1,labelpad=4)
    title(a,'(a)  由深度计算的中心间隙')
    title(b,'(b)  %d 个覆盖方格'%len(tiles))
    return fig
@figure('stop_choices','相同的判停触发能避免风险，也会放弃抵达')
def stop_choices():
    source0='stop_test'
    data=rows(source0+'/truncations',family='all')
    approx=rows(source0+'_arc/truncations',family='all')
    d={r['tag']:r for r in data+approx}
    fig,axes=lattice(1,2,10.15,3.72,.33,gridspec_kw={'width_ratios':[1.08,1.]})
    a,b=axes[0]
    title(a,'(a)  触发停止时原策略的结局')
    tags='Late Cover CoverFixed MaxRay RayFixed ArcCover ArcMaxRay'.split()
    for i,k in enumerate(tags):
        x=d[k]
        base=0
        for c,z in [('avoided',TEAL),('lost',RED),('unused','#bacad7')]:
            val=int(x[c])
            a.barh(i,val,.60,left=base,color=z)
            if val>220:a.text(base+.5*val,i,str(val),color='white' if c!='unused' else INK,va='center',ha='center',fontsize=9.8)
            elif val:a.annotate(str(val),(base+val*.5,i),xytext=(0,-15 if c=='lost' else -16),textcoords='offset points',
              color=z,fontsize=9.6,va='center',ha='center',arrowprops=dict(arrowstyle='-',color=z,lw=.85))
            base+=val
        a.text(base+30,i,str(base),color=GRAY,ha='left',va='center',fontsize=9.9)
    a.set_yticks(range(len(tags)));a.set_yticklabels(tags)
    a.set(xlim=(0,2830),ylim=(6.55,-1.18),xlabel='触发次数 / 全部 6400 回合')
    a.set_xticks([0,640,1280,1920,2560]);frame(a)
    a.legend(handles=[swatch(TEAL,'风险'),swatch(RED,'抵达'),swatch('#bacad7','其他失败')],loc='upper right',
             ncol=3,handlelength=1.,columnspacing=1.,handletextpad=.4,fontsize=9.6,borderpad=.1)
    title(b,'(b)  余下风险与末端纵深')
    name=[('R2','R2',TEAL,(-15,9)),('Cover','Cover',BLUE,(7,4)),('MaxRay','MaxRay',TEAL,(-9,10)),
          ('RayFixed','零门槛',RED,(-17,-15)),('ArcR2','弧 R2',TEAL,(-30,-15)),
          ('ArcCover','弧 Cover',BLUE,(-24,10)),('ArcMaxRay','弧 MaxRay',TEAL,(-27,20))]
    for k,lab,col,pos in name:
        r=one('results/stop_test/all',tag=k)
        x,y=float(r['y']),100*float(r['risk'])
        arc=k.startswith('Arc')
        b.scatter(x,y,s=59,marker='s' if arc else 'o',fc='white' if arc else col,ec=col,linewidths=1.6,zorder=4)
        b.annotate(lab,(x,y),xytext=pos,textcoords='offset points',color=col,fontsize=10.1)
    b.set(xlim=(205,240),ylim=(-1.35,13.3),xlabel='每回合结束纵深 / mm',ylabel='风险率 / %')
    b.set_xticks([205,215,225,235]);frame(b,'both')
    return fig

