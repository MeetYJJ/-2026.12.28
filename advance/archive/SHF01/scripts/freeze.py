#!/usr/bin/python3
"""Make an immutable, executable snapshot. Never overwrite a research version."""
from common import *
import shutil,sys,re
def freeze(name):
    if not re.fullmatch('[A-Za-z0-9_-]+',name):raise ValueError(name)
    where=root/'archive'/name
    if where.exists():raise FileExistsError(str(where))
    files=[Path('Makefile')]
    for key in ['src','config','tests','baseline','bin','scripts']:
        files+=sorted(p for p in Path(key).rglob('*') if p.is_file() and '__pycache__' not in str(p) and not p.name.startswith('.'))
    for p in files:
        target=where/p
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(p,target)
    lst=''.join(digest(where/p)+'  '+str(p)+'\n' for p in files)
    atomic(where/'code.lock',lst.encode())
    stamp0=dict(created=stamp(),release=name,lock=digest(where/'code.lock'),files=len(files))
    dump(where/'release.json',stamp0)
    print(encode(stamp0).decode())
def verify(name):
    where=root/'archive'/name
    m=read(where/'release.json');assert m['release']==name and m['lock']==digest(where/'code.lock')
    for line in (where/'code.lock').read_text().splitlines():
        h,p=line.split('  ',1)
        if digest(where/p)!=h:raise RuntimeError('snapshot changed: '+p)
    return where,m['lock']
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='--verify':print(*verify(sys.argv[2]))
    else:freeze(sys.argv[1])

