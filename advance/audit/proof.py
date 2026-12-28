#!/usr/bin/python3
"""A second, exact-integer verification for the 20 guide orientations.
This implementation uses vector derivatives of Rz(a)Rx(b)p.  The C++
checker uses the expanded scalar inner product.  No numerical sampling
or approximate sine library is used to prove the curvature bounds here.
"""
from pathlib import Path
from fractions import Fraction
from functools import lru_cache
import math,sys,os,subprocess,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
N=10**15
E=10**4   # generous coordinate interval +/- 1e-11 mm for the guide centres
class I:
    __slots__=('l','h')
    def __init__(self,l,h):
        assert type(l)==type(h)==int and l<=h
        self.l,self.h=l,h
    def __add__(self,y):return I(self.l+y.l,self.h+y.h)
    def __neg__(self):return I(-self.h,-self.l)
    def __sub__(self,y):return I(self.l-y.h,self.h-y.l)
    def __mul__(self,y):
        if type(y)==int:return I(y*self.l,y*self.h) if y>=0 else I(y*self.h,y*self.l)
        v=[self.l*y.l,self.l*y.h,self.h*y.l,self.h*y.h]
        return I(min(v)//N,-((-max(v))//N))
    def __truediv__(self,y):
        if type(y)==int:
            assert y>0
            return I(self.l//y,-((-self.h)//y))
        assert y.l>0
        return self*I(N*N//y.h,-((-N*N)//y.l))
    def sq(self):
        a=self.l*self.l;b=self.h*self.h
        return I(0 if self.l<=0<=self.h else min(a,b)//N,-((-max(a,b))//N))
    def sqrt(self):
        assert self.l>=0
        return I(math.isqrt(self.l*N),1+math.isqrt(self.h*N))
def arctan(q):
    # Bounds from two consecutive partial sums of the alternating series.
    v=sum(Fraction((-1)**k,(2*k+1)*q**(2*k+1)) for k in range(18))
    w=v+Fraction(1,37*q**37)
    return I(int(v*N),1+int(w*N))
pi=arctan(5)*16-arctan(239)*4
assert 3141592653589*N//10**12<pi.l<pi.h<3141592653590*N//10**12
unit=I(N,N)
height=unit*16
@lru_cache(None)
def poly(t,c):
    # |t| <= 9/20.  Sine through order 13. Cosine through order 14.
    assert abs(t)*20<=9*N
    b=unit if c else I(t,t)
    s=b
    w=-I(t,t).sq()
    for k in range(2 if c else 3,15,2):
        b=(b*w)/(k*(k-1))
        s=s+b
    return s+I(-1,1)
assert Fraction(9,20)**14*N < math.factorial(14)
def sine(u):return I(poly(u.l,False).l,poly(u.h,False).h)
def cosine(u):
    mn=0 if u.l<=0<=u.h else min(abs(u.l),abs(u.h))
    return I(poly(max(abs(u.l),abs(u.h)),True).l,poly(mn,True).h)
cap=pi*25/180
assert cosine(cap).l>906*N//1000 and cap.h<437*N//1000
def pd(a,b,c):return a.l>0 and b.l>0 and (a*b-c.sq()).l>0
def interval(j,k):
    where=pi*(j-2)/20
    x=cosine(where)*20;z=sine(where)*20
    for _ in range(k):x,z=-z,x
    return x+I(-E,E),z+I(-E,E)
def prove(j,k):
    x,z=interval(j,k)
    R=437*N//1000
    q=[(I(-R,R),I(-R,R),0)]
    T=height.sq()+x.sq()+z.sq()
    count=passed=outer=maxdepth=0
    shortest=100*N;longest=0
    while q:
        a,b,depth=q.pop()
        count+=1;maxdepth=max(maxdepth,depth)
        ca=cosine(a);cb=cosine(b)
        if (ca*cb).h<906*N//1000:outer+=1;continue
        sa=sine(a);sb=sine(b)
        W=cb*height-sb*z
        X=ca*x-sa*W;Y=sa*x+ca*W;Z=sb*height+cb*z
        d=x*X-height*Y+z*Z
        l2=(T-d)*2
        if l2.l>0:
            L=l2.sqrt()
            da=-x*Y-height*X
            db=x*(sa*Z)+height*(ca*Z)+z*W
            daa=-x*X+height*Y
            dab=x*(ca*Z)-height*(sa*Z)
            dbb=x*(sa*W)+height*(ca*W)-z*Z
            h=daa+da.sq()/l2
            t=dab+da*db/l2
            r=dbb+db.sq()/l2
            if pd(h-L/4,r-L/4,t) and pd(L*13-h,L*13-r,t):
                passed+=1
                shortest=min(shortest,L.l);longest=max(longest,L.h)
                continue
        assert depth<11,(j,k,a.l,b.l)
        A=(a.l+a.h)//2;B=(b.l+b.h)//2
        q.extend((xa,xb,depth+1) for xa in (I(a.l,A),I(A,a.h)) for xb in (I(b.l,B),I(B,b.h)))
    assert count==4*(count-passed-outer)+1
    return dict(j=j,k=k,certified=passed,omitted=outer,depth=maxdepth,boxes=count,
                scale=N,min_units=shortest,max_units=longest)
def main():
    cfg=read('config/arm.json')
    c=cfg['arm']
    assert (c['guide_r'],c['guide_h'],c['bend_deg'])==(20,16,25)
    assert c['spool_move_mm']==7 and cfg['task']['max_norm_rad']==.43
    d=Path('analysis/mechanisms')
    checked=subprocess.check_output(['audit/cable_hessian'])
    fast=list(csv.DictReader(io.StringIO(checked.decode())))
    assert len(fast)==20
    checks=[]
    for i in range(20):
        j,k=divmod(i,4)
        r=fast[i]
        assert int(r['j'])==j and int(r['k'])==k
        x,z=interval(j,k)
        # Check F01's nominal instantiated coordinates are enclosed in both proofs.
        phi=(j-2)*c['stagger_rad']+k*math.pi/2
        for u,key,val in [(x,'x',20*math.cos(phi)),(z,'z',20*math.sin(phi))]:
            assert u.l<val*N<u.h and float(r[key+'0'])<val<float(r[key+'1'])
        checks.append(prove(j,k))
    atomic(d/'span_interval.csv',checked)
    save_csv(d/'span_exact.csv',checks)
    for name,o in [('float',fast),('integer',checks)]:
        print(name,'nodes',sum(int(t['boxes']) for t in o),'certified',sum(int(t['certified']) for t in o),
              'outside',sum(int(t['omitted']) for t in o),'depth',max(int(t['depth']) for t in o))
    print('PASS interval Hessian bounds .25 and 13 for 20 nominal guide positions')
if __name__=='__main__':
    os.chdir(root);main()

