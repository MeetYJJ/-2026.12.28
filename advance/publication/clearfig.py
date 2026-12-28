"""Geometry, conditional actions and later decisions in CLR01."""
from chart import *
from rigfig import hull
@figure('slot_sections','同一母场景中的障碍方向和时序。每列采用相同的视向与比例。')
def slots():
    f,A=lattice(2,6,width=10.15,height=3.50,space=.11,vertical=.46)
    f.subplots_adjust(left=.055,right=.998,bottom=.1,top=.9)
    for i,(kind,seed) in enumerate([('slot',1700000),('rail',1710000)]):
        group=jget('data/scenes/curve_slots/'+kind+'_'+str(seed)+'.json.gz')
        pair=[group['scenes'][k] for k in (0,3)]
        chosen=[q['index'] for q in pair[0]['gates']]
        assert len(chosen)==2
        for j,gate in enumerate(sorted(pair[1]['gates'],key=lambda q:q['index'])):
            assert j==gate['index']
            a=A[i,j];a.set_aspect(1);a.axis('off')
            w=np.asarray(gate['center']);x,z=np.array(gate['x'])[::2],np.array(gate['along'])[::2]
            gap=gate['gap']*.5;L=gate['length']*.5
            R=np.stack([x,z])
            if i==0:
                square=np.array([[-1,-1],[1,-1],[1,1],[-1,1]],float)
                a.add_patch(patches.Polygon(98*square@R,ec=ASH,fc='#dce4eb',lw=.8))
                a.add_patch(patches.Polygon(square@np.diag([gap,L])@R,ec=INK,fc='white',lw=1.25))
            else:
                y=gate['radius']
                for s in (-1,1):
                    v=s*(gap+y)*x
                    hull(a,v-L*z,v+L*z,y,fc=ASH,ec=INK,lw=1.05)
            # Orthographic projection of a sphere at the centre, drawn to scale.
            a.add_patch(patches.Circle((0.,0.),30.,fc=SEA,ec=TEAL,lw=1.28))
            a.plot([0],[0],marker='+',ms=5,mew=1.2,color=TEAL)
            a.set_xlim(-141,141);a.set_ylim(-143,143)
            ink=BLUE if j in chosen else GRAY
            a.text(.5,1.04,'{:.0f} mm'.format(w[1]),transform=a.transAxes,ha='center',va='bottom',fontsize=10.6,fontweight='bold' if j in chosen else 'normal',color=ink)
            if j in chosen:
                a.plot([.19,.81],[1.,1.],lw=2.4,c=ink,transform=a.transAxes,clip_on=False)
            if j==0:a.text(-.18,.5,['长缝','杆对'][i],ha='right',va='center',transform=a.transAxes,fontweight='bold',color=INK,fontsize=11.4)
    return f
@figure('clr_scales','实测间隙的物理含义、不同扣分函数与当前主域的改向和挽回')
def cost():
    f,A=lattice(1,3,width=10.1,height=3.02,space=.54,gridspec_kw={'width_ratios':[.85,1.,1.28]})
    f.subplots_adjust(left=.035,right=.998,bottom=.13,top=.91)
    a,b,c=A[0]
    a.axis('off');a.set_aspect(1);title(a,'(a)  虚拟横移量')
    a.add_patch(patches.Circle((0.,0.),4.,fc=LIGHT,ec=ASH,lw=1.15))
    a.add_patch(patches.Circle((0.,0.),2.,fc=SEA,ec=TEAL,lw=1.6))
    a.plot([0],[0],marker='o',ms=3.7,color=INK)
    for tip,label,pt,col in [((0.,4.),'4 mm',(-.2,3.1),GRAY),((2.,0.),'2 mm',(.83,-.36),TEAL)]:
        a.annotate('',xy=tip,xytext=(0.,0.),arrowprops=dict(arrowstyle='->',color=col,lw=1.6))
        a.text(*pt,label,color=col,ha='right' if pt[0]<0 else 'center',va='center',fontsize=10.7)
    a.set_xlim(-4.43,4.43);a.set_ylim(-4.63,4.05)
    a.text(0.,-3.04,'面积占 25%',ha='center',va='center')
    title(b,'(b)  对原分的扣减')
    x=np.linspace(0.,5.,121)
    for lab,price,col in [('Heavy',12,PURPLE),('Area',6,TEAL),('Light',3,GRAY),('Linear',6,OCHRE)]:
        y=price*(1-np.minimum(1,x/4.)**(1 if lab=='Linear' else 2))
        b.plot(x,y,label=lab,lw=2.2 if lab=='Area' else 1.55,color=col,ls='--' if lab=='Linear' else '-')
    frame(b,'y');b.set_ylim(-.25,13.);b.set_xlim(0.,5.3);b.set_yticks([0,3,6,9,12])
    b.set_xlabel('端点余量 / mm');b.legend(loc='upper right',fontsize=9.6,handlelength=1.3,handletextpad=.45)
    title(c,'(c)  相对 R2 的成败变化')
    labels=['Area','Light','Heavy','Linear','Tip','Coarse']
    for i,t in enumerate(labels):
        z=one('curve_area/timing',tag=t,family='all');l=int(z['loss']);g=int(z['gain'])
        c.barh(i,-l,color=RED,height=.49);c.barh(i,g,color=TEAL,height=.49)
        c.text(-l-.75,i,str(l),color=RED,ha='right',va='center',fontsize=10.2)
        c.text(g+.75,i,str(g),color=TEAL,ha='left',va='center',fontsize=10.2)
    c.set_xlim(-12,23);c.axvline(0,color=GRAY,lw=.79)
    c.set_ylim(len(labels)-.45,-.55);c.set_yticks(range(len(labels)));c.set_yticklabels(labels);c.tick_params(axis='y',length=0)
    c.set_xticks([-10,0,10,20]);c.set_xticklabels(['10','0','10','20']);frame(c)
    c.set_xlabel('丢失        抵达次数        挽回')
    return f

def actual(batch):
    groups=rows('proximity/curve_'+batch+'/starts.csv.gz',changed=1,anchor=1,complete=1)
    table='proximity/curve_'+batch+'/effects'
    f,M=lattice(1,2,width=10.3,height=3.92,space=.65,gridspec_kw={'width_ratios':[1.14,1.]})
    f.subplots_adjust(left=.06,right=.986,bottom=.12,top=.88)
    a,b=M[0]
    title(a,'(a)  端点间隙变化 / mm')
    a.plot([0,4],[0,4],ls='--',c=GRAY,lw=1.)
    a.axhline(0,color=GRAY,lw=1.)
    styles=[(0,SKY,8,'o','结局同'),(1,TEAL,40,'^','挽回'),(-1,RED,46,'x','丢失')]
    for d,col,size,mark,label in styles:
        z=[r for r in groups if int(r['total_success'])==d]
        a.scatter([float(r['delta_seen']) for r in z],[float(r['caps_shift']) for r in z],s=size,color=col,
               marker=mark,alpha=.46 if not d else 1.,linewidths=1.75 if d<0 else 0.,zorder=3+d*d,
               label=label+'  '+str(len(z)))
    a.set_xlabel('保留测点的间隙变化');a.set_ylabel('完整障碍的间隙变化')
    a.legend(loc='upper left',fontsize=10.1,handletextpad=.13,markerscale=1.15,borderpad=.12)
    frame(a,'both')
    labels=['仅分歧帧','仅后续','分歧帧贡献','后续贡献','交互差','全部']
    title(b,'(b)  动作切换的抵达差',pad=12)
    b.axvline(0,c=INK,lw=1.)
    for y,name in enumerate(['first_base','later_base','intro','after','interaction','total']):
        r=one(table,family='all',outcome='success',contrast=name)
        d,l,h=floats(r,'d lo hi',100)
        col=OCHRE if y in (0,2) else BLUE if y in (1,3) else TEAL if y==5 else GRAY
        b.plot([l,h],[y,y],color=col,lw=2.)
        b.scatter([d],[y],color=col,s=41,edgecolors='white',linewidths=.7,zorder=3)
    b.set_ylim(5.53,-.56)
    b.set_yticks(range(len(labels)));b.set_yticklabels(labels);b.tick_params(axis='y',length=0)
    b.set_xlabel('差值及 95% 区间 / 百分点')
    frame(b);b.xaxis.set_major_locator(MaxNLocator(nbins=6))
    return f
@figure('clr_true','首次命令变化对端点间隙和后续抵达的影响，斜孔和弯管')
def actual_one():return actual('area')
@figure('clr_slottrue','首次命令变化对端点间隙和后续抵达的影响，长缝和杆对')
def actual_two():return actual('slots')

@figure('clr_sightline','Dual 报险前的见证点投影与原始回波余量。见证取检测时刻，不用未执行完的指令反推视线。')
def vision_slack():
    group=rows('throat/projection',tag='Dual',phase='until')
    assert len(group)==154 and all(not int(z['inside']) for z in group)
    f,L=lattice(1,2,width=10.2,height=4.24,space=.34,gridspec_kw={'width_ratios':[.97,1.1]})
    f.subplots_adjust(left=.072,right=.985,bottom=.18,top=.89)
    a,b=L[0]
    title(a,'(a)  首帧投影')
    title(b,'(b)  最接近视场时的偏离量')
    a.add_patch(patches.Rectangle((-1,-1),2,2,ec=GRAY,fc=LIGHT,lw=1.25))
    a.text(0,0,'相机画幅',ha='center',va='center',color=GRAY)
    a.set_xlim(-1.75,1.75);a.set_ylim(-2.1,2.1)
    a.set_ylabel('竖直投影 / 半幅高');a.set_xlabel('水平投影 / 半幅宽')
    a.set_xticks([-1.5,-1,-.5,0,.5,1,1.5]);a.set_yticks([-2,-1,0,1,2])
    b.set_xlabel('与最不利视锥面的坐标差 / mm');b.set_ylabel('原始测点的指令端点余量 / mm')
    b.set_ylim(-.5,26);b.set_xlim(-.5,18.)
    b.axhline(.8,ls=':',c=RED,lw=1.35)
    b.axhline(2.6,ls='--',c=ASH,lw=1.15)
    b.set_xticks([0,3,6,9,12,15,18])
    b.text(17.95,2.86,'2.6',ha='right',va='bottom',color=GRAY,fontsize=10)
    b.text(17.95,1.07,'0.8',ha='right',va='bottom',color=RED,fontsize=10)
    for is_seen,marker,col,name in [(False,'^',OCHRE,'未测到报告物'),(True,'o',TEAL,'测到其他部位')]:
        subset=[q for q in group if bool(int(q['hit_returns']))==is_seen]
        style=dict(marker=marker,s=32 if is_seen else 38,alpha=.79,color=col,linewidths=.65,edgecolors='white',zorder=2)
        a.scatter([float(p['x']) for p in subset],[float(p['z']) for p in subset],**style)
        b.scatter([float(p['miss']) for p in subset],[float(p['end_raw']) for p in subset],label=name+'  '+str(len(subset)),**style)
    frame(a,'both');frame(b,'both')
    b.legend(loc='upper left',borderpad=.05,handletextpad=.12,fontsize=10.4)
    return f

