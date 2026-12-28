"""Estimates from the paired sensor and mechanism sensitivity experiment."""
from chart import *
@figure('sensor_pair','视场、采样与近障余量对补看效果的影响')
def pair():
    exp=['base','thin','wide','lowres','hires','pt08','pt50','strict','loose','turn18']
    names=['名义设置','窄视场','宽视场','32 × 24','128 × 96','点距 0.8','点距 5','余量 1.6','余量 0.2','限位 18°']
    fig,a=lattice(1,3,width=11.1,height=5.6,space=.15,gridspec_kw={'width_ratios':[1.1,1.2,.85]})
    for j,(col,nm,xx,color) in enumerate([
        ('success','抵达率差 / 百分点',[-3,-1.5,0,1.5,3],TEAL),
        ('risk','风险差 / 百分点',[-5,-4,-3,-2,-1,0,1],RED),
        ('q_motion','关节运动量差 / rad',[0,.1,.2,.3,.4,.5],BLUE)]):
        ax=a[0,j]
        for i,p in enumerate(exp):
            r=one('variation/orientation_effects',ref='R4',other='R2',profile=p)
            m,lo,hi=effect(r,col,1 if j==2 else 100)
            if i==1:ax.axhspan(.53,1.47,color='#fbeee3',zorder=-1)
            ax.errorbar([m],[i],xerr=[[m-lo],[hi-m]],color=color,fmt='o',ms=5.2,elinewidth=1.6,capsize=3.)
        ax.axvline(0,lw=1.1,color=INK,zorder=1)
        frame(ax)
        for s in [2.5,4.5,6.5,8.5]:ax.axhline(s,lw=.8,color=GRID,zorder=0)
        ax.tick_params(axis='y',length=0)
        ax.set_yticks(range(len(exp)));ax.set_yticklabels(names if not j else ['']*len(exp))
        ax.spines['left'].set_visible(False)
        ax.set_ylim(len(exp)-.4,-.6)
        ax.set_xticks(xx);ax.set_xlim(xx[0]-.1*(xx[1]-xx[0]),xx[-1]+.12*(xx[1]-xx[0]))
        title(ax,'（%s）%s'%('abc'[j],['通行收益','风险变化','额外运动'][j]))
        ax.set_xlabel(nm)
    return fig


@figure('crop_rays','对准同一前向平面时，中央裁切与同像素缩角的区别')
def cropfig():
    src=jget('config/curve_fov.json')['batches']['curve_fov']['methods']
    fig,a=lattice(1,3,width=11,height=3.25,space=.285)
    for i,key in enumerate(('N40','W40','N64')):
        ax=a[0,i]
        def grid(s):
            c=src[s+'__R4']['options']['override']['sensor']
            w,h=c['width'],c['height']
            x=c['tan_x'];z=c['tan_z']
            u,v=np.meshgrid(((np.arange(w)+.5)*2/w-1)*x, (1-(np.arange(h)+.5)*2/h)*z)
            return u,v,x,z
        u,v,x,z=grid('W64')
        # Show the physically nested windows left, an enlarged detail otherwise.
        p,q,tx,tz=grid(key)
        if i==0:
            assert np.allclose(u[9:39,12:52],p) and np.allclose(v[9:39,12:52],q)
            ax.scatter(u,v,color='#c6d1da',s=2.3,linewidth=0)
            ax.scatter(p,q,color=TEAL,s=2.3,linewidth=0)
            for xx,zz,col in [(x,z,GRAY),(tx,tz,TEAL)]:ax.add_patch(patches.Rectangle((-xx,-zz),2*xx,2*zz,fc='none',ec=col,lw=.87))
            ax.set_xlim(-1.15,1.15);ax.set_ylim(-.85,.85);ax.set_xticks([-1,0,1]);ax.set_yticks([-.75,0,.75])
            title(ax,'（a）W64 取中央 40 × 30')
        else:
            for dots in [u,v,p,q]:assert np.all(dots!=0.)
            ax.scatter(u,v,color=GRAY,s=28,marker='+',lw=1.3)
            ax.scatter(p,q,s=18,marker='o',lw=.75,edgecolor=[None,OCHRE,TEAL][i],facecolor='none')
            ax.set_xlim(-.111,.111);ax.set_ylim(-.092,.092)
            ax.set_xticks([-.1,0,.1]);ax.set_yticks([-.06,0,.06])
            title(ax,'（%s）%s 中央局部'%('abc'[i],key))
        ax.set_aspect('equal');ax.set_xlabel('水平斜率')
        if i==0:ax.set_ylabel('竖直斜率')
        for s in ax.spines.values():s.set_visible(False)
        ax.tick_params(axis='both',length=0)
    return fig

@figure('crop_contrast','无干预、同动作不看和改为对准三种控制下的闭环差异')
def cropcontrast():
    src='curve_fov/interactions'
    fig,a=lattice(1,3,width=11.6,height=5.8,space=.14)
    ref=['R2','Masked','Align'];conds=['W64','W40','N64','N40'];col=[TEAL,BLUE,OCHRE]
    for j,(k,x,head) in enumerate([('success','抵达率差 / 百分点','通行'),
           ('risk','风险差 / 百分点','已执行轨迹'),('q_motion','关节运动量差 / rad','运动代价')]):
        ax=a[0,j];frame(ax)
        ax.axvline(0,lw=1.0,color=GRAY,zorder=1)
        for idx in range(4):
            if idx%2==1:ax.axhspan(idx*3-.5,idx*3+2.5,color=LIGHT,zorder=-2)
            for mm,control in enumerate(ref):
                r=one(src,motion='R4-'+control,condition=conds[idx],outcome=k)
                extent=floats(r,'value lo hi',1 if j==2 else 100)
                point_ci(ax,idx*3+mm,extent,col[mm],['o','s','D'][mm])
        title(ax,'（%s）%s'%('abc'[j],head))
        ax.set_xlabel(x);ax.set_yticks(np.arange(12))
        ax.set_yticklabels([s+'    '+tag for s in conds for tag in ref] if not j else ['']*12)
        ax.spines['left'].set_visible(False);ax.set_ylim(11.5,-.5);ax.tick_params(axis='y',length=0)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    return fig

