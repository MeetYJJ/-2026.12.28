#!/usr/bin/python3
"""Use the XFR01 archived plan in its original, versioned context."""
import os,sys,tempfile
from pathlib import Path
from common import root,digest
from freeze import verify
if not __debug__:raise RuntimeError('XFR checks require assertions')
XFR=Path('archive/XFR01/manifests/external-plan.lock')
F01=Path('manifests/external-plan.lock')
def scoped_path(manifest,path):
    if Path(manifest)==Path('manifests/external.lock') and Path(path)==F01:return XFR
    return path
def check_names():
    verify('XFR01')
    for edition,lock,plan in [('F01','final-inputs',F01),('XFR01','external',XFR)]:
        original=Path('manifests',lock+'.lock')
        expected=dict(line.split('  ',1)[::-1] for line in original.read_text().splitlines())
        assert digest(plan)==expected[str(F01)]
        assert digest('history/planfiles/'+edition+'.external-plan.lock')==digest(plan)
        for source in (original,plan):
            for line in source.read_text().splitlines():
                h,path=line.split('  ',1)
                assert digest(scoped_path(source,path))==h,(source,path)
        print('PASS',edition,digest(plan),len(expected),'frozen inputs',flush=True)
def main():
    os.chdir(root)
    check_names()
    sys.path.insert(0,str(root/'external'))
    import plan
    ordinary=plan.verify_lock
    def contextual(k):
        if k!='external':return ordinary(k)
        # Recreate the original relative paths in a temporary, read-only
        # view only while the archived plan checks its SHA-256 entries.
        with tempfile.TemporaryDirectory(prefix='nbv-xfr-') as path:
            cwd=Path(path);manifest=Path('manifests/external.lock')
            links=[str(manifest)]+[x.split('  ',1)[1] for x in manifest.read_text().splitlines()]
            for p in links:
                if Path(p).is_absolute() or '..' in Path(p).parts:raise ValueError(p)
                f=cwd/p
                f.parent.mkdir(exist_ok=True,parents=True)
                f.symlink_to(root/scoped_path(manifest,p))
            os.chdir(cwd)
            try:return ordinary(k)
            finally:os.chdir(root)
    plan.verify_lock=contextual
    contextual('external')
    command=sys.argv[1] if len(sys.argv)>1 else 'check'
    if command=='check':
        for k in ['external-method','external-held','dispatch-choice']:
            ordinary(k)
        if Path('manifests/external-done.lock').is_file():ordinary('external-done')
        print('PASS XFR01 controller, chosen rule and independent scenes',flush=True)
    elif command=='prepare':print('PASS XFR01',plan.prepare())
    elif command=='run':plan.execute(int(sys.argv[2]) if len(sys.argv)>2 else 1)
    else:raise ValueError(command)
if __name__=='__main__':main()
