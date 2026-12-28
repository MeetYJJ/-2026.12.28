"""Frozen optical geometry at the two paired medians for each direction of effect."""
from chart import *
def plate(indices,titles):
    info=jget('analysis/null_proof/recast.json')
    for p,h in info['hashes'].items():assert digest(source(p))==h
    fig,ax=plt.subplots(2,3,figsize=(9.2,5.25))
    fig.subplots_adjust(wspace=.09,hspace=.60,left=.066,right=.99,bottom=.125,top=.89)
    cmap=colors.LinearSegmentedColormap.from_list('lens',['#ffe1a0','#398987','#28466c'])
    orange='#f35b1c';light='#96ebf0'
    for a,j in enumerate(indices):
        row=info['pictures'][j]
        for i,p in enumerate(row):
            s=ax[a,i];v=p['info']
            z=np.array(p['distance']).reshape((48,64));q=np.array(p['zone']).reshape((48,64))
            rgb=cmap(z/600)[:,:,:3]*.84
            rgb[z<=0]=colors.to_rgb('#0d2132');rgb[q==1]=colors.to_rgb(light);rgb[q==2]=colors.to_rgb(orange)
            s.imshow(rgb,extent=[0,64,48,0],origin='upper',interpolation='nearest')
            s.set_axis_off()
            if i==0:
                s.set_title(titles[a],loc='left',fontsize=12.3,fontweight='bold',pad=7,color=INK)
                caption='运动前　已知 '+str(v['known'])+' 格'
            else:
                k=v['method'];t=' · 请求 '+str(v['request'])+'，参考 '+str(v['ref'])
                s.set_title(k+t,loc='left',fontsize=11.7,fontweight='medium',pad=7,color=BLUE if i==1 else OCHRE)
                caption=str(v['new_rays'])+' 束　新增 '+str(v['gain'])+' 格'
            s.text(.5,-.06,caption,transform=s.transAxes,ha='center',va='top',fontsize=11.1)
    h=[patches.Patch(facecolor=c,label=s) for c,s in [(orange,'穿过本帧新格'),(light,'只穿过已知目标格'),('#0d2132','无有效回波')]]
    fig.legend(handles=h,loc='lower center',bbox_to_anchor=(.405,-.018),ncol=3,columnspacing=1.6,fontsize=10.7)
    s=fig.add_axes([.79,.030,.135,.020]);s.imshow(cmap(np.linspace(0,1,128))[None,:,:3]*.84,aspect='auto')
    s.set_axis_off()
    s.text(-.06,.5,'0',transform=s.transAxes,ha='right',va='center',fontsize=10.4)
    s.text(1.06,.5,'600 mm',transform=s.transAxes,ha='left',va='center',fontsize=10.4)
    return fig

@figure('choice_photons','正解复评增减两侧的同图选择与真实新增')
def pose():
    return plate([0,1],['(a)   复评多得 510 格','(b)   复评少得 324 格'])

@figure('choice_projection','等模扰动改变观察方向与改变臂形的两组实际成像')
def projection():
    return plate([2,3],['(a)   行空间多得 262 格','(b)   零空间多得 277 格'])

