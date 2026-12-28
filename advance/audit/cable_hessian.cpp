// Validated interval bounds for the local guide span of this particular model.
// All arithmetic on the enclosing intervals is rounded outwards by one ulp.
// Independent of the policy and its collision code. For reproducibility on
// the study host, build using -ffp-contract=off, IEEE binary64, no fast-math.
#include <algorithm>
#include <cmath>
#include <cassert>
#include <limits>
#include <stdexcept>
#include <iostream>
#include <iomanip>
#include <cfenv>
#include <cfloat>
using std::min;using std::max;
static_assert(std::numeric_limits<double>::is_iec559 && FLT_EVAL_METHOD==0,"binary64 needed");
#ifdef __FAST_MATH__
#error Unsafe arithmetic
#endif
inline double down(double x){return std::nextafter(x,-INFINITY);}
inline double up(double x){return std::nextafter(x,INFINITY);}
struct I{
    double lo,hi;
    I(double v=0):lo(v),hi(v){}
    I(double l,double r):lo(l),hi(r){assert(l<=r);}
    double rad() const{return max(std::abs(lo),std::abs(hi));}
};
I operator-(I a){return {-a.hi,-a.lo};}
I operator+(I a,I b){return {down(a.lo+b.lo),up(a.hi+b.hi)};}
I operator-(I a,I b){return a+(-b);}
I operator*(I a,I b){
    auto c=std::minmax({a.lo*b.lo,a.lo*b.hi,a.hi*b.lo,a.hi*b.hi});
    return {down(c.first),up(c.second)};
}
I sq(I a){
    return {a.lo*a.hi<=0?0:down(min(a.lo*a.lo,a.hi*a.hi)),up(a.rad()*a.rad())};
}
I operator/(I a,I b){
    assert(b.lo>0);
    return a*I(down(1/b.hi),up(1/b.lo));
}
I root(I a){
    assert(a.lo>0);
    return {down(std::sqrt(a.lo)),up(std::sqrt(a.hi))};
}
// Taylor polynomials through degree 13 / 14. For |u|<=.45,
// .45^14/14! < 2e-16. The residual interval also covers degree 15.
I sine(double u,int cosine){
    assert(std::abs(u)<=.45);
    I v(cosine?1:u),s=v;
    for(int k=(cosine?2:3);k<=14;k+=2){
        v=-v*sq(u)/I(k*(k-1));s=s+v;
    }
    return s+I(-1.e-13,1.e-13);
}
I sn(I u){return {sine(u.lo,0).lo,sine(u.hi,0).hi};}
I cs(I u){
    double nearest=(u.lo<=0&&u.hi>=0)?0:min(std::abs(u.lo),std::abs(u.hi));
    return {sine(u.rad(),1).lo,sine(nearest,1).hi};
}
struct Proof{
    I x,z;
    int count=0,pass=0,skip=0,depth=0;
    double minNorm=100,maxNorm=0;
    static bool positive(I a,I b,I c){
        return a.lo>0&&b.lo>0&&(a*b-sq(c)).lo>0;
    }
    void certify(I a,I b,int rec=0){
        count++;depth=max(depth,rec);
        I v=cs(a),r=cs(b);
        if((v*r).hi<.906){skip++;return;} // cos(25 degrees) > .906
        I u=sn(a),w=sn(b);
        I M=sq(x)-256*r+16*z*w,N=x*z*w-16*x*(r+1),K=16*z*w+sq(z)*r;
        I M1=256*w+16*z*r,N1=x*z*r+16*x*w,K1=16*z*r-sq(z)*w;
        I D=v*M+u*N+K;
        I T=2*(sq(x)+sq(z)+256-D); // squared distance
        if(T.lo>0){
            I norm=root(T);
            I ga=-u*M+v*N,gb=v*M1+u*N1+K1;
            I h00=-v*M-u*N+sq(ga)/T;
            I h11=-v*(M-sq(x))-u*(N+16*x)-K+sq(gb)/T;
            I h01=-u*M1+v*N1+ga*gb/T;
            // Compare the two eigenvalues using Sylvester's criterion.
            I lo=.25*norm,hi=13*norm;
            if(positive(h00-lo,h11-lo,h01)&&positive(hi-h00,hi-h11,-h01)){
                pass++;minNorm=min(minNorm,norm.lo);maxNorm=max(maxNorm,norm.hi);return;
            }
        }
        if(rec>=11){
            std::cerr<<"No enclosure on "<<a.lo<<" "<<a.hi<<" "<<b.lo<<" "<<b.hi<<"\n";
            throw std::runtime_error("uncertain curvature");
        }
        double A=(a.lo+a.hi)*.5,B=(b.lo+b.hi)*.5;
        for(I ra:{I(a.lo,A),I(A,a.hi)})
           for(I rb:{I(b.lo,B),I(B,b.hi)})certify(ra,rb,rec+1);
    }
};
int main(){
    if(std::fegetround()!=FE_TONEAREST)return 1;
    const I pi(down(3.14159265358979),up(3.14159265358980));
    assert(cs(25*pi/180).lo>.906&&(25*pi/180).hi<.437);
    std::cout<<std::setprecision(17);
    std::cout<<"j,k,x0,x1,z0,z1,boxes,certified,omitted,depth,l0,l1,lower,upper\n";
    for(int j=-2;j<=2;j++){
        I offset=j*pi/20;
        I x=20*cs(offset),z=20*sn(offset);
        for(int k=0;k<4;k++){
            // Include accumulated roundoff in the machine's original guide coordinates.
            Proof p;p.x=x+I(-1e-11,1e-11);p.z=z+I(-1e-11,1e-11);
            p.certify(I(-.437,.437),I(-.437,.437));
            if(1+4*(p.count-p.pass-p.skip)!=p.count)return 2;
            std::cout<<j+2<<","<<k<<","<<p.x.lo<<","<<p.x.hi<<","<<p.z.lo<<","<<p.z.hi<<","
                     <<p.count<<","<<p.pass<<","<<p.skip<<","<<p.depth<<","<<p.minNorm<<","<<p.maxNorm<<",0.25,13\n";
            I prev=x;x=-z;z=prev;
        }
    }
}

