// Independent geometry audit. No header from the planner or simulator.
// This is an evaluator of archived trajectories, never a motion generator.
#include <Eigen/Dense>
#include <Eigen/Geometry>
#include <json/json.h>
#include <iostream>
#include <array>
#include <algorithm>
#include <vector>
#include <cmath>
#include <sstream>
using D=Eigen::Vector3d;
using M=Eigen::Matrix3d;
using J=Json::Value;
using Q=Eigen::Matrix<double,10,1>;
using L=Eigen::Matrix<double,20,1>;
constexpr double pi=3.14159265358979323846;

using std::max;
using std::min;
void check(bool ok,const char *msg){if(!ok)throw std::runtime_error(msg);}
template<int n>Eigen::Matrix<double,n,1> read(const J &z){
    Eigen::Matrix<double,n,1> p;check(z.size()==n,"missing components");
    for(int i=0;i<n;i++)p[i]=z[i].asDouble();
    return p;
}
struct Obstacle {
    D c,h;
    M axis;
    double r;
    Obstacle(const J &k):c(read<3>(k["c"])),h(read<3>(k["h"])),r(k["radius"].asDouble()){
        for(int i=0;i<3;i++)axis.row(i)=read<3>(k["r"][i]).transpose();
    }
    template<class F> static double minimize(const D &a,const D &b,F residual){
        // The squared norm of point minus its convex projection has
        // gradient twice the residual. Find a zero directional derivative.
        D d=b-a,u=residual(a),v=residual(b);
        if(d.dot(u)>=0)return u.norm();
        if(d.dot(v)<=0)return v.norm();
        double left=0,right=1;
        for(int k=0;k<43;k++){
            double t=(left+right)*.5;D x=a+t*d;
            if(residual(x).dot(d)<0)left=t;else right=t;
        }
        return residual(a+d*((left+right)*.5)).norm();
    }
    double distance(D a,D b,double ceiling)const{
        double maxD=ceiling+30+r;
        if(r>0){
            if(maxD>0 && ((a.cwiseMin(b)-c.cwiseMax(h)).cwiseMax(c.cwiseMin(h)-a.cwiseMax(b)).maxCoeff()>maxD))return ceiling;
            D dir=(h-c).normalized();const double size=(h-c).norm();
            return min(ceiling,minimize(a,b,[&](D p)->D{
                D u=p-c;return u-std::clamp(u.dot(dir),0.,size)*dir;
            })-30-r);
        }
        a=axis*(a-c);b=axis*(b-c);
        if(maxD>0&&(a.cwiseMin(b).cwiseMax(-a.cwiseMax(b))-h).maxCoeff()>maxD)return ceiling;
        return min(ceiling,minimize(a,b,[&](const D &p)->D{return p-p.cwiseMin(h).cwiseMax(-h);})-30);
    }
};
struct Shape {
    Q q;
    double s,local=0,peakAngle=0;
    L wire;
    std::array<D,6> p;
    explicit Shape(const J &v):Shape(read<10>(v["q"]),v["feed"].asDouble()){}
    Shape(const Q &x,double advance):q(x),s(advance){
        wire.setZero();p[0]=D(0,-470+s,0);M R=M::Identity();
        for(int j=0;j<5;j++){
            // Independent quaternion composition and absolute guide endpoints.
            Eigen::Quaterniond r=Eigen::AngleAxisd(q[2*j],D::UnitZ())*Eigen::AngleAxisd(q[2*j+1],D::UnitX());
            M next=R*r.toRotationMatrix();D u=R.col(1),v=next.col(1);
            double theta=std::atan2(u.cross(v).norm(),u.dot(v));
            peakAngle=max(peakAngle,theta);
            p[j+1]=p[j]+88*v;
            for(int i=4*j;i<20;i++){
                static const std::array<D,20> guides=[](){
                    std::array<D,20> a;
                    for(int k=0;k<20;k++){
                        const double beta=pi*((k/4-2)/20.+(k%4)*.5);
                        a[k]=D(20*std::cos(beta),0.,20*std::sin(beta));
                    }
                    return a;
                }();
                D a=p[j]+R*guides[i]-16*u;
                D b=p[j]+next*guides[i]+16*v;
                double d=(b-a).norm()-32;
                wire[i]+=d;local=max(local,std::abs(d));
            }
            R=next;
        }
    }
};
struct Audit {
    const std::vector<Obstacle> &geometry;
    double corner=25*pi/180,capacity=16,rate=7,advance=22;
    int edges=0,looks=0,queries=0,bisected=0,obs=0,unknown=0,unproved=0,depth=0;
    double lower=1e6,minimum=1e6,wirelower=1e6,angle=0,maxwire=0,hit=1e6,early=1e6,residual=0;
    double high(const L &v){return v.cwiseAbs().maxCoeff();}
    void vertex(const Shape &a){
        angle=max(angle,a.peakAngle);maxwire=max(maxwire,high(a.wire));
        check(a.peakAngle<=corner+1e-9,"bend exceeds configured limit");
        check(a.local<=11+1e-9&&maxwire<=capacity+1e-9,"tendon");
        check(a.s>=0&&a.s<=394.000001,"rail");
    }
    double gap(const Shape &a){
        queries++;
        double h=60;
        for(int j=4;j>=0;j--)for(auto &o:geometry)h=o.distance(a.p[j],a.p[j+1],h);
        minimum=min(minimum,h);return h;
    }
    bool mid(const Shape &a,const Shape &b,const L &l0,const L &l1,int level){
        depth=max(depth,level);
        double speed=b.s-a.s,stroke=0;
        for(int j=0;j<5;j++){
            double turn=(a.q-b.q).segment<2>(2*j).norm();
            speed+=88*(5-j)*turn;
            stroke+=std::hypot(20.,16.)*turn;
        }
        Shape c(.5*(a.q+b.q),.5*(a.s+b.s));
        vertex(c);
        double d=gap(c)-speed*.5-1.e-8;
        double t=min({11-c.local,capacity-high(c.wire),rate-high(c.wire-l0),rate-high(c.wire-l1)})-stroke*.5-1.e-9;
        if(d>0&&t>=0){lower=min(lower,d);wirelower=min(wirelower,t);return true;}
        if(level>=32||queries>1200000)return false;
        bisected++;
        return mid(a,c,l0,l1,level+1)&&mid(c,b,l0,l1,level+1);
    }
    void edge(const Shape &a,const Shape &b,const L &start){
        edges++;vertex(a);vertex(b);
        check((a.q-b.q).norm()<=.4300001,"joint step");
        for(int j=0;j<5;j++)check((a.q-b.q).segment<2>(j*2).norm()<=.2600001,"section turn");
        check(b.s>=a.s-1.e-9&&b.s-a.s<=advance+1.e-7,"feed increment");
        check(high(b.wire-start)<=rate+1.e-6,"spool step");
        if(!mid(a,b,start,a.wire,0))unproved++;
    }
    void match(const Shape &a,const J &s){
        residual=max({residual,(a.p.back()-read<3>(s["tip"])).norm(),
                      std::abs(s["max_deg"].asDouble()-a.peakAngle*180/pi),
                      std::abs(s["peak_mm"].asDouble()-high(a.wire))});
    }
    J run(const J &u){
        const J& param=u["arm"];
        corner=param["angle"].asDouble()*pi/180;
        rate=param["movement"].asDouble();
        capacity=param["total"].asDouble();
        advance=param["step"].asDouble();
        check(corner>0&&corner<=25*pi/180&&rate>0&&rate<=12&&capacity>0&&capacity<=32&&advance>0&&advance<=22,"configuration");
        Shape last(Q::Zero(),0.);
        vertex(last);
        check(gap(last)>0,"initial overlap");
        if(u.isMember("path")){
            for(auto &s:u["path"]){
                Shape b(s);edge(last,b,last.wire);last=b;
            }
            check(last.p[5].y()>=310.,"construction goal missed");
        }else{
            for(auto &s:u["steps"]){
                auto &st=s["state"];
                check(std::abs(last.s-st["feed"].asDouble())<1e-9&&(last.q-read<10>(st["q"])).norm()<1e-9,"cannot join action");
                match(last,st);
                const L ref=last.wire;
                double sum=0,t=0,feed=last.s;L total=L::Zero();
                for(auto &e:s["execution"]){
                    Shape b(e["command"]);match(b,e["command"]);
                    double turn=0;
                    for(int j=0;j<5;j++)turn=max(turn,(b.q-last.q).segment<2>(2*j).norm());
                    t+=turn;sum+=(b.q-last.q).norm();total+=(b.wire-last.wire).cwiseAbs();
                    if(e.isMember("stop")){
                        Shape stop(e["stop"]);match(stop,e["stop"]);
                        double lo=e["safe_t"].asDouble(),hi=e["until_t"].asDouble();
                        check((stop.q-last.q-lo*(b.q-last.q)).norm()<1e-8,"incorrect contact fraction");
                        Shape z(last.q+hi*(b.q-last.q),last.s+hi*(b.s-last.s));
                        int obj=e["obj"].asInt(),k=e["link"].asInt();
                        hit=geometry.at(obj).distance(z.p[k],z.p[k+1],60.);
                        early=gap(stop);
                        if(e["uncertified"].asBool())unknown++;
                        else{obs++;check(hit<=1e-6,"contact was not independently located");}
                        // Do not claim a positive certificate arbitrarily
                        // close to an impact. Exclude the final 0.001% only
                        // on the already failed action and count that event.
                        double a=max(0.,lo-.00001);
                        Shape safe(last.q+a*(b.q-last.q),last.s+a*(b.s-last.s));
                        edge(last,safe,ref);last=stop;
                    }else{edge(last,b,ref);last=b;}
                }
                check(t<=.2600001&&sum<=.4300001&&high(total)<=rate+1.e-6,"cumulative step");
                check(last.s-feed<=advance+1.e-5,"carriage");
                if(s["execution"].size()>1)looks++;
            }
            check(std::abs(last.p[5].y()-u["summary"]["y"].asDouble())<1e-7,"end mismatch");
            if(u["summary"]["success"].asInt())check(last.p.back().y()>=310-1.e-8&&obs+unknown==0,"bad success");
        }
        check(residual<=.00001,"FK mismatch");
        J v;v["steps"]=edges;v["via"]=looks;v["evaluations"]=queries;v["bisected"]=bisected;
        v["depth"]=depth;v["uncertified"]=unknown;v["contact"]=obs;v["unproved"]=unproved;v["min_sample"]=minimum;
        v["lower_mm"]=edges?lower:minimum;v["slack"]=wirelower;v["max_deg"]=angle*180/pi;
        v["wire"]=maxwire;v["residual"]=residual;v["hit_gap"]=hit;v["stop_gap"]=early;
        return v;
    }
};
int main(){
    try{
        std::string line;Json::FastWriter out;
        while(std::getline(std::cin,line)){
            std::istringstream buf(line);J v;buf>>v;
            std::vector<Obstacle> o;for(auto &k:v["geom"])o.emplace_back(k);
            J r;
            for(auto &trial:v["items"])r.append(Audit{o}.run(trial));
            std::cout<<out.write(r)<<std::flush;
        }
    }catch(std::exception &e){std::cerr<<e.what()<<"\n";return 2;}
}

