#!/usr/bin/python3
"""Frozen map experiments, forward kinematics, and score diagnostics."""
from chart import *
@figure('pose_choice','等尝试下获新观测、接触和新增量的配对比较')
def choices():
    fig,axs=lattice(1,3,height=4.3,space=.18,width=9.6)
    source='pose_frames/count_intervals'
    order=['A','AR','ARflex','B','C','P0','noNoise','noFK','H0','R2','R4','TBSc','Contour']
    for i,(col,txt,mult,lim,ticks) in enumerate((
        ('useful','(a)  实得有效率 / %',100,(-2,102),[0,25,50,75,100]),
        ('risk','(b)  风险率 / %',100,(-.65,19),[0,5,10,15]),
        ('gain','(c)  平均新增 ROI / 格',1,(-10,935),[0,200,400,600,800]))):
        a=axs[0,i];title(a,txt)
        forest(a,[(m,ci(one(source,section='all',tag=m),col,mult)) for m in order],'',None,not i)
        a.set_xlim(lim);a.set_xticks(ticks)
        a.axhspan(4.5,5.5,color='#e3eef9',zorder=-3)
        a.axhspan(8.5,9.5,color=SEA,zorder=-3)
    return fig
@figure('pose_budget','原算法相对同图对照在不同计算时限内的选中收益差')
def timed():
    order=['A','ARflex','B','C','noNoise','randomDir','noGuide','noFK','R2']
    fig,axs=lattice(1,2,width=9.3,height=4.6,space=.18)
    handles=[]
    for j,(col,txt,scale,lim) in enumerate([('gain','(a)  P0 额外获得的 ROI 格数',1,(-910,940)),
                               ('useful','(b)  P0 有效率差 / 百分点',100,(-90,90))]):
        a=axs[0,j];title(a,txt);names(a,order,c=False);frame(a)
        if j:a.set_yticklabels([])
        a.set_xlim(lim);a.set_xticks(np.arange(-2,3)*(400 if j==0 else 40))
        for s in np.arange(.5,len(order)-.5,2.):a.axhspan(s,s+1,color=LIGHT,zorder=-5)
        a.axvline(0,c=GRAY,lw=.95,ls='--')
        for t,(b,c,m) in enumerate([(15,OCHRE,'s'),(40,PURPLE,'D'),(80,TEAL,'o'),(0,BLUE,'^')]):
            d='pose_frames/'+('timed_effects' if b else 'count_effects')
            if j==0:handles.append(key(c,str(b)+' ms' if b else '至多 135 次',m,1.4))
            for i,k in enumerate(order):
                e=effect(one(d,ref='P0',other=k,section='all',budget=b),col,scale)
                point_ci(a,i+.205*(t-1.5),e,c,m,ms=5.6,lw=1.65)
    legend(fig,handles,-.064,4)
    return fig
@figure('inverse_control','放宽逆解容差及运动约束处理对单步收益的影响')
def strengthened():
    order=[x['tag'] for x in rows('inverse/summary',budget=0)]
    fig,axs=lattice(1,3,width=9.8,height=4.1,space=.19)
    for i,(field,mult,name,lim,ticks) in enumerate([('gain',1,'(a)  平均新增 / 格',(0,830),[0,200,400,600,800]),
                          ('useful',100,'(b)  有效率 / %',(0,93),[0,20,40,60,80]),
                          ('risk',100,'(c)  风险率 / %',(0,17),[0,5,10,15])]):
        ax=axs[0,i];title(ax,name);frame(ax);names(ax,order);ax.set_xlim(lim);ax.set_xticks(ticks)
        if i:ax.set_yticklabels([])
        for j,m in enumerate(order):
            v=float(one('inverse/summary',tag=m,budget=0)[field])*mult
            ax.barh([j],[v],facecolor=color(m),height=.62)
            if not v:ax.text(15 if not i else .5,j,'0',va='center',ha='left',fontsize=10.4,color=GRAY)
    return fig
@figure('pose_weights','锁定 P0 已知地图路径后的同池复排')
def overlap():
    order=['S','noOverlap','endNoF','endNoG','endNoCost','G','F']
    tags=['原评分','G 去重叠','去显式 F','去 G','去 P、Q','仅 G','仅 F']
    fig,axs=lattice(1,3,width=9.55,height=3.35,space=.23)
    for i,(field,mult,name,lim,ticks) in enumerate([('gain',1,'(a)  目标区新增差 / 格',(-214,280),[-200,0,200]),
                     ('total',1,'(b)  全图新增差 / 格',(-1580,335),[-1500,-1000,-500,0]),
                     ('risk',100,'(c)  风险差 / 百分点',(-8.75,2.9),[-8,-4,0])]):
        a=axs[0,i];title(a,name);frame(a);names(a,tags);a.set_xlim(lim);a.set_xticks(ticks)
        if i:a.set_yticklabels([])
        a.axvline(0,ls='--',lw=1.,color=GRAY)
        for j,rule in enumerate(order):
            r=one('fixed_pool/effects',slot='all',method=rule)
            c=[BLUE,GRAY,GRAY,GRAY,GRAY,OCHRE,TEAL][j]
            point_ci(a,j,effect(r,field,mult),c,ms=7.1)
    return fig
@figure('pose_residual','P0 参考偏移、引导步幅和关节余量的分组诊断')
def local():
    names0=['入口','第 5 步','第 11 步','近限位']
    d='fixed_pool/linearity'
    fig,axs=lattice(1,2,width=9.35,height=3.1,space=.22)
    cols=['entry','first','middle','limit'];pop='proposed'
    for i,(items,desc) in enumerate([
         ([('was_median','原位',GRAY),('after_slide_median','仅送进',OCHRE),('now_median','完整提案',TEAL)],
          '(a)  至参考光心的中位距离 / mm'),
         ([('jump_median','引导步',BLUE),('eps_median','局部扰动',PURPLE)],
          '(b)  构型增量范数中位数 / rad')]):
        a=axs[0,i];title(a,desc);frame(a,'y')
        for j,(key1,lab,c) in enumerate(items):
            vals=[float(one(d,slot=stage,population=pop)[key1]) for stage in cols]
            a.bar(np.arange(4)+.24*(j-(len(items)-1)/2),vals,width=.217,color=c,label=lab)
        a.set_xticks(range(4));a.set_xticklabels(names0)
        a.legend(loc='upper center',bbox_to_anchor=(.5,-.13),ncol=len(items),columnspacing=1.,handlelength=1.05)
        a.yaxis.set_major_locator(MaxNLocator(nbins=5))
    return fig


@figure('pose_sections','同一跟随截面上预测与实得的差异')
def questions():
    # One fixed control, two explanatory cases selected for large disagreements.
    chosen=[('matrix_560000_entry',22,'(a)  入口基准'),
            ('matrix_560006_first',22,'(b)  复评获益例'),
            ('matrix_560003_middle',0,'(c)  转向受限例')]
    data=rows('dense/grid.csv.gz')
    fig,axes=lattice(2,3,width=9.1,height=5.5,space=.38,vertical=.36)
    for col,(scene,ds,head) in enumerate(chosen):
        raw=[r for r in data if r['scene']==scene and int(r['ds'])==ds]
        assert len(raw)==41**2
        keep=[r for r in raw if r['path'] in ('True','1')]
        assert keep
        phi=[(max(keep,key=lambda r:float(r[f])),m,c) for f,m,c in [('H0','D',TEAL),('S','s',OCHRE),('gain','*',RED)]]
        for j,(name,txt) in enumerate([('S','预测评分 S'),('gain','实得 ROI / 格')]):
            a=axes[j,col];z=np.full((41,41),np.nan)
            for r in keep:z[int(r['iz'])+20,int(r['ix'])+20]=float(r[name])
            im=a.imshow(z,extent=(-1.025,1.025,-1.025,1.025),origin='lower',cmap=ramp('#f4f6f7','#bacce5','#4174ad','#191d50'))
            if not j:title(a,head)
            a.set_xticks([-1,0,1]);a.set_yticks([-1,0,1])
            if not col:a.set_ylabel(txt+'     u_z')
            if j:a.set_xlabel('u_x     d = %d mm'%ds)
            else:a.set_xticklabels([])
            for row,marker,c in phi:
                x=float(row['ix'])/20;y=float(row['iz'])/20
                a.plot(x,y,marker=marker,color=c,ms=12 if marker=='*' else 8,mec='white',mew=1.,clip_on=False)
            cb=fig.colorbar(im,ax=a,fraction=.05,pad=.055)
            cb.locator=MaxNLocator(nbins=4);cb.update_ticks()
            cb.ax.tick_params(labelsize=9.7)
    legend(fig,[key(TEAL,'方向评分最大','D'),key(OCHRE,'S 最大','s'),key(RED,'实际新增最多','*',ms=11),
                swatch('#d7dfe5','未通过')],y=-.133)
    return fig

