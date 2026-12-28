#include "aperture.hpp"
using namespace bench;
int main(){
    Bore b{V::Zero(),30.,2.};
    double peak=0,lower=0,error=0;
    Rng g(322018);
    if(b.point({0,0,0})!=30||b.ray({0,-8,0},V::UnitY())!=inf||
       b.ray({31,-8,0},V::UnitY())!=6||b.ray({0,0,0},V::UnitX())!=30)return 1;
    for(int j=0;j<3072;j++){
        V p=V::Zero(),d=V::Zero();
        for(int k=0;k<3;k++){p[k]=16*g.gaussian();d[k]=g.gaussian();}
        d.normalize();
        V a=p-44*d,f=p+44*d;
        if(j<96){
            a=V(j%32,14,j/32);f=a-88*V::UnitY();
        }else if(j<320){a.z()=0;f.z()=0;}
        double v=b.distance(a,f);
        if(!std::isfinite(v)||v<0)return 2;
        error=std::max(error,std::abs(b.distance(f,a)-v));
        double probe=inf;
        for(int i=0;i<=4096;i++)probe=std::min(probe,b.point(a+(i/4096.)*(f-a)));
        peak=std::max(peak,probe-v);
        lower=std::max(lower,v-probe);
        if(v>probe+1.e-8||probe-v>(a-f).norm()/8192+1.e-8)return 3;
        if(b.point(a)>1.e-8){
            V u=(f-a).normalized();
            double hit=b.ray(a,u);
            if(hit!=inf){
                if(b.point(a+hit*u)>1.e-8)return 4;
                if(hit>1.e-5&&b.point(a+(hit-1.e-5)*u)<1.e-10)return 5;
            }
        }
    }
    std::cout<<std::setprecision(10)<<"PASS 3072 analytic segments x 4097 samples max excess "<<peak<<" max shortfall "<<lower<<" swap "<<error<<"\n";
    if(error>1.e-8)return 6;
    Model m(jsonFile("config/arm.json"));
    for(double s:{0.,22.,28.,29.,30.}){
        auto a=m.node(Q::Zero(),s);
        double gap=b.distance(a.st.p[4],a.st.p[5])-m.arm.r;
        std::cout<<"axis s="<<s<<" gap="<<gap<<"\n";
        if(std::abs(gap-(std::hypot(30.,std::max(0.,28-s))-30.))>1.e-9)return 7;
    }
}

