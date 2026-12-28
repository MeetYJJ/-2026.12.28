#!/usr/bin/python3
"""Use the independent verifier with the four tested actuator settings.
Only for reading archived trials. Compiles a distinct binary, preserving the
main rigid-body auditor and every experiment lock.
"""
from pathlib import Path
import os,sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import *
def generate():
    orig=Path('audit/guard.cpp').read_text()
    def swap(a,b,n=1):
        nonlocal orig
        assert orig.count(a)==n,(a,orig.count(a))
        orig=orig.replace(a,b)
    swap('constexpr double corner=25*pi/180;','')
    swap('int edges=0,','double corner=25*pi/180,capacity=16,rate=7,advance=22;\n    int edges=0,')
    swap('bend over 25 deg','bend exceeds configured limit')
    swap('maxwire<=16+','maxwire<=capacity+')
    swap('16-high(c.wire)','capacity-high(c.wire)')
    swap('7-high(c.wire-','rate-high(c.wire-',2)
    swap('<=7.000001','<=rate+1.e-6',2)
    swap('<=22.0000001','<=advance+1.e-7')
    swap('<=22.00001','<=advance+1.e-5')
    swap('Shape last(Q::Zero(),0.);',"""const J& param=u["arm"];
        corner=param["angle"].asDouble()*pi/180;
        rate=param["movement"].asDouble();
        capacity=param["total"].asDouble();
        advance=param["step"].asDouble();
        check(corner>0&&corner<=25*pi/180&&rate>0&&rate<=12&&capacity>0&&capacity<=32&&advance>0&&advance<=22,"configuration");
        Shape last(Q::Zero(),0.);""")
    return orig.encode()
def main():
    os.chdir(root)
    target='audit/sweep.cpp';dest='audit/sweep'
    atomic(target,generate())
    subprocess.run(['g++','-I/usr/include/eigen3','-I/usr/include/jsoncpp','-DEIGEN_DONT_PARALLELIZE',
                '-std=c++17','-O3','-ffp-contract=off','-Wall','-Wextra','-Wpedantic','-Wno-class-memaccess',
                target,'-ljsoncpp','-o',dest+'.building'],check=True)
    os.replace(dest+'.building',dest)
    print('PASS',stamp(),digest(target),digest(dest))
if __name__=='__main__':main()
