#!/usr/bin/python3
"""Render local chapter pages or export a workbook for interoperability verification.
Only the three original stable C API entries on each class are needed.
Run as a subprocess with an isolated temporary HOME and profile.
"""
from pathlib import Path
import sys,os
from ctypes import (Structure, POINTER, CFUNCTYPE, c_void_p, c_char_p, c_int, c_size_t,
                    CDLL,RTLD_GLOBAL)
def convert(source,dest,profile):
    fmt={'.pdf':b'pdf','.ods':b'ods'}[dest.suffix.lower()]
    root=Path('/usr/lib/libreoffice/program')
    os.environ.update(HOME=str(profile.parent),XDG_RUNTIME_DIR=str(profile.parent),GSETTINGS_BACKEND='memory',
        SAL_USE_VCLPLUGIN='svp',SAL_DISABLE_OPENCL='1',XDG_CONFIG_HOME=str(profile.parent/'.config'),
        XDG_CACHE_HOME=str(profile.parent/'.cache'),TMPDIR=str(profile.parent))
    os.environ.pop('DISPLAY',None)
    class Office(Structure):pass
    class Document(Structure):pass
    Obj=POINTER(Office);Doc=POINTER(Document)
    class OfficeFuncs(Structure):
        _fields_=[('size',c_size_t),('destroy',CFUNCTYPE(None,Obj)),
              ('documentLoad',CFUNCTYPE(Doc,Obj,c_char_p)),('getError',CFUNCTYPE(c_char_p,Obj))]
    class DocumentFuncs(Structure):
        _fields_=[('size',c_size_t),('destroy',CFUNCTYPE(None,Doc)),
              ('saveAs',CFUNCTYPE(c_int,Doc,c_char_p,c_char_p,c_char_p))]
    Office._fields_=[('api',POINTER(OfficeFuncs))]
    Document._fields_=[('api',POINTER(DocumentFuncs))]
    lib=CDLL(str(root/'libmergedlo.so'),mode=RTLD_GLOBAL)
    start=lib.libreofficekit_hook_2
    start.argtypes=(c_char_p,c_char_p);start.restype=Obj
    obj=start(str(root).encode(),profile.resolve().as_uri().encode())
    if not obj:raise RuntimeError('LibreOfficeKit not initialized')
    office=obj.contents.api.contents
    try:
        doc=office.documentLoad(obj,source.resolve().as_uri().encode())
        if not doc:raise RuntimeError(office.getError(obj))
        api=doc.contents.api.contents
        try:
            if not api.saveAs(doc,dest.resolve().as_uri().encode(),fmt,None):
                raise RuntimeError(office.getError(obj))
            print('LibreOfficeKit render',dest.name,dest.stat().st_size,flush=True)
        finally:api.destroy(doc)
    finally:office.destroy(obj)
if __name__=='__main__':convert(*map(Path,sys.argv[1:]))
