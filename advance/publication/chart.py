#!/usr/bin/python3
"""Shared graphics for the 60 mm data release. All figures use local frozen inputs."""
from pathlib import Path
import os,sys,csv,io,gzip,math,functools,itertools,json,importlib
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[name]='1'
os.environ.setdefault('MPLCONFIGDIR','/tmp/nbv60-mpl-%s'%os.getuid())
os.environ['MPLBACKEND']='Agg'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import sha,root,digest,read,atomic,dump
os.chdir(root)
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import patches,lines,colors,cm,font_manager,collections,transforms
from matplotlib.ticker import MaxNLocator,FuncFormatter
from matplotlib.gridspec import GridSpec
INK='#122f45';TEAL='#00746a';BLUE='#215c9b';OCHRE='#b25b14';RED='#ad3945';GRAY='#4c6478'
SKY='#5585bc';PURPLE='#755693';LIGHT='#f0f5f6';SEA='#dceee9';GRID='#dce5ea';GOLD='#ad8009';ASH='#8ca0b0'
FAMILY=dict(matrix='错孔隔板',duct='弯折管道',slim='临界小孔',weave='交替横管',iris='倾斜孔板',fork='误导开口',
            helix='旋转套管',lattice='未筛选格栅',plain='直管侵入')
MARKS=dict(P0='o',P3='D',B='s',P3F='^',Contour='s',TBSc='D',H0='P',R2='o',R3='>',R4='v',A='^',AR='p',
           Bound80='X',ARflex='d',noFK='<',Q8='p',Work='v',Deep='h',VisualWork='D')
PAL=dict(R2=TEAL,R1='#478a7e',H0='#40505f',R3=GOLD,R4=PURPLE,P0=BLUE,P3=SKY,P3F='#8f5972',P0F='#926e50',
         A='#888098',AR='#705781',ARflex='#7c5b86',Bound80='#b0354c',Bound20='#895d5d',Q8=GRAY,Contour=OCHRE,
         B=OCHRE,TBSc='#476099',Deep=PURPLE,Work='#894323',VisualWork='#704284',Masked=RED,noFK=RED,
         C='#847622',Random='#8b7e6f',Straight='#7f979e',Push='#597b80',Coverage='#617c3b')
FONT=font_manager.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
mpl.rcParams.update({'font.family':FONT,'font.size':11.5,'text.color':INK,'axes.labelcolor':INK,
  'axes.titlesize':12.6,'axes.labelsize':11.5,'axes.edgecolor':'#9eafbe','axes.linewidth':.82,
  'axes.spines.top':False,'axes.spines.right':False,'xtick.color':GRAY,'ytick.color':GRAY,
  'xtick.major.size':3.2,'ytick.major.size':3.2,'xtick.labelsize':10.6,'ytick.labelsize':10.6,
  'axes.titlepad':10.,'grid.color':GRID,'grid.linewidth':.72,'axes.axisbelow':True,
  'legend.frameon':False,'legend.fontsize':10.7,'lines.solid_capstyle':'round',
  'figure.facecolor':'white','savefig.facecolor':'white','axes.unicode_minus':True,
  'svg.fonttype':'none','svg.hashsalt':'advance-2026-12-27','image.interpolation':'nearest',
  'axes.labelpad':5.,'lines.linewidth':1.8,'savefig.transparent':False})
OUT=Path('figures')
OUT.mkdir(exist_ok=True)
inputs=set()
gallery={}
def figure(name,desc):
    def register(f):
        assert name not in gallery,name
        gallery[name]=(f,desc)
        return f
    return register
def source(p):
    p=Path(p);inputs.add(p.as_posix());return p
def jget(p):return read(source(p))
@functools.lru_cache(maxsize=40)
def _rows(p):
    with (gzip.open if str(p).endswith('.gz') else open)(p,'rt',encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def rows(rel,**select):
    p=Path(rel)
    if not p.suffix:p=p.with_suffix('.csv')
    if p.parts[0] not in ('analysis','tables','review','config','data'):p=Path('analysis')/p
    r=_rows(source(p))
    if select:return [x for x in r if all(x[k]==str(v) for k,v in select.items())]
    return r
def one(rel,**select):
    r=rows(rel,**select)
    assert len(r)==1,(rel,select,len(r))
    return r[0]
def floats(r,keys,mult=1.):
    if type(keys)==str:keys=keys.split()
    return np.array([float(r[k]) for k in keys])*mult
def ci(r,col,unit=1.):
    return floats(r,[col,col+'_lo',col+'_hi'],unit)
def effect(r,col,unit=1.):
    return floats(r,[col+'_d',col+'_lo',col+'_hi'],unit)
def lattice(nrow=1,ncol=1,width=8.7,height=3.8,space=.35,vertical=.5,**kwargs):
    fig,axes=plt.subplots(nrow,ncol,figsize=(width,height),squeeze=False,**kwargs)
    fig.subplots_adjust(wspace=space,hspace=vertical)
    return fig,axes
def title(ax,label,pad=10):
    ax.set_title(label,loc='left',fontweight='bold',color=INK,pad=pad)
def frame(ax,axis='x'):
    ax.grid(axis=axis)
    ax.spines['top'].set_visible(False);ax.spines['right'].set_visible(False)
def key(c,label,marker='o',lw=0,ls='-',ms=6.8):
    return lines.Line2D([],[],marker=marker,markersize=ms,color=c,linewidth=lw,label=label,linestyle=ls)
def swatch(c,label,**kwargs):
    return patches.Patch(facecolor=c,label=label,**kwargs)
def legend(fig,items,y=-.09,n=4,**kw):
    # In matplotlib 3.1, a figure-relative legend drifts during tight export.
    ax=fig.axes[0];p=ax.get_position()
    xy=((.5-p.x0)/p.width,(y-p.y0)/p.height)
    return ax.legend(handles=items,loc='lower center',bbox_to_anchor=xy,ncol=n,columnspacing=1.37,
                      handletextpad=.55,borderaxespad=0,**kw)
def color(m):return PAL.get(m,GRAY)
def mark(m):return MARKS.get(m,'o')
def linekeys(order):return [key(color(k),k,mark(k),2) for k in order]
def names(ax,labels,bold=('R2','P0'),c=True):
    ax.set_yticks(range(len(labels)));ax.set_yticklabels(labels);ax.tick_params(axis='y',length=0,pad=6)
    ax.set_ylim(len(labels)-.52,-.52)
    for t in ax.get_yticklabels():
        if t.get_text() in bold:t.set_fontweight('bold')
        if c and t.get_text() in PAL:t.set_color(color(t.get_text()))
def line(ax,x,y,m,**opt):
    defaults=dict(color=color(m),marker=mark(m),ms=5.,lw=1.95,markeredgecolor='white',mew=.45,label=m)
    defaults.update(opt)
    return ax.plot(x,y,**defaults)
def point_ci(ax,idx,extent,c=TEAL,marker='o',ms=6.,h=True,lw=1.8):
    v,lo,hi=extent
    assert lo<=hi
    # Draw the estimate separately. Percentile intervals need not contain it.
    if h:
        ax.plot([lo,hi],[idx,idx],color=c,lw=lw,solid_capstyle='butt')
        ax.plot([lo,hi],[idx,idx],'|',c=c,ms=6);a,b=v,idx
    else:
        ax.plot([idx,idx],[lo,hi],color=c,lw=lw)
        ax.plot([idx,idx],[lo,hi],'_',c=c,ms=6);a,b=idx,v
    ax.plot(a,b,marker=marker,c=c,ms=ms,mec='white',mew=.65,zorder=5)
def forest(ax,items,xlab,x0=0,ylabs=True,labels=None):
    frame(ax);ax.set_xlabel(xlab);labels=labels if labels else [r[0] for r in items]
    names(ax,labels)
    if not ylabs:ax.set_yticklabels([])
    if x0 is not None:ax.axvline(x0,color=GRAY,lw=1.05,ls='--')
    for j,(k,extent) in enumerate(items):point_ci(ax,j,extent,color(k),mark(k),ms=7.1)
def ramp(*cols):
    cmap=colors.LinearSegmentedColormap.from_list('advance',cols)
    cmap.set_bad('#d7dfe5');return cmap
DEEP=ramp('#f2f7f8','#abd8c9','#31988c','#095768','#192e50')
DIV=ramp('#a43839','#f3b7a6','#f6f5ee','#93d0c1','#00695e')
FIRE=ramp('#f2f5f8','#ffddaa','#ee9762','#ba4741','#751b41')
def cell(ax,m,cmap,limits,xticks,yticks,fmt='{:.1f}',size=11):
    lo,hi=limits
    im=ax.imshow(m,aspect='auto',cmap=cmap,vmin=lo,vmax=hi,interpolation='none')
    for k in ax.spines:ax.spines[k].set_visible(False)
    ax.set_xticks(range(len(xticks)));ax.set_xticklabels(xticks)
    ax.set_yticks(range(len(yticks)));ax.set_yticklabels(yticks)
    ax.tick_params(axis='both',length=0,pad=6)
    for i in np.arange(.5,len(xticks)-.5):ax.axvline(i,color='white',lw=1)
    for i in np.arange(.5,len(yticks)-.5):ax.axhline(i,color='white',lw=1)
    for (i,j),v in np.ndenumerate(m):
        rgb=im.to_rgba(v)[:3]
        c='white' if np.dot(rgb,[.2126,.7152,.0722])<.56 else INK
        label=('—' if np.isnan(v) else (fmt(v,i,j) if callable(fmt) else fmt.format(v)))
        ax.text(j,i,label,ha='center',va='center',color=c,fontsize=size)
    return im
def save(name):
    fun,desc=gallery[name]
    inputs.clear()
    fig=fun()
    outputs={}
    for ext in ('png','svg'):
        file=OUT/(name+'.'+ext);buf=io.BytesIO()
        fig.savefig(buf,format=ext,dpi=280 if ext=='png' else 175,bbox_inches='tight',pad_inches=.12)
        data=buf.getvalue()
        if ext=='svg':
            assert b'<text' in data
            data=data.replace(b'Noto Sans CJK JP',b'Noto Sans CJK SC, Noto Sans CJK JP')
        atomic(file,data);outputs[str(file)]=sha(data)
    plt.close(fig)
    meta=dict(desc=desc,name=name,script=fun.__module__+'.'+fun.__name__,inputs={str(k):digest(k) for k in sorted(inputs)},
              outputs=outputs)
    assert meta['inputs'],name
    dump(OUT/'sources'/(name+'.json'),meta)
    print('PASS',name,desc,len(inputs),'source(s)',flush=True)

