"""Independent PCC cohort, moderation, and optical mechanisms."""
from chart import *
@figure('curve_effect','局部拟合及方向评分的六项同场景配对效应')
def fit_comparison():
    order='Exact Mean TBSc Contour Q8 Deep'.split()
    source=[one('results/curve_test/effects',other=v,confirmatory=1) for v in order]
    fig,grid=lattice(1,3,width=10.45,height=3.45,space=.24,gridspec_kw=dict(width_ratios=[1.28,1.05,1.]))
    for j,(kind,name,xlab) in enumerate([
               ('success','（a）无接触抵达','抵达差 / 百分点'),
               ('risk','（b）接触与未证合计','风险差 / 百分点'),
               ('gain','（c）观测效果','新增覆盖差 / 百分点')]):
        ax=grid[0,j]
        frame(ax);names(ax,order,c=False)
        if j>0:ax.set_yticklabels([])
        title(ax,name,pad=9)
        ax.set_xlabel(xlab)
        ax.axvline(0,lw=1.1,color=GRAY)
        ax.axhspan(-.49,1.48,color='#eaf1f5',zorder=-3)
        ax.axhline(1.5,color=ASH,lw=.75)
        if j==0:
            ax.axvline(3,lw=1.2,color=OCHRE,ls='--')
            ax.set_xticks([0,5,10,15,20,25]);ax.set_xlim(-1,28)
        if j==1:
            ax.set_xticks([-1.,-.5,0,.5]);ax.set_xlim(-1.25,.57)
        if j==2:
            ax.set_xticks([0,2,4,6]);ax.set_xlim(-.72,6.15)
        for i,x in enumerate(source):
            point_ci(ax,i,effect(x,kind,100),BLUE if i<2 else TEAL,'s' if i<2 else 'o',7.6)
    legend(fig,[key(BLUE,'FixedR2 减运动映射对照','s'),key(TEAL,'R2 减方向对照'),key(OCHRE,'抵达差 3 个百分点','',1.4,'--')],y=-.23,n=3)
    return fig

@figure('curve_density','两组斜孔的主动选向差，障碍数量改变收益方向')
def density():
    fig,axes=lattice(1,2,width=10.3,height=3.28,space=.27)
    for j,(a,b) in enumerate([('R2','TBSc'),('Dual','R2')]):
        ax=axes[0,j]
        frame(ax);title(ax,'（%s）%s 减 %s'%('ab'[j],a,b))
        names(ax,['68 mm','76 mm','94 mm'],c=False);ax.set_ylim(2.48,-.56)
        if j:ax.set_yticklabels([])
        ax.axvline(0,lw=1.3,color=GRAY);ax.set_xlim(-21,55 if not j else 36)
        ax.set_xlabel('抵达率差 / 百分点')
        for i,w in enumerate([68,76,94]):
            for n,d,c,m in [(2,-.147,BLUE,'o'),(5,.147,OCHRE,'s')]:
                t=one('mechanisms/density_test/cells',family='port',count=n,width=w,ref=a,other=b)
                v,l,h=effect(t,'success',100)
                point_ci(ax,i+d,[v,l,h],c,m,ms=7.8)
                ax.text(h+1.2,i+d,'%+.1f'%v if v else '0',ha='left',va='center',color=c,fontsize=10.,bbox=dict(facecolor='white',edgecolor='none',pad=.35,alpha=.94))
    legend(fig,[key(BLUE,'两层斜孔'),key(OCHRE,'五层斜孔','s')],y=-.25,n=2)
    return fig


@figure('arc_bend','独立试验首次分歧处的直线预测及后续避让')
def arc_bend():
    src=rows('mechanisms/density_test/bendaway')
    assert len(src)==138 and all(float(r['R2_g128'])<0 for r in src)
    fig,grid=lattice(1,2,width=10.2,height=3.52,space=.38)
    left,right=grid[0]
    for ax in (left,right):frame(ax,'both')
    title(left,'（a）同一地图下的两段直线预测')
    left.axvline(0,lw=1.2,color=GRAY);left.axhline(0,lw=1.2,color=GRAY)
    left.plot([-13,0],[-13,0],ls=':',color=ASH,lw=1.5)
    for d,c,m in [('1',TEAL,'o'),('-1',OCHRE,'^')]:
        a=[v for v in src if v['delta']==d]
        z=np.array([floats(x,'R2_g128 Dual_g128') for x in a])
        left.scatter(z[:,0],z[:,1],s=35 if d=='1' else 48,facecolor=c,edgecolor='white',lw=.56,alpha=.87,marker=m)
    left.set_xlim(-23,1);left.set_ylim(-11,13)
    left.set_xlabel('R2 所选方向的远端余量 / mm');left.set_ylabel('Dual 方向的远端余量 / mm')
    title(right,'（b）原方案成功的 36 次绕行')
    bad=[r for r in src if int(r['delta'])<0]
    u=np.array([floats(r,'R2_bound R2_offset') for r in bad])
    assert len(u)==36 and (u[:,1]>u[:,0]).all()
    right.fill_between([0,20],[0,20],color='#f6ebe1')
    right.plot([0,20],[0,20],color=GRAY,ls='--',lw=1.4)
    right.scatter(u[:,0],u[:,1],s=53,facecolor=OCHRE,edgecolor='white',lw=.55,alpha=.92,marker='^')
    right.set_xlim(0,20);right.set_ylim(0,40)
    right.set_xticks([0,5,10,15,20]);right.set_xlabel('由负余量得到的必要偏离 / mm')
    right.set_ylabel('实际横向偏离 / mm')
    right.text(18,4.8,'偏离不足',ha='right',color='#834615',fontsize=10.3)
    legend(fig,[key(TEAL,'只有 Dual 抵达（102）'),key(OCHRE,'只有 R2 抵达（36）','^'),
                key(GRAY,'必要下界','',1.4,'--')],n=3,y=-.22)
    return fig


@figure('sense_add','实体隔板增多与提供新图像的分解')
def sensing():
    tags=['R2','Swap','TBSc','Contour','Q8']
    ws=[70,80,94,112]
    fig,ax=lattice(1,3,width=10.86,height=3.36,space=.26)
    for i,(a,method) in enumerate(zip(ax[0,:2],['R2','Q8'])):
        frame(a,'y');title(a,'（%s）%s 通过数量'%('ab'[i],method))
        x=[one('partition/totals',tag=method,width=w) for w in ws]
        for key1,c,mark,sty in [('B',RED,'v','--'),('A',OCHRE,'o','-'),('D',TEAL,'s','-')]:
            a.plot(range(4),[int(z[key1+'_success']) for z in x],lw=1.7,color=c,ms=7.5,marker=mark,ls=sty,mfc='white' if key1=='A' else c)
        a.set_xticks(range(4));a.set_xticklabels(ws);a.set_ylim(-6,214);a.set_xlim(-.2,3.2)
        a.set_xlabel('净宽 / mm')
        if i==0:a.set_ylabel('抵达数 / 次')
        else:a.set_yticklabels([])
    a=ax[0,-1]
    frame(a);title(a,'（c）两端都增加隔板');names(a,tags,c=False)
    a.axvline(0,color=GRAY,lw=1)
    a.set_xlim(-5,28)
    for j,k in enumerate(tags):
        v=one('partition/effect',tag=k,width='all',field='success',pair='DA')
        point_ci(a,j,[100*float(v[h]) for h in ['mean','lo','hi']],BLUE,'o')
    a.set_xlabel('D 减 A 的抵达率差 / 百分点')
    legend(fig,[key(OCHRE,'A　一片','o',1.8),key(RED,'B　只增加执行接触几何','v',1.8,'--'),
        key(TEAL,'D　同时增加执行和成像几何','s',1.8)],n=3,y=-.25)
    return fig

