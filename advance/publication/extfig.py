"""Transfer, feasibility, active acquisition, contact, and backbone controls."""
from chart import *
from runfig import griddata,number
@figure('tight_cells','有见证的临界工况，每格 100 个独立母场景，格内为抵达与风险事件数')
def tight():
    tags=['Contour','Q8','TBSc','R2','R4']
    fig,axes=lattice(2,2,width=9.4,height=5.8,space=.25,vertical=.48)
    for j,(name,ns,unit) in enumerate([('slim',[2,6],'片'),('weave',[4,10],'根')]):
        for i,n in enumerate(ns):
            ax=axes[i,j];v=[];r=[]
            for label in tags:
                p,w,c=griddata('stress',name,label,'success_n')
                a=griddata('stress',name,label,'risk_n')[0]
                v.append(p[c.index(n)]);r.append(a[c.index(n)])
            assert all(q['episodes']=='100' for q in rows('results/stress/cells'))
            def pair(x,a,b):return '%d / %d'%(x,r[a][b])
            title(ax,'('+chr(97+i*2+j)+')  '+FAMILY[name]+('，%d '%n)+unit)
            cell(ax,np.array(v),DEEP,(0,100),w,tags,pair,size=10.6)
            if i:ax.set_xlabel(['孔短边 / mm','管道边长 / mm'][j])
    return fig
@figure('transfer_families','四类未用于开发的几何，每类 100 个场景，分别报告抵达和风险')
def crossing():
    tags=['R2','R4','TBSc','Contour','Q8','Deep','Work','P3F','P0']
    fam=['iris','helix','fork','lattice']
    fig,axes=lattice(1,2,width=9.8,height=4.55,space=.31)
    for j,(k,mx,cmap) in enumerate([('success_n',100,DEEP),('risk_n',100,FIRE)]):
        def get(t,f):
            w=one('results/foreign/group',family=f,tag=t)
            assert int(w['episodes'])==100
            return int(w[k])
        mat=np.array([[get(t,f) for f in fam] for t in tags])
        a=axes[0,j];title(a,['(a)  抵达次数','(b)  接触与未认证次数'][j])
        cell(a,mat,cmap,(0,mx),['倾斜孔','套管','假通道','格栅'],tags,'{:.0f}')
    return fig
@figure('barrier_grid','未筛选直管的通行证据与 R2 闭环表现，每格 80 个母场景')
def barrier():
    fig,ax=lattice(2,2,width=9.0,height=5.53,space=.29,vertical=.42)
    data=rows('space/barrier/summary')
    labels=[('positive','有通行见证',DEEP),('blocked','截面必堵',FIRE),
            ('reference','R2 实际抵达',DEEP),('risk_n','R2 实际风险',FIRE)]
    a,width,n=griddata('barrier','plain','R2','risk_n')
    for k,(item,z,cmap) in enumerate(labels):
        if k!=3:
            d={(r['n'],r['width']):int(r[item]) for r in data if r['width']!='all'}
            t=np.array([[d[str(i),w] if (str(i),w) in d else d[str(i),str(float(w))] for w in width] for i in n])
        else:t=a
        if k==2:assert np.array_equal(t,griddata('barrier','plain','R2','success_n')[0])
        g=ax.flat[k];title(g,'('+chr(97+k)+')  '+z)
        cell(g,t,cmap,(0,80),width,n,'{:.0f}')
        if k>=2:g.set_xlabel('名义边长 / mm')
        if k%2==0:g.set_ylabel('突起数')
    return fig
@figure('barrier_status','无条件环境中有见证、静态必堵和未定的场景分解，含 R2 漏掉的机会')
def supported():
    fig,axes=lattice(1,2,width=9.8,height=3.4,space=.30)
    lbl=['R2 抵达','有见证但 R2 失败','未判定','已证必堵'];cc=[TEAL,OCHRE,'#dce3eb',RED]
    for j,(run,title0) in enumerate([('barrier','(a)  直管 · 每档 320 例'),('foreign','(b)  格栅 · 每档 25 例')]):
        a=axes[0,j];r=[k for k in rows('space/'+run+'/summary',width='all') if k['n']!='all']
        title(a,title0)
        for h,t in enumerate(r):
            v=floats(t,'reference critical unknown blocked')
            assert sum(v)==int(t['total'])
            for k,(x,w) in enumerate(zip(np.cumsum(v)-v,v)):
                a.barh(h,w,left=x,color=cc[k],height=.64,edgecolor='white',linewidth=.55)
                if w>=.06*v.sum():
                    a.text(x+w*.5,h,str(int(w)),color=INK if k==2 else 'white',size=10,ha='center',va='center')
        names(a,[t['n']+' 个' for t in r])
        a.set_xlim(0,v.sum());a.set_xlabel('场景数');frame(a)
        a.set_xticks(np.linspace(0,v.sum(),6 if j else 5))
    legend(fig,[swatch(col,t) for col,t in zip(cc,lbl)],y=-.23,n=4)
    return fig

@figure('active_global','补看和直接前进的环带观测差异，另列全样本抵达与接触效应')
def active():
    fig=plt.figure(figsize=(10.4,4.6))
    layout=GridSpec(1,3,figure=fig,width_ratios=[1.15,1.,1.],wspace=.38)
    axes=[fig.add_subplot(layout[i]) for i in range(3)]
    order=[('confirm','matrix'),('confirm','duct'),('stress','slim'),('stress','weave'),('barrier','plain'),
           ('foreign','iris'),('foreign','helix'),('foreign','fork'),('foreign','lattice')]
    labels=[FAMILY[k] for s,k in order]
    for j,t in enumerate(axes):
        names(t,labels,c=False)
        if j:t.set_yticklabels([])
        frame(t)
        t.axvline(0,color=GRAY,ls='--' if j else '-',lw=1.)
    for i,(group,f) in enumerate(order):
        events=rows(group+'/rim_probe',type=f)
        t=axes[0]
        if events:
            values=[sum(int(r[n]) for r in events) for n in ['unique','base','peek']]
            u,q,r=values
            t.barh(i+.16,100*q/u,height=.27,color=TEAL)
            t.barh(i-.16,100*r/u,height=.27,color=PURPLE)
            t.text(104,i,str(len(events)),ha='left',va='center',fontsize=9,color=GRAY)
        else:t.text(26,i,'未触发补看',ha='left',va='center',fontsize=10.2,color=GRAY)
        take='results/'+('main' if group=='confirm' else group)+'/extra_effects'
        for k,(method,c,m) in enumerate([('R2',TEAL,'o'),('Masked',RED,'s')]):
            row=one(take,ref='R4',other=method,family=f)
            for j,metric in enumerate(['success','risk']):
                point_ci(axes[1+j],i-.16+k*.32,effect(row,metric,100),c,m,ms=6,lw=1.5)
    axes[0].set_xlim(0,135);axes[0].set_xticks([0,25,50,75,100])
    axes[0].set_xlabel('实测体素占环带比例 / %')
    axes[1].set_xlabel('抵达率差 / 百分点')
    axes[2].set_xlabel('风险率差 / 百分点')
    for a,label in zip(axes,['(a)  触发时的视野与例数','(b)  R4 减对照 · 越高越好','(c)  R4 减对照 · 越低越好']):title(a,label)
    legend(fig,[swatch(PURPLE,'补看 R4'),swatch(TEAL,'直接推进 R2'),key(TEAL,'R4 减 R2'),key(RED,'R4 减屏蔽帧','s')],y=-.16,n=4)
    return fig

@figure('contact_sources','历史视野与接触位置的关系，数值为次数，右图只对 R2 和 R4 分组')
def impacts():
    fig,ax=lattice(1,2,width=9.85,height=4.5,space=.55)
    labels=['P0','P3','P0F','P3F','Contour','Q8','TBSc','R2','R4']
    a=ax[0,0];title(a,'(a)  主比较的接触点历史可见性')
    names(a,labels);frame(a)
    legendcolors=[RED,GRAY,TEAL]
    def add(t,i,r):
        x=floats(r,'outside occluded visible_between_samples');total=sum(x)
        assert total==int(r['n'])
        t.text(103,i,'%d'%total,fontsize=9.9,color=INK,va='center',ha='left')
        if not total:return
        x=x*100./total
        for j,(val,start) in enumerate(zip(x,np.cumsum(x)-x)):
            if val>0:
                t.barh(i,val,left=start,height=.7,color=legendcolors[j])
                if val>16:t.text(start+.5*val,i,'%d'%round(val*total/100),color='white',fontsize=9.1,va='center',ha='center')
    for i,m in enumerate(labels):
        x=rows('confirm/impact_summary',tag=m) or rows('comparison/impact_summary',tag=m)
        add(a,i,x[0])
    t=ax[0,1];title(t,'(b)  选向与补看的接触点')
    keys=['confirm','stress','foreign','barrier']
    names(t,[z+' · '+m for z in ['主试验','极窄','异构','直管'] for m in ['R2','R4']],c=False);frame(t)
    for i,k in enumerate(keys):
        for j,tag in enumerate(['R2','R4']):add(t,2*i+j,one(k+'/impact_summary',tag=tag))
    for t in ax.ravel():
        t.set_xlabel('占该行全部接触事件的比例 / %')
        t.set_xlim(0,119);t.set_xticks([0,25,50,75,100])
    legend(fig,[swatch(c,l) for c,l in zip(legendcolors,['未进视野','在视野内被遮挡','有视线，测点未覆盖'])],y=-.15,n=3)
    return fig

@figure('turn_required','配对限制到直臂沿轴送入会受阻的实例，区间按原母场景重抽样')
def entry():
    fig,ax=lattice(1,2,width=9.6,height=4.15,space=.21)
    methods=['Contour','Q8','Deep','TBSc','R4','P3F']
    for a,f in zip(ax[0],['matrix','duct']):
        for j,flag in enumerate([1,0]):
            for i,m in enumerate(methods):
                records=rows('entry/confirm/subgroups',family=f,blocked=flag,tag=m)
                if not records:continue
                r=records[0]
                if r['lo']:
                    point_ci(a,i+.29*(j-.5),floats(r,'delta lo hi',100),[TEAL,OCHRE][j],['o','s'][j])
                else:a.plot(float(r['delta'])*100,i+.29*(j-.5),marker=['o','s'][j],color=[TEAL,OCHRE][j],mfc='none')
        names(a,methods)
        if f=='duct':a.set_yticklabels([])
        frame(a);a.axvline(0,color=GRAY,lw=1.,ls='--');a.set_xlabel('R2 与对照的抵达率之差 / 百分点')
        n=int(one('entry/confirm/subgroups',family=f,blocked=1,tag='R2')['episodes'])
        title(a,('(a)  ' if f=='matrix' else '(b)  ')+FAMILY[f]+' · 受阻 '+str(n)+' / 3200')
    left=min(a.get_xlim()[0] for a in ax[0]);right=max(a.get_xlim()[1] for a in ax[0])
    for a in ax[0]:a.set_xlim(left,right)
    legend(fig,[key(TEAL,'轴向受阻'),key(OCHRE,'轴向可通','s')],y=-.17,n=2)
    return fig

