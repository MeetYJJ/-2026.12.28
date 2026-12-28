#!/usr/bin/python3
"""Paired tests, failure modes, budgets and causal controls."""
from chart import *
core=['P3F','Work','VisualWork','Deep','Q8','Contour','H0','TBSc']
mainline=['P0','P3F','Q8','Contour','TBSc','R2']
def number(n):return ('%g'%float(n))
def ztable(data,key='tag'):return {r[key]:r for r in data}
def cs(name,sec='confirm'):return 'results/'+sec+'/'+name
def griddata(run,group,label,stat='success'):
    tbl=rows(cs('cells',run),tag=label,family=group)
    y=sorted({int(x['count']) for x in tbl});x=sorted({float(z['width']) for z in tbl})
    assert len(y)*len(x)==len(tbl)>0
    def val(v):
        if stat=='fail':return int(v['episodes'])-int(v['success_n'])
        if stat=='terminal':return float(v['gain'])+float(v['seen0'])
        return float(v[stat])
    values={(int(z['count']),float(z['width'])):val(z) for z in tbl}
    return np.array([[values[n,d] for d in x] for n in y]),[number(j) for j in x],y
@figure('main_effect','主比较和触须对照的成组配对效应及区间')
def main_effect():
    fig,axes=lattice(1,3,width=10.1,height=3.85,space=.24,gridspec_kw={'width_ratios':[1.35,1.,1.]})
    vals=ztable(rows(cs('effects')),'other')
    for i,(lab,ep) in enumerate([('抵达率差','success'),('风险率差','risk'),('ROI 新增覆盖差','gain')]):
        a=axes[0,i];title(a,'('+chr(97+i)+')  '+lab)
        a.axhspan(6.5,7.5,color=LIGHT,zorder=-10)
        extent=[(m,effect(vals[m],ep,100)) for m in core]
        forest(a,extent,'R2 减对照 / 百分点',ylabs=not i)
        if i==0:
            a.axvline(3,c=OCHRE,lw=1.0,ls=':')
            a.set_xlim(-3,56);a.set_xticks([0,10,20,30,40,50])
        elif i==1:
            a.set_xlim(-6.5,1.3);a.set_xticks([-6,-4,-2,0,1])
        else:
            a.set_xlim(-1.15,3.6);a.set_xticks([-1,0,1,2,3])
    return fig
@figure('pair_detail','接近主版本的算法在两个场景族与合并样本中的差异')
def detail():
    order=['TBSc','R3','R4','H0']
    fig,axes=lattice(1,2,width=9.1,height=4.0,space=.16)
    for j,(ep,lab) in enumerate([('success','(a)  抵达率差'),('risk','(b)  风险率差')]):
        ax=axes[0,j];title(ax,lab);frame(ax);names(ax,order);ax.axvline(0,lw=1.0,c=GRAY,ls='--')
        if j:ax.set_yticklabels([])
        items=[]
        for k,(s,g,co,marker) in enumerate([('matrix','错孔隔板',OCHRE,'o'),('duct','弯折管道',BLUE,'s'),('all','合并',TEAL,'D')]):
            for i,t in enumerate(order):
                r=one(cs('effects' if s=='all' else 'by_family'),family=s,other=t)
                point_ci(ax,i+.248*(k-1),effect(r,ep,100),co,marker)
            items.append(key(co,g,marker,1.5))
        ax.set_xlabel('R2 减对照 / 百分点')
    legend(fig,items,y=-.14,n=3)
    return fig
@figure('paired_grid','障碍数量与宽度的 32 个交叉条件，每格 200 个独立实例')
def factors():
    fig,axes=lattice(2,3,width=9.6,height=5.7,space=.225,vertical=.54)
    for i,f in enumerate(['matrix','duct']):
        for j,m in enumerate(['R2','TBSc','Contour']):
            a=axes[i,j];data,w,n=griddata('confirm',f,m,'fail')
            title(a,'('+chr(97+i*3+j)+')  '+m)
            # Same nonlinear scale in all six panels, absolute counts as labels.
            cell(a,np.sqrt(data),FIRE,(0,math.sqrt(100)),w,n,lambda v,*args:'%d'%round(v*v),size=11.5)
            if not j:a.set_ylabel('隔板数' if not i else '突出管数')
            a.set_xlabel('孔短边 / mm' if not i else '管道宽度 / mm')
    return fig
@figure('pair_coverage','R2 各档初始覆盖、后续有效观测与总覆盖')
def coverage():
    fig,axes=lattice(2,3,width=9.65,height=5.25,space=.2,vertical=.56)
    for i,f in enumerate(['matrix','duct']):
        for j,(op,lab) in enumerate([('seen0','首帧'),('gain','新增'),('terminal','累计')]):
            a=axes[i,j];data,w,n=griddata('confirm',f,'R2',op)
            title(a,'('+chr(97+i*3+j)+')  '+lab+' / %')
            cell(a,100*data,DEEP,(0,100),w,n,'{:.1f}',size=10.85)
            if not j:a.set_ylabel('隔板数' if not i else '突出管数')
            a.set_xlabel('孔短边 / mm' if not i else '管道宽度 / mm')
    return fig
@figure('pair_factors','同一母场景内改变宽度和障碍量的平均配对差')
def differences():
    fig,a=lattice(2,2,width=9.2,height=5.85,space=.245,vertical=.55)
    methods=['P3F','Q8','Contour','TBSc','R2']
    changes=[('wide_minus_narrow','最宽减最窄'),('dense_minus_sparse','最密减最疏')]
    for i,group in enumerate(['matrix','duct']):
        for j,(change,lab) in enumerate(changes):
            ax=a[i,j]
            title(ax,'('+chr(97+i*2+j)+')  '+FAMILY[group]+' · '+lab)
            series=[]
            for m in methods:
                r=one(cs('factor'),tag=m,family=group,endpoint='success',change=change)
                series.append((m,floats(r,'delta lo hi',100)))
            forest(ax,series,'抵达率差 / 百分点',ylabs=not j)
    return fig
def curve(ax,run,field,x,xlabel,ylabel,methods,fam='all',multi=100,extent=(),islog=False):
    for j,m in enumerate(methods):
        q=rows(run,tag=m,family=fam)
        if not q and run=='confirm/frames':q=rows('comparison/frames',tag=m,family=fam)
        if not q and run=='confirm/time_summary':q=rows('comparison/time_summary',tag=m,family=fam)
        assert q,(run,m,fam)
        dat=sorted([(float(t[x]),float(t[field])*multi) for t in q if float(t[x])>=0])
        vals,v=zip(*dat);step=max(1,len(vals)//7)
        line(ax,vals,v,m,markevery=(j%step,step),ms=5.25,ls=['--','-.',':','-','--','-'][j%6],lw=2. if m in ['P0','R2'] else 1.62)
    if islog:
        ax.set_xscale('log');ax.set_xticks([50,100,250,500,1000]);ax.xaxis.set_major_formatter(FuncFormatter(lambda v,i:'%g'%v))
    frame(ax,'y');ax.set_xlabel(xlabel);ax.set_ylabel(ylabel);ax.set_xlim(min(vals),max(vals))
    if extent:ax.set_ylim(*extent)
    return ax
def curvekeys(order):return [key(color(k),k,mark(k),1.7,ls=['--','-.',':','-','--','-'][i%6]) for i,k in enumerate(order)]
@figure('closed_loop','固定帧数和在线计算预算下的累计抵达率与有效探索')
def performance():
    fig,ax=lattice(2,2,width=9.55,height=6.7,space=.31,vertical=.46)
    for i,(axis,f,label) in enumerate([('frame','confirm/frames','已用动作数上限'),('ms','confirm/time_summary','在线计算预算 / ms')]):
        for j,(fld,yname,l) in enumerate([('success','抵达率 / %',(-3,103)),('gain','后续新增覆盖 / 百分点',(-1,37))]):
            a=ax[i,j]
            title(a,'('+chr(97+i*2+j)+')  '+['推进','观测'][j]+' · '+['动作','计算时间'][i])
            curve(a,f,fld,axis,label,yname,mainline,'all',extent=l,islog=i==1)
    legend(fig,curvekeys(mainline),y=-.06,n=6)
    return fig
@figure('cost_order','相同闭环动作下候选计算量、决策与融图代价')
def timing():
    fig=plt.figure(figsize=(9.6,5.83))
    gs=GridSpec(2,2,hspace=.70,wspace=.25)
    tags=['H0','R1','R2']
    def metric(m,f,k):return float(one('confirm/decision_times',tag=m,field=f)[k])
    for j,(label,measure,cap) in enumerate([('实际构造的动作','calculated',174),('方向距离精查','rays',67)]):
        a=fig.add_subplot(gs[0,j]);title(a,'('+chr(97+j)+')  '+label)
        names(a,tags);frame(a)
        a.set_xlabel('每次决策的平均数量')
        for i,t in enumerate(tags):
            if i==0:
                if j:
                    # H0 evaluates the score after endpoint screening. No all-direction count exists.
                    a.text(.5,i,'未逐向记录',color=GRAY,va='center',fontsize=10.0)
                    continue
                r=one(cs('all'),tag='H0')
                x=float(r['attempts'])/float(r['decisions'])
            else:x=metric(t,measure,'mean')
            a.barh(i,x,color=color(t),height=.5)
            a.text(x+cap*.025,i,'%.2f'%x,color=INK,va='center',fontsize=10.5)
        a.set_xlim(0,cap)
    a=fig.add_subplot(gs[1,0]);title(a,'(c)  选向与路径检查')
    frame(a);names(a,tags)
    for i,t in enumerate(tags):
        v=[metric(t,'decision',k) for k in ['mean','p50','p95']]
        point_ci(a,i,v,color(t),mark(t),ms=7)
        a.text(v[2]+.56,i,'%.2f'%v[0],color=INK,va='center',fontsize=10.6)
    a.set_xlabel('单次决策 / ms');a.set_xlim(0,21.2)
    b=fig.add_subplot(gs[1,1]);title(b,'(d)  在线总开销')
    names(b,tags);frame(b)
    acc=np.zeros(len(tags))
    for col,co,label in [('decision_ms',BLUE,'决策'),('fusion_ms','#8ec8bb','融图和准备')]:
        val=np.array([float(one(cs('all'),tag=t)[col]) for t in tags])
        b.barh(range(len(tags)),val,left=acc,color=co,label=label,height=.54)
        acc+=val
    for i,x in enumerate(acc):b.text(x+5.,i,'%.1f'%x,va='center',fontsize=10.5)
    b.set_xlim(0,309);b.set_xlabel('每回合 / ms')
    a.legend(handles=[key(GRAY,'均值',ms=6.),key(GRAY,'中位至第 95 百分位','|',lw=1.75)],
             ncol=2,bbox_to_anchor=(.49,-.36),loc='upper center',columnspacing=.88,handletextpad=.5,handlelength=1.68)
    b.legend(ncol=2,loc='upper center',bbox_to_anchor=(.48,-.36))
    return fig
@figure('motion_budget','按实测相机折线、关节变化量和模拟运动时间截取的闭环前缀')
def mobility():
    fig,axes=lattice(2,3,width=10.25,height=6.5,space=.27,vertical=.46)
    for j,(k,lab,ticks) in enumerate([('camera','相机折线 / mm',[0,150,300,450,600]),('joint','累计关节量 / rad',[0,2,4,6]),
                            ('clock','仿真运动时间 / s',[0,8,16,24,32])]):
        for i,(metric,ylab,yt) in enumerate([('gain','新增覆盖 / 百分点',(-1,37)),('reach','抵达率 / %',(-3,103))]):
            a=axes[i,j]
            title(a,'('+chr(97+i*3+j)+')  '+lab)
            for ix,m in enumerate(mainline):
                reg=rows('mobility/confirm',tag=m,family='all',axis=k) or rows('mobility/comparison',tag=m,family='all',axis=k)
                assert reg,m
                xs,ys=zip(*sorted((float(z['limit']),float(z[metric])*100.) for z in reg))
                line(a,xs,ys,m,markevery=(ix%4,4),ms=4.75,ls=['--','-.',':','-','--','-'][ix],lw=1.8 if m in ['R2','P0'] else 1.5)
            a.set_xlim(0,max(xs));a.set_ylim(*yt);frame(a,'y')
            a.set_xticks(ticks)
            if j==0:a.set_ylabel(ylab)
    legend(fig,curvekeys(mainline),y=-.038,n=6)
    return fig

