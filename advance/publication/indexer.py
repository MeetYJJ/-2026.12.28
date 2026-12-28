#!/usr/bin/python3
"""Offline, paginated HTML reader and traceable, flat data register."""
from compose import TITLE,root,read,digest,atomic,source,DIR
from pathlib import Path
from html import escape as E
from xml.etree import ElementTree as ET
import json,os,sys,re,csv,io,subprocess
import typeset
from common import encode,dump

INDEX='图表与数据索引'
BRIEF='论文实验章节_精简'
LABEL={'tab':'表','fig':'图','eq':'式'}
OMML='{http://schemas.openxmlformats.org/officeDocument/2006/math}'
def math(s):
    """Use same tokens as the editable Word equations."""
    def walk(part):
        kind=part.tag[len(OMML):]
        value=lambda p: E(part.find('/'.join(OMML+c for c in p.split('/'))).attrib[OMML+'val'])
        group=lambda:'<mrow>'+''.join(walk(each) for each in part)+'</mrow>'
        if kind=='r':
            txt=part.find(OMML+'t').text
            mode='mn' if re.fullmatch(r'\d+(\.\d+)?',txt) else ('mi' if txt[0].isalpha() else 'mo')
            if not txt.strip():
                return '<mspace width="'+str(max(.14,.6*txt.count('\u2003'))) +'em"></mspace>'
            par=' mathvariant="normal"' if mode=='mi' and part.find(OMML+'rPr') is not None and txt.isascii() else ''
            return '<'+mode+par+'>'+E(txt)+'</'+mode+'>'
        if kind=='d':
            return '<mrow><mo stretchy="true">'+value('dPr/begChr')+'</mo>'+walk(part[1])+'<mo stretchy="true">'+value('dPr/endChr')+'</mo></mrow>'
        if kind=='rad':return '<msqrt>'+walk(part[-1])+'</msqrt>'
        if kind=='acc':
            cc={'̅':'¯','̂':'^','̃':'~'}[value('accPr/chr')]
            return '<mover accent="true">'+walk(part[1])+'<mo stretchy="true">'+cc+'</mo></mover>'
        if kind in ('f','sSup','sSub','sSubSup'):
            k={'f':'mfrac','sSup':'msup','sSub':'msub','sSubSup':'msubsup'}[kind]
            return '<'+k+'>'+''.join(walk(c) for c in part)+'</'+k+'>'
        assert kind in ('oMath','e','sub','sup','den','num'),kind
        return group()
    z=typeset.omml(s).replace('<m:oMath>','<m:oMath xmlns:m="'+OMML[1:-1]+'">')
    return '<math xmlns="http://www.w3.org/1998/Math/MathML" title="'+E(s)+'">'+walk(ET.fromstring(z))+'</math>'

def link(path,caption='',title=''):
    assert not re.match(r'^(?:https?:|javascript:)',str(path))
    return '<a href="'+E(str(path))+'" title="'+E(str(title))+'">'+E(str(caption or path))+'</a>'
def filelink(name,base,desc=''):
    return link(os.path.relpath(name,base),desc or name)
def texinline(line,ref):
    def text(x):
        k=[]
        for t in re.split(r'((?:表|图|式)\s*[（(]?\s*4-\d+[)）]?)',x):
            no=re.search('4-[0-9]+',t)
            if no and t[0] in LABEL.values() and (t[0],no[0]) in ref:
                k.append(link('#'+ref[t[0],no[0]],t))
            else:k.append(E(t))
        return ''.join(k)
    return ''.join((math(t[1:-1]) if t.startswith('$') else
                    '<code>'+E(t[1:-1])+'</code>' if t.startswith(chr(96)) else
                    '<b>'+text(t[2:-2])+'</b>' if t.startswith('**') else text(t))
                   for t in re.split(r'(\$[^\$]+\$|\x60[^\x60]+\x60|\*\*.+?\*\*)',line) if t)

def dossier(x,base):
    ins={**x['inputs'],x['source']:x['source_digest']}
    shas=[]
    for name,h in sorted(ins.items()):
        assert digest(name)==h
        shas+=['<li>'+filelink(name,base)+'<br><code>'+h+'</code></li>']
    return '<details><summary>查看来源及 SHA-256 校验值</summary><ul>'+''.join(shas)+'</ul></details>'
def parse(md,slug,rows,require_pdf):
    base=md.parent
    info=read(md.with_suffix('.sources.json'))
    assert info['document']==digest(md)
    pdf=md.with_suffix('.pdf')
    if require_pdf:
        txt=subprocess.check_output(['pdftotext','-layout',str(pdf),'-']).decode()
        assert txt.count('\f')==info['pages'], (pdf,txt.count('\f'),info['pages'])
        ptxt=[re.sub(r'[\s\u3000]','',p) for p in txt.split('\f')]
    sections=[]
    for r in info['sections']:
        origin=next(x for x in info['input_files'] if Path(x).name==r['section'])
        sections.append((r['page'],origin))
    pointers={}
    items={}
    for key,x in info['items'].items():
        no=LABEL[x['type']],x['no']
        assert no not in items
        pointers[no]='%s-%d-%s'%(slug,x['page'],key)
        items[no]=(key,x)
    blocks=md.read_text().split('<!-- page -->')
    assert len(blocks)==info['pages']
    pages=[];seen=set()
    for page,section in enumerate(blocks,1):
        def open_item(r):
            k0=r[0],re.search('4-[0-9]+',r)[0]
            key,rec=items[k0];htmlid=pointers[k0]
            assert rec['page']==page,(key,page,rec['page'])
            assert key not in seen
            seen.add(key)
            if require_pdf:
                tag=('（'+k0[1]+'）') if r.startswith('式') else ''.join(k0)
                assert tag in ptxt[page-1],(page,key,tag)
            dests={**rec['inputs'],rec['source']:rec['source_digest']}
            for name,h in dests.items():
                title=rec['title']
                if title.startswith(('=','@','-','+')):title="'"+title
                rows.append([md.stem,page,rec['heading'],*k0,title,key,name,h,INDEX+'.html#'+htmlid])
            listings.append(dict(id=htmlid,kind=rec['type'],name=' '.join(k0),text=rec['title'],key=key,files=list(dests)))
            return '<section id="'+htmlid+'">', dossier(rec,base)+'</section>'
        origin=[name for p,name in sections if p<=page][-1]
        headings=info['headings'][str(page)]
        content=[]; listings=[]; lines=section.strip().splitlines(); i=0; carry=''
        while i<len(lines):
            line=lines[i].strip()
            i+=1
            if not line or line.startswith('<!--'):continue
            if line.startswith('~~~'):
                a=i
                while lines[i].strip()!='~~~':i+=1
                content.append('<pre>'+E('\n'.join(lines[a:i]))+'</pre>');i+=1
            elif line.startswith('$$'):
                expr,no=re.fullmatch(r'\$\$(.+)\\tag\{(4-\d+)\}\$\$',line).groups()
                start,end=open_item('式'+no)
                content.append(start+'<div class="equation"><div>'+math(expr)+'</div><span>（'+no+'）</span></div>'+end)
            elif line.startswith('**表 '):
                assert not carry
                start,carry=open_item(line[2:])
                content.append(start+'<h4>'+E(line[2:-2])+'</h4>')
            elif line.startswith('|'):
                tt=[]
                i-=1
                while i<len(lines) and lines[i].startswith('|'):
                    cells=[v.strip() for v in lines[i].strip().strip('|').split('|')]
                    i+=1
                    if all(v=='---' for v in cells):continue
                    el='td' if tt else 'th'
                    tt.append('<tr>'+''.join('<'+el+'>'+texinline(v,pointers)+'</'+el+'>' for v in cells)+'</tr>')
                assert carry and len(tt)>1
                content.append('<div class="wide"><table><thead>'+tt[0]+'</thead><tbody>'+''.join(tt[1:])+'</tbody></table></div>'+carry); carry=''
            elif line.startswith('!['):
                cap,im=re.fullmatch(r'!\[([^\]]+)\]\(([^)]+)\)',line).groups()
                start,end=open_item(cap);svg=Path(im).with_suffix('.svg')
                vector='　'+link(svg,'矢量图') if (base/svg).exists() else ''
                content.append(start+'<figure><a href="'+E(im)+'"><img alt="'+E(cap)+'" src="'+E(im)+'"></a><figcaption>'+E(cap)+vector+'</figcaption></figure>'+end)
            elif line.startswith('#'):
                h,s=line.split(' ',1);l='h'+str(len(h))
                content.append('<'+l+'>'+E(s)+'</'+l+'>')
            else:
                css=' class="note"' if line.startswith(('复核依据','数据依据','注　')) else (' class="cite"' if re.match(r'\[\d+\]',line) else '')
                body=texinline(line,pointers)
                if css==' class="cite"':
                    # Plain DOI or arXiv identifiers printed in the manuscript stay unchanged here.
                    pass
                content.append('<p'+css+'>'+body+'</p>')
        assert not carry
        if require_pdf:
            hnos=re.findall(r'^###?\s*(4\.\d+(?:\.\d+)?)\s',section,re.M)
            for no in hnos:assert no in ptxt[page-1],(page,no)
        pages.append(dict(headings=headings,n=page,title=headings[-1],items=listings,body=''.join(content),
                          text=section,source=origin,sha=info['input_files'][origin]))
    assert seen==set(info['items'])
    return dict(pages=pages,slug=slug,name=md.stem,label='完整版' if slug=='full' else '精简版',
                counts=info['numbers'],pdf=pdf.exists(),doc=md.with_suffix('.docx').exists())


def generate(dest='docs',with_short=True,strict=True):
    base=Path(dest)
    documents=[('full',TITLE)]
    if with_short:documents.append(('short',BRIEF))
    sheet=[['文档','页码','小节','类型','编号','标题或TeX','标识','相对 advance 的输入文件','SHA256','离线阅读页锚点']]
    body=[parse(base/(title+'.md'),slug,sheet,strict) for slug,title in documents]
    stream=io.StringIO()
    csv.writer(stream).writerows(sheet)
    atomic(base/(INDEX+'.csv'),stream.getvalue().encode('utf-8-sig'))
    apps=Path('publication')
    path=os.path.relpath(root,base)+'/'
    book='实验数据与可编辑图表.xlsx'
    excel=link(book,'表格与图表') if (base/book).is_file() else ''
    data=encode(dict(store=body,root=path)).decode().replace('<',r'\u003c')
    template=(apps/'reader.html').read_text()
    html=(template.replace('[[CSS]]',(apps/'reader.css').read_text()).replace('[[ROOT]]',path)
          .replace('[[XLSX]]',excel).replace('[[APP]]',(apps/'reader.js').read_text()).replace('[[JSON]]',data))
    assert '[[APP]]' not in html
    atomic(base/(INDEX+'.html'),html.encode())
    print('Reader',base,len(body),'volumes',len(sheet)-1,'file links',len(data),'characters',flush=True)
if __name__=='__main__':
    if '--draft' in sys.argv:generate('review/print',False,'--strict' in sys.argv)
    else:generate()

