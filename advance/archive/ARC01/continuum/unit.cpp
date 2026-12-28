#include "shape.hpp"
#include "world.hpp"
#include "observed.hpp"
#include <iostream>
#include <stdexcept>
using namespace bench;
void require(bool ok,const std::string &why){if(!ok)throw std::runtime_error(why);}
double naive(const World &w,const Node &a,double resolution,int n){
    double d=inf;
    for(auto &k:a.arc){
        V v=k.origin;
        for(int j=1;j<=n;j++){
            V u=k.at(double(j)/n);
            for(auto &o:w.geom)d=std::min(d,o.distance(v,u)-30.);
            v=u;
        }
        require(k.sag()/(n*n)<resolution,"sampling");
    }
    return d;
}
int main(){
    Model m(jsonFile("config/arm.json"));
    Rng noise(95231);
    Node zero=m.node();
    require(zero.st.cam.p.norm()<1.e-10,"origin");
    require(m.check(zero)==OK,"center");
    require((zero.st.cam.p-(m.arm.base-30.*V::UnitY())).norm()<=500.000001,"length");
    Q q=Q::Zero();q[0]=25*deg;
    auto end=m.node(q);
    require((end.st.tip.front()-rz(25*deg)*V::UnitY()).norm()<1e-12,"one-axis termination");
    require(m.stop(q)==OK&&std::abs(maxBend(q)/deg-25.)<1e-10,"bend");
    q[1]=1e-3;require(m.stop(q)==ANGLE,"combined bend");
    double arcerror=0.,linearity=0.,inverse=0.,cord=0.,excess=0.;
    int solves=0,gaps=0,hidden=0;
    for(int t=0;t<1600;t++){
        Q x,y;
        for(int j=0;j<5;j++){
            x.segment<2>(2*j)=unit2(noise.uniform()*2*pi)*(noise.uniform()*25*deg);
            y.segment<2>(2*j)=unit2(noise.uniform()*2*pi)*(noise.uniform()*25*deg);
        }
        auto a=m.node(x,120),b=m.node(y,142),c=m.interp(a,b,.37);
        require(m.stop(a.q)==OK&&m.stop(b.q)==OK&&m.stop(c.q)==OK,"interpolated angle");
        linearity=std::max(linearity,peak(c.l-(.63*a.l+.37*b.l)));
        double length=0;
        for(int k=0;k<5;k++){
            auto &s=a.arc[k];
            V prev=s.origin;
            for(int j=1;j<=128;j++){
                V next=s.at(j/128.);length+=(next-prev).norm();prev=next;
                V u=s.at(j/128.);V v=b.arc[k].at(j/128.);
                V mid=c.arc[k].at(j/128.);
                require((mid-u).norm()<=m.cover(a,b)+1e-9,"edge speed");
                require((u-v).norm()<=2*m.cover(a,b)+1e-9,"end speed");
                require((u-s.origin*(1.-j/128.)-s.at(1.)*(j/128.)).norm()<=s.sag()+1e-9,"Hausdorff radius");
            }
            V tangent=std::cos(s.theta)*s.u+std::sin(s.theta)*s.n;
            V after=k==4?a.st.tip.front():a.arc[k+1].u;
            require((tangent-after).norm()<1.e-11,"C1");
            require((s.at(1)-a.st.p[k+1]).norm()<1e-11,"junction");
            double r=std::atan2(s.u.cross(tangent).norm(),s.u.dot(tangent));
            arcerror=std::max(arcerror,std::abs(r-s.theta));
            require((s.u.dot(a.st.tip.front())>-1.0001),"orientation");
            require((s.origin-a.st.cam.p).dot(a.st.cam.front())<=-30.,"shaft behind camera");
        }
        require(length>439.999&&length<=440.000001,"arc length");
        for(int j=0;j<20;j+=4){
            require(std::abs(a.l[j]+a.l[j+2])<1.e-11&&std::abs(a.l[j+1]+a.l[j+3])<1.e-11,"paired tendons");
        }
        if(t<120){
            auto &sec=a.arc[t%5];
            int k=t%5,which=4*k+t%4;
            double alpha=(k-2)*m.stagger+(which%4)*pi/2;
            M rot=M::Identity();for(int j=0;j<k;j++)rot=rot*a.st.relative[j];
            double ell=0;V prev=V::Zero();
            for(int j=0;j<=2048;j++){
                V n;double u=j/2048.;
                M R=rot*noTwist(x.segment<2>(2*k)*u,n);
                V p=sec.at(u)+20*R*up3(unit2(alpha));
                if(j)ell+=(p-prev).norm();
                prev=p;
            }
            double exact=m.arm.L+20*(x[2*k]*std::cos(alpha)-x[2*k+1]*std::sin(alpha));
            cord=std::max(cord,std::abs(exact-ell));
        }
        if(t<600){
            Chain h(m,a.s);
            for(int j=0;j<5;j++){
                if(a.arc[j].u.y()<.83||(j==4?a.st.tip.front().y():a.arc[j+1].u.y())<.83)break;
                require(h.add(side(a.st.p[j+1])),"inverse failure");
                inverse=std::max(inverse,(h.p-a.st.p[j+1]).norm());solves++;
            }
        }
        if(t<400){
            World w;auto &s=a.arc[t%5];double f=.2+.6*noise.uniform();
            V n=s.u.cross(s.n);
            double d=30+(noise.uniform()-.5)*12;
            V pos=s.at(f)+n*(d+2.);
            if(t%2)w.box(pos,V::Constant(2.),ry(.4)*rx(.7));
            else w.rod(pos-8*s.n,pos+8*s.n,2.);
            double ref=naive(w,a,2.e-5,512);
            auto z=w.gap(a);
            require(z.d<=ref+1.e-8,"lower bound");
            if(z.d<=0&&!z.unresolved)require(ref<2.e-5,"false proved overlap");
            if(ref<-2.e-5)require(z.d<0.,"lost contact");
            if(z.d<1.5)excess=std::max(excess,ref-z.d);
            ++gaps;hidden+=ref<0;
        }
    }
    require(arcerror<1.e-10&&linearity<1.e-10&&inverse<1e-7&&cord<1e-5,"numeric residual");
    std::cout<<"PASS 1600 independent shapes, C1, 440 mm, 25 degrees and affine cable strokes\n"
             <<"max radians "<<arcerror<<" max mm linearity "<<linearity<<" integrated cable "<<cord
             <<" inverse "<<inverse<<" ("<<solves<<" checked)\n";
    std::cout<<"PASS "<<gaps<<" distances against 512 chords per section, "<<hidden<<" intersects, near bound conservatism "<<excess<<"\n";
    std::cout<<"PASS arc sag and swept displacement inequalities\n";
}

