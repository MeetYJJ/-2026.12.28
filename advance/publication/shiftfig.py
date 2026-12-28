"""Fixed order intervention and the local point-cloud condition."""
from chart import *

@figure('shift_order','交替孔径的局部换向频率及分层抵达差')
def shift_order():
    phase=['tight-first','wide-first']
    labels=['先窄后宽','先宽后窄']
    fig,q=lattice(2,2,width=10.3,height=6.1,space=.35,vertical=.61)
    edges=np.arange(-30,331,20);centers=.5*(edges[:-1]+edges[1:])
    z=np.zeros((2,2,len(centers),2),dtype=int)
    fp=source('analysis/shift/gates.csv.gz')
    with gzip.open(fp,'rt',encoding='utf8') as f:
        for row in csv.DictReader(f):
            if row['tag']!='Space8':continue
            ix=int(np.clip(np.searchsorted(edges,float(row['y']),side='right')-1,0,len(centers)-1))
            z[phase.index(row['phase']),int(row['n']=='6'),ix,int(row['far'])]+=1
    for i in range(2):
        ax=q[0,i]
        for j,c in enumerate((BLUE,TEAL)):
            n=z[i,j].sum(axis=1)
            r=one('shift/gate_totals',tag='Space8',count=2+4*j,phase=phase[i])
            assert int(r['eligible'])==n.sum() and int(r['far'])==z[i,j,:,1].sum()
            active=n>0
            ax.plot(centers[active],100.*z[i,j,active,1]/n[active],color=c,marker=['o','s'][j],ms=5,lw=1.8)
        for y in [45,78,111,211,244,277]:
            ax.axvspan(y-5,y+5,color='#e9ccb1' if (y<140)==(i==0) else '#cae2ed',alpha=.52,zorder=-1)
        frame(ax,'y')
        title(ax,'（%s）%s的远距分支占比'%('ab'[i],labels[i]))
        ax.set_xlabel('当前臂端球心纵坐标 / mm')
        ax.set_ylabel('使用双尺度 / %')
        ax.set_xticks([-30,50,140,220,310]);ax.set_ylim(-4,106);ax.set_xlim(-36,316)
        ax.legend(handles=[key(BLUE,'2 片','o',1.8),key(TEAL,'6 片','s',1.8)],
            loc=['lower right','lower left'][i],ncol=2,frameon=True,facecolor='white',edgecolor='none',framealpha=.92,
            borderpad=.25,columnspacing=.9,handletextpad=.5,fontsize=10.5)
        ax=q[1,i]
        for j in range(4):
            for k,cl in enumerate([BLUE,OCHRE]):
                r=one('results/shift/by_phase_effects',phase=phase[i],idx=2*j+i,other=['R2','Dual'][k])
                d,l,u=effect(r,'success',100)
                ax.errorbar([d],[j+.13*(2*k-1)],xerr=[[d-l],[u-d]],ms=5.7,color=cl,fmt=['o','s'][k],capsize=2.8,elinewidth=1.5)
        ax.set_ylim(3.6,-.68)
        ax.axvline(0,color=INK,linewidth=.95)
        ax.set_yticks(range(4));ax.set_yticklabels(['2 片 · 68','2 片 · 76','6 片 · 68','6 片 · 76'])
        ax.set_xlim(-6.5,25.5);ax.set_xticks([-5,0,5,10,15,20,25]);frame(ax)
        title(ax,'（%s）%s的抵达率差'%('cd'[i],labels[i]));ax.set_xlabel('Space8 减对照 / 百分点')
        ax.legend(handles=[key(BLUE,'与 R2 比','o'),key(OCHRE,'与 Dual 比','s')],loc='lower right',
            frameon=True,facecolor='white',edgecolor='none',ncol=2,framealpha=.90,columnspacing=1,handletextpad=.2,fontsize=10.3)
    return fig
