#!/usr/bin/python3
"""Turn the Chinese chapter Markdown into editable Word paragraphs, equations and tables.
Supported commands correspond to the displayed formulas in this chapter. No cloud service.
"""
import re,os,sys,io,json,shutil,subprocess,zipfile,tempfile,datetime
from pathlib import Path
from xml.sax.saxutils import escape,quoteattr
from xml.etree import ElementTree as ET
from PIL import Image
from common import atomic as write_atomic
HEAD='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
M='http://schemas.openxmlformats.org/officeDocument/2006/math'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
NS='xmlns:w="'+W+'" xmlns:m="'+M+'" xmlns:r="'+R+'" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
FONT='Noto Serif CJK SC'
BOLD='Noto Sans CJK SC'
LATIN='Liberation Serif'
BLUE='19374D'
WIDTH=9040
def fonts(latin=LATIN,east=FONT):
    return f'<w:rFonts w:ascii="{latin}" w:hAnsi="{latin}" w:eastAsia="{east}" w:cs="{latin}"/>'
def run(s,bold=False,small=None,color=None,mono=False):
    if not s:return ''
    fmt=('<w:b/>' if bold else '')+('<w:sz w:val="%d"/>'%small if small else '')+('<w:color w:val="'+color+'"/>' if color else '')
    if mono:fmt=fonts('Liberation Mono',BOLD)+fmt
    return '<w:r><w:rPr>'+fmt+'</w:rPr><w:t xml:space="preserve">'+escape(s)+'</w:t></w:r>'
def text(s):
    s=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',s)
    parts=re.split(r'(\*\*[^*]+\*\*|\x60[^\x60]+\x60|\$[^$]+\$)',s)
    v=[]
    for part in parts:
        if not part:continue
        if part.startswith('**'):v.append(run(part[2:-2],True))
        elif part[0]==chr(96):v.append(run(part[1:-1],small=17,mono=True))
        elif part.startswith('$'):v.append(omml(part[1:-1]))
        else:v.append(run(part))
    return ''.join(v)
SYM={'alpha':'α','beta':'β','gamma':'γ','delta':'δ','Delta':'Δ','lambda':'λ','epsilon':'ε','varepsilon':'ε',
     'theta':'θ','pi':'π','sigma':'σ','rho':'ρ','tau':'τ','eta':'η','xi':'ξ','phi':'φ','mu':'μ','nu':'ν',
     'cdot':'·','times':'×','pm':'±','le':'≤','ge':'≥','leq':'≤','geq':'≥','neq':'≠','in':'∈','cap':'∩','cup':'∪',
     'setminus':'∖','emptyset':'∅','ldots':'…','dagger':'†','circ':'°','to':'→','mapsto':'↦','mid':'|',
     'infty':'∞','prime':'′','Vert':'‖','|':'‖','{':'{','}':'}',';':' ',' ':' ', ',':' ','!':'','quad':'   ','qquad':'      ',
     'sum':'∑','prod':'∏','top':'T','vee':'∨','sim':'∼','approx':'≈','log':'log','ln':'ln','exp':'exp','cos':'cos',
     'sin':'sin','min':'min','max':'max','arg':'arg','arccos':'arccos','left':'','right':'','big':'','Big':'',
     'arcsin':'arcsin','tan':'tan','zeta':'ζ','Pi':'Π','Lambda':'Λ','Omega':'Ω','Sigma':'Σ','Psi':'Ψ','omega':'ω',
     'ell':'ℓ','kappa':'κ','perp':'⊥','partial':'∂','subseteq':'⊆','subset':'⊂','forall':'∀','exists':'∃',
     'simeq':'≃','rightarrow':'→','Rightarrow':'⇒','ldotp':'·','leqslant':'≤','geqslant':'≥','sim':'∼','pm':'±','%':'%',
     'ne':'≠','lt':'<','gt':'>','langle':'〈','rangle':'〉','propto':'∝'}
SYM.update({'lfloor':'⌊','rfloor':'⌋','lceil':'⌈','rceil':'⌉','quad':'\u2003','qquad':'\u2003\u2003',';':'\u2005',',':'\u2009',
            'nabla':'∇','prec':'≺','succeq':'⪰','preceq':'⪯','succ':'≻','varphi':'φ',
            'll':'≪','gg':'≫','dots':'…','ast':'∗','oplus':'⊕','int':'∫'})
def mr(t,plain=False):
    if not t:return ''
    return '<m:r>'+('<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else '')+'<m:t xml:space="preserve">'+escape(t)+'</m:t></m:r>'
class Formula:
    def __init__(self,s):
        self.tokens=re.findall(r'\\(?:[A-Za-z]+|.)|[0-9]+(?:\.[0-9]+)?|[^\s]',s)
        self.i=0
    def at(self):return self.tokens[self.i] if self.i<len(self.tokens) else None
    def advance(self):
        t=self.tokens[self.i];self.i+=1;return t
    def arg(self):
        t=self.advance()
        if t in ('(','[','|',r'\|',r'\{'):
            end={'(':')','[':']',r'\{':r'\}'}.get(t,t)
            inner=self.read(end)
            assert self.advance()==end
            fmt=lambda v:SYM.get(v[1:],v) if v.startswith('\\') else v
            return '<m:d><m:dPr><m:begChr m:val="'+fmt(t)+'"/><m:endChr m:val="'+fmt(end)+'"/></m:dPr><m:e>'+inner+'</m:e></m:d>'
        if t=='{':
            res=self.read();assert self.advance()=='}'
            return res
        if t.startswith('\\'):
            k=t[1:]
            if k in ('frac','tfrac','dfrac'):return '<m:f><m:num>'+self.arg()+'</m:num><m:den>'+self.arg()+'</m:den></m:f>'
            if k in ('bar','hat','tilde'):
                ch={'bar':'̅','hat':'̂','tilde':'̃'}[k]
                return '<m:acc><m:accPr><m:chr m:val="'+ch+'"/></m:accPr><m:e>'+self.arg()+'</m:e></m:acc>'
            if k=='sqrt':return '<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e>'+self.arg()+'</m:e></m:rad>'
            if k in ('text','operatorname','mathrm','mathcal','mathbf','mathbb','mathsf'):
                assert self.advance()=='{';parts=[]
                while self.at()!='}':parts.append(self.advance())
                self.advance()
                v=''.join(parts)
                if k=='mathbb':v={'R':'ℝ','P':'ℙ','Z':'ℤ','E':'𝔼'}.get(v,v)
                if k=='mathcal':v={'P':'𝒫','R':'ℛ','U':'𝒰','C':'𝒞','K':'𝒦','N':'𝒩','W':'𝒲','A':'𝒜','M':'ℳ','F':'ℱ'}.get(v,v)
                return mr(v,True)
            if k not in SYM:raise ValueError('unknown math command '+k)
            return mr(SYM[k],True)
        return mr('−' if t=='-' else ('′' if t=="'" else t))
    def read(self,stop='}'):
        res=[]
        while self.at() not in (None,stop):
            base=self.arg();ops={}
            while self.at() in ('^','_'):
                op=self.advance()
                assert op not in ops
                ops[op]=self.arg()
            if ops:
                typ='sSubSup' if len(ops)==2 else 'sSub' if '_' in ops else 'sSup'
                base='<m:'+typ+'><m:e>'+base+'</m:e>'+('' if '_' not in ops else '<m:sub>'+ops['_']+'</m:sub>')+(
                   '' if '^' not in ops else '<m:sup>'+ops['^']+'</m:sup>')+'</m:'+typ+'>'
            res.append(base)
        return ''.join(res)
def omml(s):
    # This small TeX subset tokenizes digit runs as one number. Require
    # braces around adjacent numerator and denominator digits.
    assert not re.search(r'\\[dt]?frac\s*\d\d',s),s
    f=Formula(s)
    try:v=f.read()
    except Exception as e:raise ValueError('In equation '+s) from e
    assert f.at() is None
    return '<m:oMath>'+v+'</m:oMath>'
def p(style,inner,br=False,more=''):
    return '<w:p><w:pPr><w:pStyle w:val="'+style+'"/>'+('<w:pageBreakBefore/>' if br else '')+more+'</w:pPr>'+inner+'</w:p>'
def styles():
    x=HEAD+'<w:styles '+NS+'><w:docDefaults><w:rPrDefault><w:rPr>'+fonts()+'<w:sz w:val="22"/><w:lang w:val="en-US" w:eastAsia="zh-CN"/></w:rPr></w:rPrDefault></w:docDefaults>'
    def style(ident,name,size,justify='both',first=0,bold=False,b=0,a=0,line=380,keep=False,face=FONT,color='121A21',outline=None,rule='atLeast'):
        prem='<w:style w:type="paragraph" '+('w:default="1" ' if ident=='Normal' else '')+'w:styleId="'+ident+'"><w:name w:val="'+name+'"/>'
        prop=('<w:keepNext/>' if keep else '')+'<w:widowControl/><w:snapToGrid w:val="0"/>'+(
            f'<w:spacing w:before="{b}" w:after="{a}" w:line="{line}" w:lineRule="{rule}"/><w:ind w:firstLine="{first}"/><w:jc w:val="{justify}"/>')
        if outline is not None:prop+=f'<w:outlineLvl w:val="{outline}"/>'
        fmt=fonts('Liberation Sans' if face==BOLD else LATIN,face)+('<w:b/>' if bold else '')+f'<w:color w:val="{color}"/><w:sz w:val="{size}"/>'
        return prem+'<w:qFormat/><w:pPr>'+prop+'</w:pPr><w:rPr>'+fmt+'</w:rPr></w:style>'
    x+=style('Normal','Normal',22,line=380)
    x+=style('Body','Thesis body',24,first=480,a=92,line=454)
    x+=style('Heading1','heading 1',35,'center',bold=True,a=310,line=540,keep=True,face=BOLD,outline=0,color=BLUE)
    x+=style('Heading2','heading 2',28,'left',bold=True,b=150,a=160,line=465,keep=True,face=BOLD,outline=1,color=BLUE)
    x+=style('Heading3','heading 3',24,'left',bold=True,b=128,a=86,line=380,keep=True,face=BOLD,outline=2,color=BLUE)
    x+=style('TableHead','Table heading',19,'center',bold=True,b=106,a=70,line=310,keep=True)
    x+=style('Cell','Table value',19,'center',line=287)
    x+=style('Col','Column name',19,'center',bold=True,line=300)
    x+=style('Fig','Figure',20,'center',b=108,a=40,line=252,keep=True)
    x+=style('Caption','Figure caption',19,'center',bold=True,a=100,line=305)
    x+=style('Equation','Equation',23,'center',b=110,a=145,line=370)
    x+=style('Source','Data source',17,'left',a=84,b=42,line=270,face=BOLD,color='456171')
    x+=style('Note','Table note',19,'left',a=80,b=38,line=305)
    x+=style('Code','Algorithm',19,'left',line=292,face=BOLD,color=BLUE)
    x+=style('Citation','Reference',19,'left',a=36,line=298)
    x+=style('Hdr','Header text',17,'center',line=290,face=BOLD,color='40596A')
    return x+'</w:styles>'
def rule(w):
    return '<w:'+w+' w:val="single" w:sz="10" w:color="253947"/>'
def table_xml(lines,widths=None):
    data=[[u.strip() for u in row.strip('|').split('|')] for row in lines if not re.match(r'^\|[ :\-|]+\|$',row)]
    n=len(data[0]);assert all(len(row)==n for row in data),data
    weights=widths or [1]*n;assert len(weights)==n,(data[0],weights)
    grid=[round(WIDTH*a/sum(weights)) for a in weights]
    v='<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:jc w:val="center"/>'%WIDTH
    v+='<w:tblBorders>'+rule('top')+rule('bottom')+'</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar>'
    for k in ['top','left','bottom','right']:v+='<w:'+k+' w:w="43" w:type="dxa"/>'
    v+='</w:tblCellMar></w:tblPr><w:tblGrid>'+''.join('<w:gridCol w:w="%d"/>'%z for z in grid)+'</w:tblGrid>'
    for i,row in enumerate(data):
        v+='<w:tr><w:trPr><w:cantSplit/>'+('<w:tblHeader/>' if i==0 else '')+'</w:trPr>'
        for sz,val in zip(grid,row):
            v+='<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>'%sz
            if i==0:v+='<w:tcBorders><w:bottom w:val="single" w:sz="5" w:color="42596D"/></w:tcBorders>'
            v+='<w:vAlign w:val="center"/></w:tcPr>'+p('Col' if i==0 else 'Cell',text(val))+'</w:tc>'
        v+='</w:tr>'
    return v+'</w:tbl>'
def picture(im,idx,wid):
    w,h=Image.open(str(im)).size
    cx=round(635*WIDTH*wid);cy=round(cx*h/w)
    return f'''<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>
<wp:docPr id="{idx}" name="{im.name}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>
<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>
<pic:nvPicPr><pic:cNvPr id="{idx}" name="{im.name}"/><pic:cNvPicPr/></pic:nvPicPr>
<pic:blipFill><a:blip r:embed="rId{idx}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>
</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'''
def relationship(entries):
    return HEAD+'<Relationships xmlns="'+REL+'">'+''.join(f'<Relationship Id="rId{i}" Type="{R}/{t}" Target="{dest}"/>' for i,t,dest in entries)+'</Relationships>'

def format_md(md):
    lines=md.read_text().splitlines()
    v=[];rels=[(1,'styles','styles.xml'),(2,'header','header1.xml'),(3,'footer','footer1.xml'),(4,'settings','settings.xml')]
    images={};br=False;picwidth=1.;widths=None;code=False;n=0;pages=1
    while n<len(lines):
        s=lines[n].strip();n+=1
        if not s:continue
        if s.startswith('~~~'):code=not code;continue
        if code:v.append(p('Code',run(lines[n-1]),br));br=False;continue
        if s=='<!-- page -->':br=True;pages+=1;continue
        if s.startswith('<!-- widths '):widths=[float(i) for i in s.split()[2:-1]];continue
        if s.startswith('<!-- scale '):picwidth=float(s.split()[2]);continue
        if s.startswith('<!-- '):continue
        if s.startswith('|'):
            last=n-1
            while n<len(lines) and lines[n].startswith('|'):n+=1
            v.append(table_xml(lines[last:n],widths));widths=None;continue
        if s.startswith('!['):
            cap,src=re.fullmatch(r'!\[([^\]]+)\]\(([^)]+)\)',s).groups()
            im=md.parent/src;key='media/'+im.name
            rels.append((len(rels)+1,'image',key));images['word/'+key]=im.read_bytes()
            v.append(p('Fig',picture(im,len(rels),picwidth),br));v.append(p('Caption',text(cap)));picwidth=1.
        elif s.startswith('$$'):
            assert s.endswith('$$') and len(s)>4,s
            expr=s[2:-2].strip()
            m=re.search(r'\\tag\{(.*?)\}',expr)
            if m:
                block='<w:r><w:tab/></w:r>'+omml(expr[:m.start()])+'<w:r><w:tab/></w:r>'+run('（'+m.group(1)+'）',small=20)
                more='<w:tabs><w:tab w:val="center" w:pos="4520"/><w:tab w:val="right" w:pos="9040"/></w:tabs><w:jc w:val="left"/>'
            else:block=omml(expr);more=''
            v.append(p('Equation',block,br,more))
        else:
            style='Body'
            if s.startswith('#'):
                u,s=s.split(' ',1);style='Heading'+str(len(u))
            elif re.match(r'^\*\*表\s*\d',s):style='TableHead'
            elif s.startswith('数据依据') or s.startswith('复核依据'):style='Source'
            elif s.startswith('注　'):style='Note'
            elif re.match(r'^\[\d+\]',s):style='Citation'
            v.append(p(style,text(s),br))
        br=False
    assert not code and not br
    print('planned pages',pages,'tables',sum(x.startswith('<w:tbl>') for x in v),'figures',len(images))
    return ''.join(v),rels,images
def docx(md):
    inner,rels,images=format_md(md)
    section='''<w:sectPr><w:headerReference w:type="default" r:id="rId2"/><w:footerReference w:type="default" r:id="rId3"/>
<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1370" w:right="1306" w:bottom="1350" w:left="1560" w:header="710" w:footer="720" w:gutter="0"/>
<w:cols w:space="720"/><w:docGrid w:linePitch="360"/></w:sectPr>'''
    main=HEAD+'<w:document '+NS+'><w:body>'+inner+section+'</w:body></w:document>'
    settings=HEAD+'<w:settings '+NS+'><w:zoom w:percent="100"/><w:defaultTabStop w:val="420"/><w:characterSpacingControl w:val="doNotCompress"/><m:mathPr><m:mathFont m:val="Cambria Math"/></m:mathPr></w:settings>'
    hdr=p('Hdr',run('基于末端视觉的蛇形机械臂运动规划与控制方法研究'),'',
          '<w:pBdr><w:bottom w:val="single" w:sz="5" w:space="6" w:color="869EAA"/></w:pBdr>')
    header=HEAD+'<w:hdr '+NS+'>'+hdr+'</w:hdr>'
    field='<w:fldSimple w:instr=" PAGE ">'+run('1')+'</w:fldSimple>'
    footer=HEAD+'<w:ftr '+NS+'>'+p('Hdr',run('—  ')+field+run('  —'))+'</w:ftr>'
    types=HEAD+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>'
    for f,t in [('document','document.main'),('styles','styles'),('header1','header'),('footer1','footer'),('settings','settings')]:
        types+=f'<Override PartName="/word/{f}.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{t}+xml"/>'
    types+='</Types>'
    contents={'[Content_Types].xml':types,'_rels/.rels':relationship([(1,'officeDocument','word/document.xml')]),
              'word/document.xml':main,'word/styles.xml':styles(),'word/_rels/document.xml.rels':relationship(rels),
              'word/header1.xml':header,'word/footer1.xml':footer,'word/settings.xml':settings}
    for z in contents.values():ET.fromstring(z)
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w') as f:
        for name,data in {**contents,**images}.items():
            f.writestr(zipfile.ZipInfo(name,date_time=(2026,12,27,0,0,0)),data,compress_type=zipfile.ZIP_DEFLATED)
    path=md.with_suffix('.docx');write_atomic(path,output.getvalue())
    print(path,'paragraphs',main.count('<w:p>'),'equations and symbols',main.count('<m:oMath>'),flush=True)
    return path
def pdf(path):
    with tempfile.TemporaryDirectory(prefix='nbv-lo-') as tmp:
        env=dict(os.environ,HOME=tmp,SAL_USE_VCLPLUGIN='svp',XDG_CACHE_HOME=tmp,XDG_RUNTIME_DIR=tmp,GSETTINGS_BACKEND='memory')
        file=Path(tmp)/(path.stem+'.pdf')
        if Path('/usr/lib/libreoffice/program/libmergedlo.so').exists():
            subprocess.run([sys.executable,str(Path(__file__).with_name('liboffice_pdf.py')),str(path),
                str(file),str(Path(tmp)/'profile')],check=True,timeout=660,env=env)
        else:
            subprocess.run(['soffice','-env:UserInstallation='+(Path(tmp)/'profile').as_uri(),'--headless',
                  '--convert-to','pdf:writer_pdf_Export','--outdir',tmp,str(path.resolve())],check=True,timeout=660,env=env)
        assert file.exists()
        scan=subprocess.check_output(['pdftotext','-layout',str(file),'-']).decode()
        print('physical pages',scan.count('\f'))
        for i,page in enumerate(scan.split('\f')):
            lines=[v.strip() for v in page.splitlines() if v.strip()]
            if not lines:continue
            print(i+1,len(lines),len(page),lines[min(1,len(lines)-1)][:48],'...',lines[-2][:28] if len(lines)>1 else '')
            for s in lines:
                if re.search('[¿�□]',s):print('REVIEW RENDERED GLYPHS',i+1,s,flush=True)
        if 'docs' in path.parts:
            assert not re.search('[¿�□]',scan),'unexpected glyph or equation conversion error'
            planned=path.with_suffix('.sources.json')
            if planned.exists():assert scan.count('\f')==json.loads(planned.read_text())['pages'],'pagination drift'
        write_atomic(path.with_suffix('.pdf'),file.read_bytes())
if __name__=='__main__':
    md=Path(sys.argv[1]) if len(sys.argv)>1 else Path('docs/仿真实验与结果分析.md')
    pdf(docx(md))
