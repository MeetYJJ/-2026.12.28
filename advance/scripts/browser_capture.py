#!/usr/bin/python3
"""Use a unique local profile and close that browser after Firefox writes a complete screenshot."""
import os,sys,time,shutil,signal,subprocess
from pathlib import Path
from PIL import Image
work,target,size,url=sys.argv[1:]
f=Path(work)/'capture.png'
args=['/usr/bin/firefox','--headless','--no-remote','--profile',work+'/profile','--window-size='+size,'--screenshot',str(f),url]
p=subprocess.Popen(args,start_new_session=True)
try:
    deadline=time.monotonic()+40
    while time.monotonic()<deadline:
        if f.is_file() and f.stat().st_size:
            try:
                im=Image.open(f)
                assert list(im.size)==list(map(int,size.split(',')))
                im.verify()
                # Content check is kept separate from exit handling.
                shutil.copyfile(str(f),target)
                print(target,im.size,'complete')
                break
            except (OSError,SyntaxError):pass
        if p.poll() is not None:raise RuntimeError('browser exited without a complete image')
        time.sleep(.18)
    else:raise TimeoutError('screenshot not completed')
finally:
    if p.poll() is None:
        try:p.wait(.9)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGTERM)
            try:p.wait(2)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL);p.wait()

