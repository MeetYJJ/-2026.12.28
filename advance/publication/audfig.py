#!/usr/bin/python3
"""Trajectory-level diagnostics and supplementary randomized conditions."""
from chart import *

@figure('short_sight','斜孔前的反向选取。左图为原始测点沿指向孔心的纵平面切片投影，右图为全三维余量。孔心仅作事后标注')
def reversal():
    data=rows('mechanisms/horizon/decisions',id='port_932004',idx=0,tick=1)
    cloud=np.array([floats(t,'x y z') for t in rows('mechanisms/horizon/visible.csv.gz')])
    assert len(data)==2 and len(cloud)==5163
    p=floats(data[0],'tip_x tip_y tip_z');cloud-=p
    a=floats(data[0],'next_x next_y next_z')-p
    axis=a[[0,2]]/np.linalg.norm(a[[0,2]])
    others=np.array([-axis[1],axis[0]])
    cut=np.abs(cloud[:,[0,2]]@others)<=8
    figs,axes=lattice(1,2,width=9.2,height=3.55,space=.33,gridspec_kw={'width_ratios':[1.1,1]})
    ax,b=axes[0]
    title(ax,'a   已见斜壁与两条候选线');title(b,'b   到最近测点的净距')
    ax.scatter(cloud[cut,1],cloud[cut][:,[0,2]]@axis,s=8,c=GRAY,alpha=.67,lw=0,zorder=2)
    ax.scatter(a[1],np.linalg.norm(a[[0,2]]),marker='x',c=INK,s=58,lw=1.8,zorder=4)
    ax.scatter(0,0,marker='o',c=INK,s=30,lw=0,zorder=5)
    ax.annotate('孔心',(a[1],np.linalg.norm(a[[0,2]])),xytext=(139,14),fontsize=10.,
                arrowprops={'arrowstyle':'-','lw':1.,'color':GRAY},ha='center')
    frame(ax,'both');frame(b,'both')
    ax.set_xlabel('距当前球心的轴向距离 / mm');ax.set_ylabel('沿偏心方向投影 / mm')
    ax.set_xlim(-5,173);ax.set_ylim(-69,69);ax.set_xticks([0,40,80,120,160])
    ax.set_aspect('equal',adjustable='box')
    b.set_xlim(40,180);b.set_ylim(-32,68);b.set_xticks([40,60,80,112,144,176])
    b.axhline(0,lw=1,color=GRAY);b.set_xlabel('前视距离 / mm');b.set_ylabel('测点净距 / mm')
    for g in (ax,b):g.axvline(80,color=INK,lw=1,ls=':',zorder=1)
    for d,c in zip(sorted(data,key=lambda r:int(r['slot'])),[TEAL,RED]):
        u=floats(d,'x z');slope=u@axis
        ax.plot([0,80],[0,80*slope],color=c,lw=2.5,zorder=3)
        ax.plot([80,144],[80*slope,144*slope],color=c,lw=1.8,ls='--',zorder=3)
        ax.scatter(80,80*slope,s=30,lw=.55,c=c,edgecolor='white',zorder=4)
        v=np.array([u[0],1.,u[1]])
        proj=(cloud@v)/(v@v);rr=np.sum(cloud**2,axis=1)
        def gap(h):
            w=np.clip(proj,0,h)
            return np.sqrt(max(0.,np.min(rr-w*(v@v)*(2*proj-w))))-30.
        hs=np.arange(40,181)
        b.plot(hs,[gap(h) for h in hs],color=c,lw=2.2)
        for h in [80,112,144,176]:
            assert abs(gap(h)-float(d['d'+str(h)]))<1.e-6
            b.plot(h,gap(h),'o',ms=5.9,color=c,mec='white',mew=.6)
        for h in [80,144]:
            g=gap(h)
            b.text(h+4 if c==RED or h==144 else h-14,g+5.2 if c==RED or h==144 else g-11.,('{:.1f}'.format(g)).replace('-','−'),color=c,fontsize=10.4)
    legend(figs,[key(RED,'原选 24','o',2),key(TEAL,'朝孔方向 19','o',2),
                 key(GRAY,'切片测点','o',0,ms=4),key(INK,'原视距 80 mm','',1,':')],y=-.20,n=4)
    return figs


@figure('lip_grid','近挡板、远移及负对照。单板与每档宽度含 128 对镜像，远移含 128 对，开放与封闭各 128 例')
def entrance():
    groups='single W64 W72 W88 W112 distant open closed'.split()
    heads='单板 64 72 88 112 远移 开放 封闭'.split()
    who='P0 P3F R2 TBSc RampP RampN E0 E1 E3 E6M E6 E6R E8 E8R'.split()
    fig,ax=lattice(1,2,width=10.2,height=5.65,space=.13)
    for j,(stat,cmap,tit) in enumerate([('success',DEEP,'a   抵达率 / %'),('risk',FIRE,'b   风险率 / %')]):
        mat=np.array([[float(one('entrance/strata',tag=k,section=g)[stat])*100 for g in groups] for k in who])
        axis=ax[0,j];cell(axis,mat,cmap,(0.,100.),heads,who if j==0 else ['']*len(who),fmt='{:.0f}',size=9.4)
        if j>0:axis.set_yticks([])
        title(axis,tit)
        axis.set_xlabel('单板、近缝宽度 / mm 与对照组')
        for y in [3.5,5.5,9.5,11.5]:axis.axhline(y,lw=1.5,color=GRAY)
        for x in [.5,4.5,5.5]:axis.axvline(x,lw=1.2,color=GRAY)
    return fig


@figure('curvature_error','仅首个节点横移 5 mm 的平面反解，允许先求超限解再判定。方向正号表示向正 X 弯曲')
def curvature_error():
    rec=rows('mechanisms/curvature_propagation',station=1)
    dims=jget('config/arm.json')['arm']
    L=dims['length'];qmax=dims['bend_deg']
    fig,axes=lattice(2,2,width=9,height=5.9,space=.33,vertical=.59,
                     gridspec_kw={'height_ratios':[1,1.2]})
    for law,c,name in [('bar',BLUE,'万向节直杆'),('arc',TEAL,'连续圆弧')]:
        data=[t for t in rec if t['law']==law]
        d=[t for t in data if float(t['amplitude'])==5]
        assert len(d)==5
        ax=axes[0,0 if law=='bar' else 1]
        title(ax,('a   ' if law=='bar' else 'b   ')+name+'的中间形状')
        x=np.array([0.]);y=x.copy();a=0.;t=np.linspace(0,1,81)
        X=[0.];Y=[0.]
        for s in d:
            q=np.deg2rad(float(s['angle']))
            if law=='bar':
                x=x[-1]+t*L*np.sin(a+q);y=y[-1]+t*L*np.cos(a+q)
            else:
                x=x[-1]+L*t*np.sinc(q*t/(2*np.pi))*np.sin(a+q*t/2)
                y=y[-1]+L*t*np.sinc(q*t/(2*np.pi))*np.cos(a+q*t/2)
            assert abs(x[-1]-float(s['target']))<1e-8
            ax.plot(y,x,c=RED if int(s['limit']) else c,lw=2.2)
            a+=q;X.append(x[-1]);Y.append(y[-1])
        ax.plot(Y,X,'o',ms=5.8,mec=c,mew=1.3,mfc='white')
        ax.set_xlim(-8,452);ax.set_ylim(-6,8);ax.set_yticks([-5,0,5]);ax.set_xticks([0,88,176,264,352,440])
        ax.set_xlabel('纵向坐标 / mm');ax.set_ylabel('横移 / mm');frame(ax,'both')
        ax=axes[1,0];k=np.arange(1,6);vals=[float(t['angle']) for t in d]
        ax.bar(k+(.18 if law=='arc' else -.18),vals,width=.34,color=c)
        ax=axes[1,1];amps=sorted({float(t['amplitude']) for t in data})
        peaks=[max(abs(float(z['angle'])) for z in data if float(z['amplitude'])==w) for w in amps]
        ax.plot(amps,peaks,'o-',ms=4.5,lw=2,c=c,mec='white',mew=.5)
    a,b=axes[1]
    title(a,'c   五段相对偏折');title(b,'d   节点横移与所需最大偏折')
    for ax in (a,b):
        frame(ax,'y');ax.axhline(qmax,color=RED,ls='--',lw=1.3)
    a.axhline(-qmax,color=RED,ls='--',lw=1.3)
    a.set_ylim(-32,32);a.set_yticks([-25,-10,0,10,25]);a.set_xticks(range(1,6));a.set_xlabel('段号');a.set_ylabel('平面偏折 / °')
    b.set_xlabel('第一节点横移 / mm');b.set_ylabel('最大偏折绝对值 / °');b.set_xlim(-.1,7.1);b.set_ylim(0,40)
    peak=peaks[amps.index(5.)]
    b.plot(5,peak,'o',ms=7,mec='white',mfc=RED)
    b.annotate('5 mm，%.2f°'%peak,(5,peak),xytext=(.3,32),arrowprops={'arrowstyle':'->','color':GRAY,'lw':1})
    legend(fig,[swatch(BLUE,'直杆'),swatch(TEAL,'圆弧'),swatch(RED,'超限弧段'),key(RED,'25° 限制','',1.4,'--')],-.076,4)
    return fig


@figure('pcc_transfer','2048 个新几何配对下的构型映射。直杆、逐点圆弧与三点平均圆弧的抵达率、几何绳程')
def pcc_transfer():
    seq='R2 R4 TBSc Q8 Contour Deep Masked Axial Straight'.split()
    setups=[('','',BLUE,'o','万向节'),('PCC_','',RED,'s','逐点圆弧'),('PCC_','_avg',TEAL,'D','平滑圆弧')]
    fig,axes=lattice(1,2,width=8.9,height=4.1,space=.15)
    for j,(ax,metric,unit,head,xlab) in enumerate(zip(axes[0],['success','sum_abs_spool'],[100.,1.],
        ['a   同一选向器的抵达率','b   含失败的累计绳程'],['抵达率 / %','平均总绝对绳程 / mm'])):
        names(ax,seq,c=False);frame(ax);title(ax,head);ax.set_xlabel(xlab)
        if j:ax.set_yticklabels([])
        for y,k in enumerate(seq):
            x=[float(one('results/pcc/all',tag=a+k+b)[metric])*unit for a,b,c,m,l in setups]
            ax.plot([min(x),max(x)],[y,y],color=ASH,lw=1.7)
            for t,((a,b,c,m,l),v) in enumerate(zip(setups,x)):
                ax.plot(v,y+(t-1)*.17,m,ms=6.3,mec='white',mew=.6,c=c)
        if not j:ax.set_xlim(-1,104)
        else:ax.set_xlim(0,213)
    legend(fig,[key(c,l,m) for a,b,c,m,l in setups],-.152,3)
    return fig
@figure('pcc_cells','相同 F01 参数在连续弧段模型上的 32 档配对比较。每格 64 个母场景，单位为百分点')
def pcc_cells():
    fig,axes=lattice(2,3,width=10.0,height=5.7,space=.42,vertical=.45)
    for i,(f,who) in enumerate([('matrix','孔板数量'),('duct','横杆数量')]):
        raw=rows('results/pcc/cells',family=f)
        ns=sorted(set(int(z['count']) for z in raw))
        ws=sorted(set(float(z['width']) for z in raw))
        for j,(ref,other,lab) in enumerate([('PCC_R2','R2','逐点圆弧 − 万向节'),('PCC_R2_avg','PCC_R2','平滑圆弧 − 逐点圆弧'),
                                      ('PCC_R2_avg','PCC_TBSc_avg','平滑圆弧 R2 − TBSc')]):
            a=axes[i,j]
            def grid(tag):
                d={(int(z['count']),float(z['width'])):float(z['success'])*100 for z in raw if z['tag']==tag}
                assert all(int(z['episodes'])==64 for z in raw if z['tag']==tag)
                return np.asarray([[d[n,w] for w in ws] for n in ns])
            m=grid(ref)-grid(other)
            cell(a,m,DIV,(-60,60),[int(w) for w in ws],ns,fmt='{:+.1f}',size=10.1)
            a.set_ylabel(who);a.set_xlabel('开口宽度 / mm' if i==0 else '管道宽度 / mm')
            if i==0:title(a,lab,pad=9)
    return fig


def obstacle_gap(points,scene):
    gap=np.full(len(points),1e5)
    for b in scene['geom']:
        c=np.asarray(b['c'])
        h=np.asarray(b['h'])
        if b['radius']:
            delta=h-c
            t=np.clip((points-c)@delta/(delta@delta),0.,1.)
            diff=points-c-t[:,None]*delta
        else:
            diff=np.maximum(np.abs((points-c)@np.asarray(b['r']).T)-h,0.)
        gap=np.minimum(gap,np.linalg.norm(diff,axis=1)-b['radius'])
    return gap-30.

@figure('cc_passage','连续体专用场景的臂头通过余量。采用离线见证的真实插补，轴向直行采用相同纵深。负值显示重叠')
def cc_passage():
    from replays import fk
    source('scripts/replays.py')
    fig,axes=lattice(2,3,width=10.3,height=5.1,space=.18,vertical=.46)
    for row,(case,word) in enumerate([('port_932004','斜孔'),('coil_942009','弯管')]):
        d=jget('data/scenes/curve_dev/'+case+'.json.gz')
        tip=[]
        for f,g in zip(d['witness'][:-1],d['witness'][1:]):
            for t in np.linspace(0,1,25):
                p=fk((1-t)*np.array(f['q'])+t*np.array(g['q']),(1-t)*f['feed']+t*g['feed'],True)[0][-1]
                if t==0:assert np.linalg.norm(p-f['tip'])<1e-6
                tip.append(p)
        tip=np.array(tip);axis=tip.copy()
        axis[:,[0,2]]=0
        assert np.isclose(np.minimum(np.diff(tip[:,1]),0).min(),0)
        for col,ax in enumerate(axes[row]):
            frame(ax,'y')
            w=d['widths'][col]
            ax.set_xlim(-30,315)
            ax.set_ylim(-41,48 if row else 115)
            ax.axhspan(-41,0,facecolor='#fff1ee',zorder=-1)
            ax.set_xticks([0,100,200,300]);ax.set_yticks([-40,-20,0,20,40] if row else [-40,-20,0,20,40,60,80,100])
            if col:ax.set_yticklabels([])
            else:ax.set_ylabel('球面余量 / mm')
            if row:ax.set_xlabel('球心纵深 / mm')
            title(ax,word+'  '+str(w)+' mm',7)
            for mode,pts,c,style,width in [(1,axis,RED,'-',1.6),(0,tip,BLUE,'--',1.85),(1,tip,TEAL,'-',1.55)]:
                s=d['scenes'][mode*3+col]
                assert s['width']==w and s['n']==d['counts'][mode]
                gap=obstacle_gap(pts,s)
                if pts is tip:assert gap.min()>.19999
                ax.plot(pts[:,1],gap,color=c,ls=style,lw=width)
            ax.axhline(0,color=GRAY,lw=.72)
    legend(fig,[key(TEAL,'见证 · 5 层或 8 根','',2),key(BLUE,'见证 · 2 层或 2 根','',2,'--'),
       key(RED,'直行 · 5 层或 8 根','',2)],-.086,3)
    return fig


@figure('cc_bendaway','双尺度在连续弧开发组新增的 8 个失败。左图给出实际球心绕开直线预测的例子，右图核对同纵深的横移')
def bendaway():
    from replays import fk
    source('scripts/replays.py')
    rec=rows('mechanisms/density_dev/bendaway',delta=-1)
    assert len(rec)==8 and all(int(r['R2_reach']) and float(r['R2_bound'])>0 for r in rec)
    fig,axes=lattice(1,2,width=10.4,height=4.25,space=.37)
    a,b=axes[0]
    r=rec[0];case=r['id'];idx=int(r['idx']);tick=int(r['tick'])
    assert case=='coil_942009' and idx==3 and tick==1
    trail=jget('data/curve_dev/parts/curve_dev/'+case+'/R2.json.gz')[idx]
    assert trail['summary']['success']
    f=trail['steps'][tick]
    start=f['state']
    origin=np.asarray(start['tip'])
    pred,cross,wall=[floats(r,['R2_'+k+'_'+s for s in 'xyz']) for k in ('prediction','crossing','obstacle')]
    h=cross-pred;h[1]=0;h/=np.linalg.norm(h)
    other=np.cross(h,[0,1,0])
    delta=wall-pred
    t0=pred[1]-origin[1]
    points=[];v=start
    for row in trail['steps'][tick:]:
        for e in row.get('execution',[]):
            w=e['command']
            for t in np.linspace(0,1,14):
                q=(1-t)*np.array(v['q'])+t*np.array(w['q'])
                points.append(fk(q,(1-t)*v['feed']+t*w['feed'],True)[0][-1])
            v=w
    points=np.array(points)
    proj=lambda z:np.stack([z[...,1]-origin[1],(z-origin)@h],axis=-1)
    wx,wy=proj(wall)
    a.add_patch(patches.Circle([wx,wy],30,color='#f6dad7',zorder=1))
    a.plot(*proj(wall),'x',ms=7,color=RED,mew=2)
    a.text(wx-5,wy-3,'测点投影',ha='right',va='center',color=RED,fontsize=10.8)
    a.plot(*proj(points).T,c=TEAL,lw=2.5)
    slab=proj(pred);at=proj(cross)
    a.plot([0,slab[0]],[0,slab[1]],ls='--',color=RED,lw=1.85)
    a.plot([t0,t0],[slab[1],at[1]],color=INK,ls=':',lw=1.4)
    for pt,c in ((slab,RED),(at,TEAL)):a.plot(*pt,'o',mec='white',mew=.8,color=c,ms=7.2)
    a.text(t0-3,at[1]+7,'实走',ha='right',color=TEAL)
    a.text(t0+3,slab[1]-5,'外推',ha='left',color=RED)
    a.set(xlim=(-5,174),ylim=(min(wy-12,-21),max(at[1]+17,29)),xlabel='距分歧处的纵深 / mm',ylabel='沿偏离方向的横移 / mm')
    frame(a,'both')
    title(a,'a   弯管 942009，8 根 · 82 mm')
    labels=[('弯管 ' if x['type']=='coil' else '斜孔 ')+x['id'].split('_')[-1] for x in rec]
    names(b,labels,c=False);frame(b);title(b,'b   通过时实际偏离大于几何下界')
    b.set_xlim(0,20);b.set_xticks(np.arange(0,21,5));b.set_xlabel('实际轨迹偏离直线 / mm')
    for i,x in enumerate(rec):
        lb,off=floats(x,'R2_bound R2_offset')
        b.plot([lb,off],[i,i],lw=2,color=ASH)
        b.plot(lb,i,'|',mew=2.3,ms=12,c=RED)
        b.plot(off,i,'o',mec='white',mew=.6,c=TEAL,ms=7.2)
    legend(fig,[key(RED,'直线预测 128 mm','',1.8,'--'),key(TEAL,'R2 实际球心','',2.2),
                key(RED,'偏离下界','|',0,ms=12),key(TEAL,'实际偏离','o')],-.16,4)
    return fig


@figure('remove_grid','同一动作与传感条件下的方向、记忆与臂形消融。每格 200 个独立几何，数字为 R2 的抵达率减去改动后的抵达率，单位为百分点')
def remove_grid():
    fig,axes=lattice(2,3,width=10.0,height=6.,space=.34,vertical=.39)
    raw=rows('results/removal/grid_pairs')
    for i,(fam,ytitle) in enumerate([('matrix','孔板层数'),('duct','横杆根数')]):
        for j,(tag,header) in enumerate([('NoGap','去掉间隙评分'),('Now','仅当帧点评分'),('NoTrail','改为全臂横向逆解')]):
            ax=axes[i,j]
            sub=[z for z in raw if z['family']==fam and z['tag']==tag]
            ns=sorted({int(r['obstacles']) for r in sub})
            ws=sorted({int(float(r['width'])) for r in sub})
            values={(int(r['obstacles']),int(float(r['width']))):float(r['d_success_mean']) for r in sub}
            assert len(values)==16 and all(r['n']=='200' for r in sub)
            v=np.array([[100*values[n,w] for w in ws] for n in ns])
            for r in sub:
                assert abs(float(r['d_success_mean'])-(int(r['ref_only'])-int(r['other_only']))/200)<1.e-9
            cmap=DEEP
            # Highlight the few negative differences using a separate label border.
            cell(ax,v,cmap,(0,65),ws,ns,fmt='{:.1f}',size=10.6)
            for (k,l),value0 in np.ndenumerate(v):
                if value0<-.0001:ax.add_patch(patches.Rectangle((l-.46,k-.46),.92,.92,fill=False,ec=OCHRE,lw=1.4))
            ax.set_ylabel(ytitle,labelpad=4)
            ax.set_xlabel(('孔短边' if not i else '管宽')+' / mm')
            if i==0:title(ax,header,pad=9)
    return fig
@figure('remove_span','等效间隙函数和不同前视距离的闭环后果。函数由实际配置计算，右图为成组重抽样的抵达率差')
def remove_span():
    fig,axes=lattice(1,2,width=10.,height=4.1,space=.5)
    a,b=axes[0]
    cfg=jget('config/removal.json')['batches']['removal']['methods']
    r=jget('config/arm.json')['arm']['radius']
    x=np.linspace(0,90,181)
    def margin(tag):
        settings=cfg[tag]
        return np.minimum(x,settings.get('score_radius',r)+settings.get('clip',20))-r
    assert np.array_equal(margin('Diag'),margin('Ray50'))
    for tag,c,ls,lab in [('Unlimited',OCHRE,':','Unlimited'),('Ray20',RED,'--','Ray20'),('Diag',TEAL,'-','R2 与 Ray50')]:
        a.plot(x,margin(tag),color=c,ls=ls,lw=2.2,label=lab)
    a.set_xticks([0,20,30,50,70,90]);a.set_yticks([-30,-10,0,20,40,60])
    a.set_xlim(0,90);a.set_ylim(-32,62);a.legend(loc='upper left',fontsize=10.3)
    frame(a,'both');a.set_xlabel('线段距最近测点 / mm');a.set_ylabel('平移常数后的间隙项 / mm')
    title(a,'a   改动评分的饱和距离')
    tags='Far140 Near40 Full NoFeed Sparse6 NoGoal NoTurn Positive Dense24 Unlimited'.split()
    names(b,tags,c=False);frame(b);b.axvline(0,color=GRAY)
    for k,tag in enumerate(tags):
        z=one('results/removal/effects',other=tag)
        point_ci(b,k,effect(z,'success',100),BLUE if tag in ('Far140','Near40') else TEAL,ms=6)
    b.set_xlim(-.65,5.6);b.set_xlabel('R2 抵达率减去对照 / 百分点')
    title(b,'b   视距、步长及方向限制')
    return fig


@figure('two_memories','同一构型下已访位姿与送进轨迹的交互作用')
def two_memories():
    info=one('rejoin/pairs',key='duct_520071_12',t=10,slot=111)
    slot=int(info['pair']);assert slot==5 and int(info['j'])==12
    part=jget('data/rejoin/parts/%03d.json.gz'%slot)['output']
    d=part['trials']
    fig,axes=lattice(1,2,9.9,3.8,space=.34,gridspec_kw={'width_ratios':[1,1.08]})
    ax,b=axes[0]
    cats=['无','U','T','TU','V','VU','VT','VTU']
    counts=np.array([int(one('rejoin/cells',physical=0,mask=format(i,'04b'))['s']) for i in range(16)]).reshape(2,8)
    order=[0,4,1,2,5,6,3,7]
    k=np.arange(8)
    for i,y in enumerate(counts):
        c=[BLUE,TEAL][i];u=k+(i-.5)*.38
        ax.barh(u,y[order],.36,color=c,label=['原测量 M','替换测量 M'][i])
        for j,val in enumerate(y[order]):ax.text(val+.56,u[j],str(val),va='center',ha='left',fontsize=9,color=c)
    ax.set(yticks=k,yticklabels=[cats[i] for i in order],ylim=(7.62,-.6),xlim=(0,39),
           xticks=[0,10,20,30],xlabel='抵达分支数 / 共 149 组')
    ax.legend(loc='upper right',fontsize=9.7,handlelength=1.1)
    frame(ax)
    title(ax,'(a)  另取自替换轨迹的记忆项')
    title(b,'(b)  弯管再会后的臂尖位置')
    for j,x,c,s,name,dy in [(0,0,RED,'o','原记忆',-14),(1,4,BLUE,'s','只取 V',-14),(2,6,TEAL,'^','取 V 和 T',10)]:
        a=d[x]['steps'];t=np.arange(len(a))+12
        y=[v['state']['tip'][1] for v in a]
        b.plot(t,y,color=c,ms=5.8-j*.65,marker=s,ls='--' if j==2 else '-',label=name,zorder=4-j)
        b.annotate('%.1f'%y[-1],(t[-1],y[-1]),xytext=((-9,8) if j==0 else (4,dy)),ha='center',textcoords='offset points',color=c,fontsize=10.4)
    b.axvline(17,lw=1.,ls=':',color=GRAY)
    b.text(17.22,308,'第 17 拍',color=GRAY,ha='left',fontsize=10)
    b.text(17.22,298,'进给分开',color=GRAY,ha='left',fontsize=10)
    b.set(xlabel='决策拍序号',ylabel='臂尖纵坐标 / mm',xticks=np.arange(12,26,2),
          xlim=(11.6,26.4),ylim=(172,348))
    b.legend(loc='upper left',fontsize=9.7,handlelength=1.2)
    frame(b,'y')
    return fig


@figure('flip_gate','第二片孔板的深度回波使两次决策走向相反结局')
def flip_gate():
    base='partition/diagnosis/'
    info=rows(base+'outcomes')
    stream=info[0]['stream']
    assert len(info)==16
    fig,axes=lattice(2,2,9.5,6.05,.33,.62,gridspec_kw={'width_ratios':[.9,1.28]})
    for i,(method,name) in enumerate([('R2','原排序'),('Swap','换序')]):
        a,b=axes[i]
        for j,(branch,col,lab) in enumerate([('A',BLUE,'渲染一片'),('D',TEAL,'渲染两片')]):
            r=rows(base+'scores',stream=stream,tag=method,from_path=branch)
            s=sorted(r,key=lambda x:x['env'])
            assert len(s)==2 and s[0]['slot']==s[1]['slot']
            h=[float(z['score']) for z in s]
            a.plot([0,1],h,lw=2.15,ls=['-','--'][j],color=col,label='槽 '+s[0]['slot']+' · '+str(int(float(s[0]['ds'])))+' mm')
            for k,v in enumerate(h):
                a.scatter(k,v,s=57,fc=col if k==j else 'white',ec=col,lw=1.8,zorder=7)
                a.text(k+(.058 if k else -.058),v,format(v,'.2f').replace('-','−'),ha='left' if k else 'right',va='center',color=col,fontsize=10.5)
            p=rows(base+'tracks',stream=stream,tag=method,env=branch)
            label=one(base+'outcomes',stream=stream,tag=method,arm=branch)
            t=[int(u['t']) for u in p]
            y=[float(u['y']) for u in p]
            if label['status']=='contact':
                t.append(t[-1]+1)
                y.append(float(label['end_y']))
            b.plot(t,y,lw=2.2,marker=['o','s'][j],markersize=[4.4,3.5][j],ls=['-','--'][j],color=col,label=lab)
            end={'success':'抵达','budget':'耗尽','contact':'接触'}[label['status']]
            where={'success':(6,2),'budget':(0,-14),'contact':(-4,11)}[label['status']]
            b.annotate(end,(t[-1],y[-1]),xytext=where,textcoords='offset points',fontsize=10.3,
                       ha='right' if end=='耗尽' else ('center' if end=='接触' else 'left'),color=col)
            if end=='接触':b.plot(t[-1],y[-1],marker='x',mew=2,ms=8,color=RED,zorder=8)
        frame(a,'y');a.axhline(0,ls=':',color=GRAY,lw=1)
        a.set(xlim=(-.44,1.44),ylim=(-11.5 if i else -8,19),xticks=[0,1],xticklabels=['一片','两片'],ylabel='候选得分')
        if i:a.set_yticks([-5,0,5,10,15])
        frame(b,'y');b.axvline(11,ls=':',color=GRAY,lw=1.1)
        b.set(xlim=(-.45,25.85),ylim=(-53,368),xticks=[0,5,10,15,20,25],ylabel='臂尖纵坐标 / mm')
        b.text(11,-31,'11',ha='center',va='bottom',fontsize=9.6,color=GRAY,bbox=dict(fc='white',lw=0,pad=.65))
        b.legend(loc='upper left',handlelength=1.9,fontsize=9.7)
        a.legend(loc='lower center' if i==1 else 'upper center',ncol=1 if not i else 2,
                 fontsize=9.6,handlelength=1.4,columnspacing=.8,handletextpad=.46,frameon=False)
        title(a,'('+('ac'[i])+')  '+name+'在第 11 拍的评分')
        title(b,'('+('bd'[i])+')  '+name+'的推进轨迹')
        if i==1:a.set_xlabel('生成深度的隔板数');b.set_xlabel('拍序号')
    return fig

