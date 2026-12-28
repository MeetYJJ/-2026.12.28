"""Paired cells and exact weight-shift envelopes for the crossed controllers."""
from chart import *
@figure('bank_cells','同一候选库内改变打分，十二个工况的配对抵达率差')
def cell_groups():
    data=rows('cross_mix/cells')
    order=[(r['family'],r['count'],r['width']) for r in data if r['ref']=='RG' and r['other']=='FG']
    assert len(order)==12
    D={(r['ref'],r['other'],r['family'],r['count'],r['width']):float(r['success'])*100 for r in data}
    xtags='GVU'
    fig,axes=lattice(1,2,width=8.6,height=5.2,space=.17)
    for t,(control,title0) in enumerate([('F','(a)  R 减点云功 F'),('T','(b)  R 减触须 T')]):
        A=axes[0,t]
        d=np.array([[D[('R'+k,control+k)+q] for k in xtags] for q in order])
        label=[dict(coil='旋管',port='斜孔')[f]+'   '+w+' × '+n for f,n,w in order]
        def fmt(v,i,j):
            return (('{:+.1f}'.format(v)).replace('-','−') if v else '0')
        cell(A,d,ramp(RED,'#f5b497','#f6f6f1','#b0dcd5',TEAL,INK),(-36,54),list(xtags),[] if t else label,fmt,10.8)
        A.axhline(5.5,color=INK,lw=1.35)
        title(A,title0)
    return fig
@figure('bank_weights','工况权重重排对同库抵达率差的影响')
def weights():
    fig,axes=lattice(1,2,width=9.3,height=3.68,space=.31)
    handles=[]
    for j,(other,top,name) in enumerate([('F',60,'(a)  R 减 F'),('T',12,'(b)  R 减 T')]):
        a=axes[0,j];title(a,name);frame(a,'y')
        a.axhline(0,color=GRAY,lw=.8);a.axhline(3,color=RED,lw=1.1,ls='--')
        a.set_xlabel('转移的总权重 / %');a.set_ylabel('最低抵达率差 / 百分点')
        for k,c,mk,ls in [('U',PURPLE,'^','--'),('V',OCHRE,'s','-.'),('G',TEAL,'o','-')]:
            d=rows('cross_mix/bounds',ref='R'+k,other=other+k)
            x=np.array([float(r['tv']) for r in d])*100
            y=np.array([float(r['worst']) for r in d])*100
            a.plot(x,y,color=c,lw=1.8,ls=ls)
            tick=one('cross_mix/radius',ref='R'+k,other=other+k)
            a.plot(float(tick['radius3'])*100,3,marker=mk,c=c,ms=6.5,ls='none')
            if j==0:handles.append(key(c,k+' 库',mk,1.8,ls))
        a.set_xlim(0,top)
        if not j:a.set_xticks([0,15,30,45,60]);a.set_ylim(-.6,24.6)
        else:a.set_xticks(np.arange(0,13,3));a.set_ylim(-2,4.15)
    legend(fig,[*handles[::-1],key(RED,'3 个百分点',None,1.3,'--')],-.18,4)
    return fig


@figure('section_cells','截面导引在斜孔和旋管内的未抵达次数')
def sec_cells():
    fig,axe=lattice(1,2,width=9.3,height=3.74,space=.14)
    tags='R2 TBSc Plane Flow PlaneExp FlowExp PlaneZero FlowZero'.split()
    for i,f in enumerate(['port','coil']):
        ax=axe[0,i]
        a=[[int(r['success_n']) for r in rows('results/curve_plane/cells',family=f,tag=t)] for t in tags]
        allr=rows('results/curve_plane/cells',family=f,tag='R2')
        assert len(allr)==6 and all(z['episodes']=='200' for z in allr)
        m=200-np.array(a)
        cell(ax,m,ramp('#f1f5f5','#bad8d5',TEAL,INK),(0,200),
            [str(int(float(z['width'])))+'×'+str(z['count']) for z in allr],tags if i==0 else [],lambda v,r,c:str(int(v)),10.8)
        title(ax,'(a)  斜孔' if i==0 else '(b)  旋管')
        for k in range(6):
            if k%2:ax.axvline(k+.5,color=INK,lw=.5)
        for k in range(3):
            left,right=allr[2*k:2*k+2]
            assert float(left['width'])==float(right['width']) and int(left['count'])<int(right['count'])
        ax.set_xlabel('孔径（mm） × 孔板数' if not i else '宽度（mm） × 横杆数')
    return fig


@figure('repeated_methods','分批抵达率与风险差。空行无共同方法，菱形是该方法实际入选批次合并。')
def repeated_methods():
    keys=[(r['batch'],r['version']) for r in rows('pool/registry',law='R2')]
    assert len(keys)==7
    fig,ax=lattice(2,3,10.65,6.14,space=.22,vertical=.47)
    fig.subplots_adjust(left=.119,right=.99,bottom=.08,top=.916)
    for i,outcome in enumerate(['success','risk']):
        for j,(code,key) in enumerate([('TBSc','R2 减触须'),('Dual','R2 减双尺度'),('VisualWork','R2 减点云功')]):
            a=ax[i,j]
            whole=one('pool/effects',ref='R2',other=code)
            bits={r['batch']:r for r in rows('pool/batch',ref='R2',other=code)}
            assert len(bits)==int(whole['batches'])
            a.axhspan(6.55,7.46,color=LIGHT)
            a.axvline(0,color=INK,ls=':',lw=1,zorder=3)
            a.set_ylim(7.6,-.65)
            a.set_yticks(np.arange(8))
            a.set_yticklabels([v for n,v in keys]+['合并'] if j==0 else [])
            a.tick_params(axis='y',length=0,pad=6)
            a.grid(axis='x');a.spines['left'].set_visible(False)
            if i==0:title(a,'('+chr(ord('a')+j)+')  '+key)
            for h,r in enumerate([bits.get(n) for n,v in keys]+[whole]):
                if not r:continue
                center,lo,hi=effect(r,outcome,100.)
                color=(TEAL if i==0 else OCHRE) if h<7 else INK
                a.plot([lo,hi],[h,h],lw=1.55,color=color,zorder=4)
                a.scatter([lo,hi],[h,h],marker='|',s=36,lw=1.,c=color,zorder=5)
                a.scatter([center],[h],marker='o' if h<7 else 'D',s=40 if h<7 else 47,ec='white',lw=.7,c=color,zorder=6)
            a.margins(x=.125)
            a.xaxis.set_major_locator(MaxNLocator(5))
            a.set_xlabel(('抵达率差' if i==0 else '风险差')+' / 百分点')
    return fig

@figure('pooled_geometry','同配置法的逐格贡献。以左列方法减右列方法，单位为百分点。')
def pooled_geometry():
    fig,ax=lattice(1,2,10.55,5.08,space=.23)
    fig.subplots_adjust(left=.128,right=.995,top=.895,bottom=.16)
    for j,(o,other) in enumerate([('success','抵达率差'),('risk','风险差')]):
        a=ax[0,j]
        order=[(r['family'],r['width'],r['count']) for r in rows('pool/cells',ref='R2',other='TBSc')]
        cols=[('R2','TBSc'),('R2','VisualWork'),('R2','Dual'),('R4','Masked')]
        names=['触须','点云功','双尺度','补看']
        matrix=np.zeros((12,4))
        for k,(u,v) in enumerate(cols):
            X=rows('pool/cells',ref=u,other=v)
            assert [(r['family'],r['width'],r['count']) for r in X]==order
            matrix[:,k]=100*np.array([float(z[o+'_d']) for z in X])
        top=max(1.,np.ceil(np.max(np.abs(matrix))))
        label=[dict(coil='旋管',port='斜孔')[f]+'  '+w+' × '+n for f,w,n in order]
        def fmt(v,i,j):
            return (('{:+.1f}'.format(v)).replace('-','−') if abs(v)>=.05 else '0')
        cmr=ramp(RED,'#f3c3af','#f6f7f3','#a2dbcc',TEAL,INK)
        cell(a,matrix,cmr if j==0 else cmr.reversed(),(-top,top),names,[] if j else label,fmt,10.55)
        a.axhline(5.5,color=INK,lw=1.35)
        title(a,'('+chr(97+j)+')  '+other)
    return fig

