#!/usr/bin/python3
"""Build, trace or check the complete offline thesis package. Default to a scratch copy."""
from pathlib import Path
import argparse,sys,re,subprocess,zipfile,tempfile
import compose,typeset,book,indexer
from common import root,digest,read,stamp,dump
import os
os.chdir(root)
def parts(with_short):
    yield compose.TITLE, None
    if with_short:
        src=sorted(Path('publication/concise').glob('*.md'))
        assert src,'missing concise chapter'
        yield indexer.BRIEF,src
def check_pdf(md):
    info=read(md.with_suffix('.sources.json'))
    assert info['document']==digest(md) and info['compiler']==digest('publication/compose.py')
    for f,v in info['input_files'].items():assert digest(f)==v,f
    for obj in info['items'].values():
        assert all(digest(t)==h for t,h in obj['inputs'].items())
    txt=subprocess.check_output(['pdftotext','-layout',str(md.with_suffix('.pdf')),'-']).decode()
    assert not re.search('[¿�□]',txt)
    pages=txt.rstrip('\n').split('\f')
    assert len(pages)==info['pages']+1 and not pages[-1].strip()
    assert all(len(s.strip())>40 for s in pages[:-1])
    with zipfile.ZipFile(md.with_suffix('.docx')) as z:
        assert z.testzip() is None
        doc=z.read('word/document.xml')
        assert doc.count(b'<w:tbl>')==info['numbers'].get('tab',0)
        assert doc.count(b'<w:drawing>')==info['numbers'].get('fig',0)
        assert doc.count(b'<m:oMath>')>=info['numbers'].get('eq',0)
    print('PASS',stamp(),md.stem,info['pages'],'pages',info['numbers'],flush=True)
def check_book(path):
    src=read(path.with_suffix('.sources.json'))
    assert src['hash']==digest(path)
    for item,h in src['inputs'].items():assert digest(item)==h,item
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        sheets=[p for p in z.namelist() if p.startswith('xl/worksheets/sheet')]
        assert len(sheets)==len(src['tables'])+1
    print('PASS',stamp(),path.name,len(sheets),'sheets',len(src['inputs']),'inputs',flush=True)
def build(out,brief=True,check=False,only_book=False,only_reader=False):
    out=Path(out)
    if not check:out.mkdir(parents=True,exist_ok=True)
    packet=[]
    excel=out/book.OUT.name
    if not check and not only_reader:
        book.write(book.whole(),excel)
        book.validate_office(excel)
    check_book(excel)
    if only_book:return
    packet+=[excel,excel.with_suffix('.sources.json')]
    for title,sources in parts(brief):
        md=out/(title+'.md')
        content=compose.compile_book(md,sources,write=not(check or only_reader))
        if check or only_reader:assert content==md.read_text(),md
        else:typeset.pdf(typeset.docx(md))
        check_pdf(md)
        packet+=[md.with_suffix(q) for q in ['.md','.docx','.pdf','.sources.json']]
    index=[out/(indexer.INDEX+e) for e in ['.html','.csv']]
    if not check:
        indexer.generate(out,brief,True)
        dump(out/'paper.json',dict(files={f.name:digest(f) for f in packet+index}))
    else:
        assert read(out/'paper.json')['files']=={f.name:digest(f) for f in packet+index}
        for entry,tag in zip([x[0] for x in parts(brief)],['full','short']):
            indexer.parse(out/(entry+'.md'),tag,[],True)
    print('PASS',stamp(),'paper',out,len(packet+index),'files',flush=True)
if __name__=='__main__':
    opt=argparse.ArgumentParser(description='论文编译和已交付图表来源核对。默认写入 review/paper。')
    group=opt.add_mutually_exclusive_group()
    group.add_argument('--release',action='store_true',help='发布至 docs 并更新各文档索引')
    group.add_argument('--check',action='store_true',help='只读重算 docs 中的论文表格并核对页码、图表和引用输入')
    modes=opt.add_mutually_exclusive_group()
    modes.add_argument('--book',action='store_true',help='单独导出可编辑表格')
    modes.add_argument('--reader',action='store_true',help='从已生成的两种篇幅重建离线检索页')
    modes.add_argument('--draft',action='store_true',help='开发时仅排完整版和工作簿')
    args=opt.parse_args()
    if args.draft and (args.release or args.check):opt.error('草稿须放在 review/paper')
    build('docs' if args.release or args.check else 'review/paper',not args.draft,args.check,args.book,args.reader)

