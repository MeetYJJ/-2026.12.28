"""Geometry and measured effects of pure camera setback with symmetric arcs."""
from chart import *

def camera(a,b):
    # Probe 3 in the 0-degree sweep, directed vertically (z).
    start=np.array([0.,-470.,0.])
    w=0.;joints=[start.copy()];line=[]
    for i,v in enumerate([a,-a,-a,a,b]):
        s=np.arange(101)/100.
        if i<4:
            y=88.*(np.sin(w+v*s)-np.sin(w))/v if v else s*88.
            x=88.*(np.cos(w+v*s)-np.cos(w))/v if v else np.zeros_like(s)
            path=np.stack([x,y,0*s],axis=-1)
            w+=v
        else:
            assert abs(w)<1e-12
            path=np.stack([0*s,88.*np.sin(s*b)/b,88.*(1.-np.cos(s*b))/b],axis=-1)
        p=start+path;joints.append(p[-1]);start=p[-1]
        line.extend(p)
    eye=start+[0,30.*np.cos(b),30.*np.sin(b)]
    return np.asarray(line),np.array(joints),eye
def piercing(eye,b,y):
    c=jget('config/arm.json')['sensor']
    y0=eye[1]
    f=np.array([0.,np.cos(b),np.sin(b)]);u=np.array([0.,-np.sin(b),np.cos(b)])
    corners=[]
    for i,k in [(1,1),(1,-1),(-1,-1),(-1,1),(1,1)]:
        d=f+c['tan_x']*np.cross(f,u)*i+c['tan_z']*k*u
        corners.append(eye+d*(y-y0)/d[1])
    return np.stack(corners)

@figure('lift_pair','相同横向位置与朝向下的连续弧轴向缩短和视锥截面')
def paired():
    row=one('retreat_pilot/probes',idx=0,number=0,frame=3)
    b=.265
    f=plt.figure(figsize=(9.65,4.20))
    s=f.add_gridspec(2,2,width_ratios=[1.56,1.],height_ratios=[1.,1.24],wspace=.28,hspace=.82)
    a=f.add_subplot(s[0,0]);g=f.add_subplot(s[1,0]);h=f.add_subplot(s[:,1])
    for ax in [a,g,h]:frame(ax,'both')
    a.set_xlabel('');a.set_ylabel('X / mm')
    a.set_xlim(-495,25);a.set_ylim(-46,20);a.set_yticks([-40,-20,0]);a.set_xticks([-450,-350,-250,-150,-50])
    title(a,'（a）臂轴投影　纵深 Y / mm',pad=4)
    h.set_aspect('equal','box');h.set_xlabel('X / mm');h.set_ylabel('Z / mm')
    h.set_xlim(-35,35);h.set_ylim(-2,53);h.set_yticks([0,10,20,30,40,50])
    title(h,'（c）纵深 6.75 mm 的视锥截面',pad=6)
    for k,ang,col,sh in [('Lift',.42,TEAL,SEA),('Flat',0.,OCHRE,'#f9e8d6')]:
        path,q,eye=camera(ang,b)
        ny='ya' if k=='Lift' else 'yb'
        assert np.linalg.norm(eye-np.array([float(row[x]) for x in ['x',ny,'z']]))<1.e-7
        a.plot(path[:,1],path[:,0],color=col,lw=2.1,ls='-' if ang else '--')
        a.plot(q[:,1],q[:,0],'o',color=col,mec='white',mew=.6,ms=6.2)
        a.plot([q[-1,1],eye[1]],[0,0],color=col,lw=1.6)
        a.plot(eye[1],eye[0],'>',ms=7.,mec='white',mew=.5,c=col)
        poly=piercing(eye,b,6.75)[:,::2]
        h.fill(*poly.T,color=sh,alpha=.9)
        h.plot(*poly.T,color=col,lw=1.95,ls='-' if ang else '--')
        h.plot(0.,eye[2]+(6.75-eye[1])*np.tan(b),'o',mec='white',ms=6.8,c=col)
        h.text(0.,41.2 if ang else 27.6,k,color=col,ha='center',weight='bold',fontsize=11.7)
    g.set_xlim(.65,8.35);g.set_ylim(0.,12.);g.set_xticks(np.arange(1,9));g.set_yticks([0,4,8,12])
    g.set_ylabel('后移量 / mm');g.set_xlabel('换视序号')
    title(g,'（b）两光心的轴向距离',pad=6)
    h0=np.array([float(r['lens_gap']) for r in rows('retreat_pilot/probes',idx=0,number=0)])[1:]
    g.plot(np.arange(1,9),h0,c=TEAL,lw=2.1,marker='o',ms=6.3,mec='white',mew=.7);g.fill_between(np.arange(1,9),h0,color=SEA)
    g.text(4.,6.2,'%.2f mm'%max(h0),ha='center',color=TEAL,weight='bold')
    return f


@figure('workbench','独立连续弧试验中，同一净宽和障碍数量下的抵达率及风险率')
def workbench():
    data=rows('results/workarc_test/cells')
    t=['P0F','Work','VisualWork','Contour','TBSc','Active']
    labels=[];u=[];v=[]
    for family,ncounts,widths in [('port',[2,5],[68,76,94]),('coil',[2,8],[82,92,110])]:
        for w in widths:
            for n in ncounts:
                label='斜孔' if family=='port' else '横杆'
                labels.append('%s %d × %d'%(label,n,w))
                d=[next(k for k in data if k['family']==family and int(k['count'])==n and
                    float(k['width'])==w and k['tag']==x and int(k['episodes'])==200) for x in t]
                u.append([100*int(r['success_n'])/200 for r in d]);v.append([100*int(r['risk_n'])/200 for r in d])
    f,a=lattice(1,2,width=11.25,height=5.35,space=.12)
    lab=['P0F','Work','视觉功','轮廓','TBSc','R2']
    for j,(values,top,text) in enumerate([(u,100,'（a）抵达率 / %'),(v,50,'（b）风险率 / %')]):
        ax=a[0,j]
        cell(ax,np.array(values),DEEP if not j else FIRE,[0,top],lab,
           labels if not j else ['']*len(labels),fmt=lambda x,i,k:'%g'%x,size=10.45)
        title(ax,text,pad=8.)
        ax.axhline(5.5,color='white',lw=4)
        ax.axhline(5.5,color=GRAY,lw=1.2)
        ax.axvline(4.5,color='white',lw=2)
    return f


@figure('pixel_pitch','同一无遮挡球的像素采样、最近射线及命中充分界')
def pitch():
    f,axs=plt.subplots(1,2,figsize=(10.4,3.9),sharey=True,gridspec_kw={'wspace':.12})
    for ax,key,name,c in zip(axs,['Flat','Lift'],['（a）原位','（b）轴向缩短'],[OCHRE,TEAL]):
        r=rows('pixel_pitch/ball',tag=key)
        x,y,u,contact=np.array([[float(t[k]) for k in ['width','actual','upper','contact']] for t in r]).T
        cross=min(x[u<=.75])
        assert np.all(y<=u+1.e-10) and np.all((y>.75)==contact)
        frame(ax,'y')
        ax.set_yscale('log');ax.set_ylim(.006,4.9)
        ax.axvspan(cross,195,color=SEA,alpha=.59)
        ax.axhline(.75,color=RED,lw=1.6)
        ax.plot(x,u,ls='--',color=GRAY,lw=1.8)
        ax.plot(x,y,'-o',ms=4.5,color=c,mew=.6,mec='white',lw=1.3)
        bad=y>.75
        ax.scatter(x[bad],y[bad],marker='X',color=RED,edgecolor='white',linewidth=.6,s=72,zorder=10)
        ax.set_xticks([16,40,64,96,128,160,192])
        ax.set_yticks([.01,.025,.06,.15,.35,.75,1.5,3.5])
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v,p:'%g'%v))
        ax.minorticks_off()
        ax.set_xlim(10,195)
        ax.text(126,2.85,'充分界  ≥ %d 列'%cross,ha='center',va='center',fontsize=11.,weight='bold',color=TEAL)
        ax.text(190,.89,'球半径',ha='right',va='bottom',color=RED,fontsize=10.1)
        ax.text(146,.49 if key=='Flat' else .54,'上界',ha='center',color=GRAY,fontsize=10.4)
        ax.set_xlabel('像素列数')
        if key=='Lift':
            ax.annotate('64 列漏测',xy=(64,.754),xytext=(81,1.46),ha='center',color=RED,fontsize=10.1,
                arrowprops={'arrowstyle':'-','color':RED,'lw':.9})
        title(ax,name+'　'+key,pad=7.)
    axs[0].set_ylabel('球心至最近测线距离 / mm')
    return f

@figure('roi_chain','替换评分后的第一步和后续覆盖贡献')
def chain():
    f,axs=plt.subplots(1,2,figsize=(10.5,3.95),sharex=True,gridspec_kw={'wspace':.52})
    for ax,tags,name in zip(axs,('P0 EndF BothF NoG P135 Feed FeedEnd','H0 OnlyF Coverage Mix1 Mix10 Mix100 R2'),
                           ('（a）从构型候选中选动作','（b）从同一方向库中选动作')):
        d=[one('goal/decomposition',tag=k) for k in tags.split()]
        u,v=np.array([(float(s['first'])/125.,float(s['next'])/125.) for s in d]).T
        assert all(abs(x+y-float(one('results/goal/all',tag=r['tag'])['gain'])*100)<1.e-6 for x,y,r in zip(u,v,d))
        k=np.arange(len(d))
        frame(ax,'x')
        ax.set_yticks(k);ax.set_yticklabels(tags.split(),fontsize=11.)
        ax.set_ylim(len(k)-.4,-.65);ax.set_xlim(0,40.6);ax.set_xticks(range(0,41,10))
        ax.barh(k,u,.63,color=OCHRE,label='第一步')
        ax.barh(k,v,.63,left=u,color=TEAL,label='其后')
        for i,(x,y) in enumerate(zip(u,v)):
            ax.text(x+y+.55,i,f'{x+y:.1f}',ha='left',va='center',fontsize=10.6,color=INK)
        ax.set_xlabel('平均全程新增覆盖 / %')
        title(ax,name,pad=8)
    legend(f,[swatch(OCHRE,'第一步'),swatch(TEAL,'其后')],y=-.17,n=2)
    return f
