#!/usr/bin/python3
"""All paths relative to advance/. This module deliberately uses only stdlib."""
import hashlib, json, os, gzip, tempfile, subprocess, pathlib, time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def encode(item):
    return json.dumps(item,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    a=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1048576),b''): a.update(b)
    return a.hexdigest()
def stamp():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
def atomic(path,data):
    p=Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as h:
        h.write(data);h.flush();os.fsync(h.fileno())
    os.replace(h.name,p)
def dump(path,value):
    b=encode(value)+b'\n'
    if str(path).endswith('.gz'):b=gzip.compress(b,compresslevel=4,mtime=0)
    atomic(path,b)
def read(path):
    with (gzip.open if str(path).endswith('.gz') else open)(path,'rb') as f:return json.load(f)
class Pipe:
    def __init__(self,exe='bin/sim',args=(),cwd=root):
        self.exe=str(exe)
        self.proc=subprocess.Popen([self.exe]+list(args),cwd=cwd,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def __call__(self,j):
        self.proc.stdin.write(encode(j)+b'\n')
        self.proc.stdin.flush()
        line=self.proc.stdout.readline()
        if not line:raise RuntimeError('%s closed with %s'%(self.exe,self.proc.wait()))
        return json.loads(line)
    def __enter__(self):return self
    def __exit__(self,typ,value,trace):
        self.proc.stdin.close()
        rc=self.proc.wait()
        if typ is None and rc:raise RuntimeError('%s exited %d'%(self.exe,rc))
def request(world,method,seed=22419,**args):
    # Explicit interface strips metadata, seed, construction, witness, labels.
    return dict(scene={'geom':world['geom']},policy={'method':method} if isinstance(method,str) else method,stream=seed,**args)

