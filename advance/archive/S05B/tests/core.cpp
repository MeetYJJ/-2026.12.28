#include "world.hpp"
#include "shape.hpp"
using namespace bench;
int main(){
    int n=0;
    auto test=[&](bool c,const string &s){if(!c)throw std::runtime_error("FAIL "+s);std::cout<<"PASS "<<++n<<" "<<s<<"\n";};
    auto cfg=jsonFile("config/arm.json");Model m(cfg); Node a=m.node();
    test(std::abs(a.st.cam.p.y()-a.st.p.front().y()+m.arm.r-500)<1e-8&&a.st.cam.p.norm()<1e-8&&
         m.check(a)==OK&&peak(a.l)<1e-12&&m.arm.r==30&&m.arm.maxB==25*deg,"500x60 straight, pole at origin, zero spool");
    Q q=Q::Zero();
    q[8]=q[9]=20*deg;
    test(m.check(m.node(q))==ANGLE&&maxBend(q)>27.9*deg,"20+20 degrees exceeds combined cone");
    q[9]=0;q[8]=25*deg;
    test(m.check(m.node(q))==OK,"25 degrees included");
    q[0]=25*deg;
    test(m.check(m.node(q))==TRAVEL,"two individually legal joints exceed cumulative stroke");
    q.setZero();q[8]=.2;
    Node b=m.node(q,22);
    test(m.edge(a,b)==OK&&m.edge(a,m.node(q,23))==REAR&&m.edge(a,m.node(1.5*q,22))==CHANGE,"short legal edge and caps");
    auto limited=cfg;limited["arm"]["spool_move_mm"]=2.;
    Model lim(limited);test(lim.edge(a,b)==SLEW,"per-command winding limit");
    double maxPos=0,maxAngle=0,maxCord=0,maxChord=0,least=1e6;
    Rng rng(158145);
    int legal=0;
    for(int i=0;i<1000;i++){
        Q x=.16*rng.noise();
        while(m.stop(x)!=OK)x*=.9;
        Node u=m.node(x,24);
        Chain c(m,24);bool ok=true;
        V last=V::UnitY();M r=M::Identity();
        for(int j=0;j<5;j++){
            V v=u.st.p[j+1]-u.st.p[j];
            maxPos=std::max(maxPos,std::abs(v.norm()-88));
            maxAngle=std::max(maxAngle,std::abs(last.dot(v)/88-std::cos(x[j*2])*std::cos(x[j*2+1])));
            last=v/88;
            for(int k=j+2;k<5;k++){
                auto &d=u.st.body[k];
                least=std::min(least,std::sqrt(segment2(u.st.p[j],u.st.p[j+1],d.a,d.b))-60);
            }
            if(v.y()<=0||!c.add(side(u.st.p[j+1])))ok=false;
        }
        if(ok)maxPos=std::max(maxPos,(x-c.q).norm());
        for(int k=0;k<20;k++){
            double length=0;r.setIdentity();
            for(int j=0;j<=k/4;j++){
                V p=u.st.p[j]+r*m.in[k];r=r*u.st.relative[j];
                length+=(u.st.p[j]+r*m.out[k]-p).norm()-2*m.arm.h;
            }
            maxCord=std::max(maxCord,std::abs(length-u.l[k]));
        }
        if(m.check(u)!=OK)continue;
        Node v=m.node(x+.04*rng.noise(),46);
        if(m.edge(u,v)!=OK)continue;
        legal++;
        for(int j=1;j<30;j++){
            double t=j/30.;
            Node z=m.interp(u,v,t);
            if(m.check(z)!=OK||peak(z.l-u.l)>m.slew+1e-8)throw std::runtime_error("interior violation");
            for(int k=1;k<6;k++)maxChord=std::max(maxChord,(z.st.p[k]-u.st.p[k]*(1-t)-v.st.p[k]*t).norm()/m.chordError(u,v));
        }
    }
    std::cout<<std::setprecision(9)<<"FK+IK max "<<maxPos<<" cos "<<maxAngle<<" rope "<<maxCord<<" min gap "<<least<<" chord fraction "<<maxChord<<" legal "<<legal<<"\n";
    test(maxPos<1e-8&&maxAngle<1e-10&&maxCord<1e-8&&least>=28-1e-8&&maxChord<1.000001&&legal>500,"1000 random configurations, 29 interior probes per certified edge");
    q.setZero();q[8]=.115;
    Node x=m.node(-q),y=m.node(q);
    World graze;graze.box(V(0,-30,29.5),V::Constant(.1));
    auto z=sweep(m,graze,x,y);
    std::cout<<"gaps "<<graze.gap(x).d<<" "<<graze.gap(a).d<<" "<<graze.gap(y).d<<" bracket "<<z.last<<" "<<z.first<<" uncertain "<<z.uncertain<<"\n";
    test(m.edge(x,y)==OK&&graze.gap(x).d>0&&graze.gap(y).d>0&&graze.gap(a).d<0&&!z.pass&&!z.uncertain&&z.first<.5&&z.last<=z.first,"unsafe interior despite safe endpoints");
    graze.geom[0].c.z()=30.14;
    test(sweep(m,graze,x,y).pass,"certified clearance 0.04 mm");
    World wall;wall.box(V(0,40,0),V(200,1,200));wall.box(V(0,110,0),V(80,10,80),rz(.3));
    auto depth=wall.sense(m.cam,a.st);
    double err=0;
    for(size_t i=0;i<depth.size();i++)err=std::max(err,std::abs(depth[i]*m.cam.rays[i].y()-39));
    test(err<1e-10&&depth==World::parse(wall.json()).sense(m.cam,a.st),"pinhole first surface on all pixels and roundtrip");
    wall.geom.pop_back();test(depth==wall.sense(m.cam,a.st),"opaque partition blocks changes behind it");
    World nothing;auto blank=nothing.sense(m.cam,a.st);test(*std::max_element(blank.begin(),blank.end())<0,"missing return invalid");
    Object pipe=Object::rod(V(-60,100,0),V(60,100,0),10);
    test(std::abs(pipe.ray(V::Zero(),V::UnitY())-90)<1e-8&&std::abs(pipe.ray(V(66,0,0),V::UnitY())-92)<1e-8&&
         pipe.ray(V(72,0,0),V::UnitY())==inf&&std::abs(pipe.distance(V(0,0,0),V(0,30,0))-60)<1e-8,"pipe side, cap, miss and gap");
    double diff=0;
    for(int i=0;i<2500;i++){
        auto v=[&](){return V(rng.gaussian(),rng.gaussian(),rng.gaussian());};
        Object box=Object::box(v(),V(2,.32,.84),rx(3*rng.uniform())*ry(4*rng.uniform())*rz(3*rng.uniform()));
        V u=v()*5,e=v()*5,d=e-u;
        auto dist=[&](double t){return pointBox2(box.r.transpose()*(u+d*t-box.c),box.h);};
        double l=0,r=1;
        for(int k=0;k<100;k++){
            double t=(2*l+r)/3,z=(l+2*r)/3;
            if(dist(t)<dist(z))r=z;else l=t;
        }
        diff=std::max(diff,std::abs(box.distance(u,e)-std::sqrt(dist(l))));
    }
    std::cout<<"segment-OBB vs convex ternary search "<<diff<<"\n";
    test(diff<1e-8,"2500 exact segment vs oriented box distances");
    return 0;
}
