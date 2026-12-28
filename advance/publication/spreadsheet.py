#!/usr/bin/python3
"""Build a local Excel-compatible workbook with cell formulas, filters and native charts.
Uses only Python's standard library. No raw measurement is changed by this export.
"""
import argparse,csv,io,json,math,re,os,zipfile
from pathlib import Path
from xml.sax.saxutils import escape,quoteattr
from collections import namedtuple
from common import atomic as write_atomic,encode,digest
ROOT=Path(__file__).resolve().parents[1]
OUT=Path('docs/实验数据与可编辑图表.xlsx')
HEAD='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
S='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
Z='http://schemas.openxmlformats.org/package/2006/relationships'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
C='http://schemas.openxmlformats.org/drawingml/2006/chart'
D='http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing'
F=namedtuple('F','formula value')
SOURCE={}
def col(n):
    s=''
    while n>0:n,v=divmod(n-1,26);s=chr(65+v)+s
    return s
def raw(name):
    path=Path('analysis',name+'.csv')
    SOURCE[str(path)]=digest(path)
    with path.open(newline='') as stream:return list(csv.DictReader(stream))
def rel(rows):
    return HEAD+f'<Relationships xmlns="{Z}">'+''.join(f'<Relationship Id="rId{i}" Type="{R}/{kind}" Target="{path}"/>' for i,(kind,path) in enumerate(rows,1))+'</Relationships>'
def styles():
    fonts=[]
    for color,size,bold in [('19374D',10,0),('FFFFFF',15,1),('38556B',10,0),('FFFFFF',10,1),('006F69',10,1),('2257A1',10,0)]:
        fonts.append('<font>'+('<b/>' if bold else '')+f'<sz val="{size}"/><color rgb="FF{color}"/><name val="Noto Sans CJK SC"/></font>')
    colors=['none','gray125','163951','E9F0F5','006F69','F3F7F9','FFFFFF','E3F3ED','EAF2FF']
    fills=[f'<fill><patternFill patternType="{x}"/></fill>' if i<2 else f'<fill><patternFill patternType="solid"><fgColor rgb="FF{x}"/><bgColor indexed="64"/></patternFill></fill>' for i,x in enumerate(colors)]
    xfs=[]
    def xf(font,fill,fmt=0,align='left',wrap=0):
        xfs.append(f'<xf numFmtId="{fmt}" fontId="{font}" fillId="{fill}" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyAlignment="1"><alignment horizontal="{align}" vertical="center" wrapText="{wrap}" indent="0"/></xf>')
    xf(0,0);xf(1,2);xf(2,3);xf(3,4,0,'center',1)
    for fill in (5,6):
        for fmt in [0,1,2,10,164,165,166]:
            xf(0,fill,fmt,'left' if fmt==0 else 'right')
    xf(4,7);xf(5,8,2,'right');xf(5,8);xf(2,6,0,'left',1)
    return HEAD+f'<styleSheet xmlns="{S}"><numFmts count="3"><numFmt numFmtId="164" formatCode="0.000"/><numFmt numFmtId="165" formatCode="0.00000"/><numFmt numFmtId="166" formatCode="+0.00;-0.00;0.00"/></numFmts><fonts count="{len(fonts)}">'+''.join(fonts)+f'</fonts><fills count="{len(fills)}">'+''.join(fills)+'</fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'+f'<cellXfs count="{len(xfs)}">'+''.join(xfs)+'</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'
def cell(addr,v,style):
    if isinstance(v,F):
        assert math.isfinite(v.value)
        return f'<c r="{addr}" s="19"><f>{escape(v.formula)}</f><v>{v.value}</v></c>'
    if isinstance(v,(float,int)):
        assert math.isfinite(v)
        return f'<c r="{addr}" s="{style}"><v>{v}</v></c>'
    if v is None or v=='':return f'<c r="{addr}" s="{style}"/>'
    return f'<c r="{addr}" t="inlineStr" s="{style}"><is><t xml:space="preserve">{escape(str(v))}</t></is></c>'
def value(v,kind):
    if v is None or v=='' or isinstance(v,F) or kind=='t':return v
    if kind=='i':
        assert float(v).is_integer(),v
        return int(float(v))
    return float(v)
def fields(spec):
    return [tuple(t.split('|')) for t in spec.strip().splitlines()]
def add(name,title,note,schema,data,freeze=1,charts=(),links=()):
    columns=fields(schema) if isinstance(schema,str) else schema
    rows=[[value(row[key],kind) for key,head,kind,w in columns] for row in data]
    assert rows and len(name)<32
    return dict(name=name,title=title,note=note,columns=columns,rows=rows,freeze=freeze,charts=charts,links=links)
def sheet(s):
    name=s['name'];header=s['columns'];intro=name=='使用说明';f=s['freeze'];n=len(header);end=len(s['rows'])+3
    span=col(n) if intro else col(min(n,10))
    x=[HEAD+f'<worksheet xmlns="{S}" xmlns:r="{R}"><sheetPr><tabColor rgb="FF007B79"/><pageSetUpPr fitToPage="1"/></sheetPr>',
      f'<dimension ref="A1:{col(n)}{end}"/><sheetViews><sheetView workbookViewId="0" showGridLines="0" zoomScale="85"><pane xSplit="{f}" ySplit="3" topLeftCell="{col(f+1)}4" activePane="bottomRight" state="frozen"/></sheetView></sheetViews>',
      '<sheetFormatPr defaultRowHeight="20"/><cols>']
    for i,(k,h,t,w) in enumerate(header,1):x.append(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>')
    x.append('</cols><sheetData>')
    for i,k in enumerate(['title','note'],1):x.append(f'<row r="{i}" ht="{35 if i==1 else 27}" customHeight="1">'+cell('A'+str(i),s[k],i)+'</row>')
    x.append('<row r="3" ht="34" customHeight="1">' + ''.join(cell(col(i)+'3',h,3) for i,(_,h,_,_) in enumerate(header,1))+'</row>')
    for r,row in enumerate(s['rows'],4):
        vals=[]
        for j,(v,(k,h,t,w)) in enumerate(zip(row,header),1):
            style=4+7*(r%2)+'tidpfgs'.index(t)
            if intro:style=20 if j==1 else 21
            elif j<=f and str(v) in ['P0','R2','R4','Cover','Sight','FixedR2']:style=18
            vals.append(cell(col(j)+str(r),v,style))
        extra=' ht="37" customHeight="1"' if intro else ''
        x.append(f'<row r="{r}"{extra}>'+''.join(vals)+'</row>')
    x.append('</sheetData>')
    if not intro:x.append(f'<autoFilter ref="A3:{col(n)}{end}"/>')
    x.append(f'<mergeCells count="2"><mergeCell ref="A1:{span}1"/><mergeCell ref="A2:{span}2"/></mergeCells>')
    if s['links']:
        x.append('<hyperlinks>'+''.join(f'<hyperlink ref="A{j}" location="&apos;{escape(target)}&apos;!A1" display="{escape(target)}"/>' for j,target in enumerate(s['links'],4))+'</hyperlinks>')
    x.append('<pageMargins left="0.3" right="0.3" top="0.5" bottom="0.5" header="0.2" footer="0.2"/><pageSetup paperSize="9" orientation="landscape" fitToWidth="1" fitToHeight="0"/>')
    if s['charts']:x.append('<drawing r:id="rId1"/>')
    return ''.join(x)+'</worksheet>'
def chart(s,spec):
    key,label,color=spec;name=s['name'];rows=s['rows'];n=len(rows)
    idx=[r[0] for r in s['columns']].index(key);letter=col(idx+1)
    def ref(letter):return escape("'%s'!$%s$4:$%s$%d"%(name,letter,letter,n+3))
    cats=''.join(f'<c:pt idx="{i}"><c:v>{escape(str(row[0]))}</c:v></c:pt>' for i,row in enumerate(rows))
    numbers=[r[idx].value if isinstance(r[idx],F) else r[idx] for r in rows]
    assert all(isinstance(x,(float,int)) and x>=0 for x in numbers)
    vals=''.join(f'<c:pt idx="{i}"><c:v>{n}</c:v></c:pt>' for i,n in enumerate(numbers))
    tick='0.00' if max(numbers)<2 else ('0.0' if max(numbers)<10 else '0')
    return HEAD+f'''<c:chartSpace xmlns:c="{C}" xmlns:a="{A}" xmlns:r="{R}"><c:lang val="zh-CN"/>
<c:chart><c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="zh-CN" sz="1350" b="1"><a:solidFill><a:srgbClr val="163951"/></a:solidFill></a:rPr><a:t>{escape(label)}</a:t></a:r></a:p></c:rich></c:tx><c:overlay val="0"/></c:title>
<c:autoTitleDeleted val="0"/><c:plotArea><c:layout/><c:barChart><c:barDir val="bar"/><c:grouping val="clustered"/>
<c:ser><c:idx val="0"/><c:order val="0"/><c:tx><c:v>{escape(label)}</c:v></c:tx>
<c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr>
<c:cat><c:strRef><c:f>{ref('A')}</c:f><c:strCache><c:ptCount val="{n}"/>{cats}</c:strCache></c:strRef></c:cat>
<c:val><c:numRef><c:f>{ref(letter)}</c:f><c:numCache><c:formatCode>0.00</c:formatCode><c:ptCount val="{n}"/>{vals}</c:numCache></c:numRef></c:val></c:ser>
<c:gapWidth val="55"/><c:axId val="113"/><c:axId val="114"/></c:barChart>
<c:catAx><c:axId val="113"/><c:scaling><c:orientation val="maxMin"/></c:scaling><c:delete val="0"/><c:axPos val="l"/><c:majorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:crossAx val="114"/><c:crosses val="autoZero"/><c:tickLblSkip val="1"/></c:catAx>
<c:valAx><c:axId val="114"/><c:scaling><c:orientation val="minMax"/><c:min val="0"/></c:scaling><c:delete val="0"/><c:axPos val="b"/><c:majorGridlines><c:spPr><a:ln><a:solidFill><a:srgbClr val="DEE6EB"/></a:solidFill></a:ln></c:spPr></c:majorGridlines><c:numFmt formatCode="{tick}" sourceLinked="0"/><c:majorTickMark val="none"/><c:tickLblPos val="low"/><c:crossAx val="113"/><c:crosses val="max"/><c:crossBetween val="between"/></c:valAx>
</c:plotArea><c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart><c:spPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></c:spPr></c:chartSpace>'''
def drawing(s):
    top=len(s['rows'])+5;r=[]
    for i,(_,label,color) in enumerate(s['charts']):
        r.append(f'''<xdr:twoCellAnchor editAs="oneCell">
<xdr:from><xdr:col>{i*6}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{top}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>
<xdr:to><xdr:col>{(i+1)*6}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{top+max(21,len(s["rows"])+6)}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>
<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="{20+i}" name="{escape(label)}"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr><xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm>
<a:graphic><a:graphicData uri="{C}"><c:chart xmlns:c="{C}" xmlns:r="{R}" r:id="rId{i+1}"/></a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor>''')
    return HEAD+f'<xdr:wsDr xmlns:xdr="{D}" xmlns:a="{A}">'+''.join(r)+'</xdr:wsDr>'
def save(sheets,path,verify=True):
    files={'_rels/.rels':rel([('officeDocument','xl/workbook.xml')]),'xl/styles.xml':styles()}
    base='application/vnd.openxmlformats-officedocument.'
    types={'/xl/workbook.xml':base+'spreadsheetml.sheet.main+xml','/xl/styles.xml':base+'spreadsheetml.styles+xml'}
    names=''.join(f'<sheet name={quoteattr(s["name"])} sheetId="{i}" r:id="rId{i}"/>' for i,s in enumerate(sheets,1))
    files['xl/workbook.xml']=HEAD+f'<workbook xmlns="{S}" xmlns:r="{R}"><bookViews><workbookView activeTab="0"/></bookViews><sheets>'+names+'</sheets><calcPr calcId="124519" fullCalcOnLoad="1"/></workbook>'
    files['xl/_rels/workbook.xml.rels']=rel([('worksheet','worksheets/sheet%d.xml'%i) for i in range(1,len(sheets)+1)]+[('styles','styles.xml')])
    chart_count=0
    for i,s in enumerate(sheets,1):
        stem=f'xl/worksheets/sheet{i}.xml'
        files[stem]=sheet(s);types['/'+stem]=base+'spreadsheetml.worksheet+xml'
        if s['charts']:
            dr=f'xl/drawings/drawing{i}.xml'
            files[dr]=drawing(s);types['/'+dr]=base+'drawing+xml'
            files[f'xl/worksheets/_rels/sheet{i}.xml.rels']=rel([('drawing',f'../drawings/drawing{i}.xml')])
            refs=[]
            for spec in s['charts']:
                chart_count+=1;cname=f'xl/charts/chart{chart_count}.xml'
                files[cname]=chart(s,spec);types['/'+cname]=base+'drawingml.chart+xml'
                refs.append(('chart',f'../charts/chart{chart_count}.xml'))
            files[f'xl/drawings/_rels/drawing{i}.xml.rels']=rel(refs)
    files['[Content_Types].xml']=HEAD+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'+''.join(f'<Override PartName="{p}" ContentType="{ty}"/>' for p,ty in sorted(types.items()))+'</Types>'
    mem=io.BytesIO()
    with zipfile.ZipFile(mem,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for p,xml in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(p,(2026,12,27,0,0,0)),xml,compress_type=zipfile.ZIP_DEFLATED,compresslevel=4)
    write_atomic(path,mem.getvalue());print('saved',path,len(sheets),'tabs',chart_count,'native charts',path.stat().st_size,'bytes',flush=True)
    if verify:check(sheets,path,chart_count)
def check(sheets,path,chart_count):
    import xml.etree.ElementTree as tree
    cells=formula_count=seen_charts=0
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        for filename in z.namelist():
            if not filename.startswith('xl/worksheets/sheet'):
                root=tree.fromstring(z.read(filename))
                if filename.startswith('xl/charts/'):
                    assert len(root.findall('.//{'+C+'}f'))==2
                    seen_charts+=1
        for i,s in enumerate(sheets,1):
            xml=z.read(f'xl/worksheets/sheet{i}.xml')
            root=tree.fromstring(xml);rows=root.findall('.//{'+S+'}row')
            assert len(rows)==len(s['rows'])+3
            for j,(row,expected) in enumerate(zip(rows[3:],s['rows']),4):
                assert len(row)==len(expected)
                for k,(c,v) in enumerate(zip(row,expected),1):
                    assert c.get('r')==col(k)+str(j)
                    if isinstance(v,F):
                        assert c.findtext('{'+S+'}f')==v.formula;v=v.value;formula_count+=1
                    if isinstance(v,(float,int)):
                        assert abs(float(c.findtext('{'+S+'}v'))-v)<1e-10
                    elif v not in (None,''):
                        assert c.findtext('.//{'+S+'}t')==str(v)
                    else:assert len(c)==0
                    cells+=1
            del root,rows
    assert seen_charts==chart_count
    print('PASS workbook',cells,'values',formula_count,'cell formulas',seen_charts,'native charts',flush=True)
    return cells,formula_count
