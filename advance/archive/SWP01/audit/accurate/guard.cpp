// A second implementation of the geometry of the continuous backbone.
// No includes from a simulator. Positive bounds use support planes of
// convex solids and extrema of a projected analytic arc, not a chord gap.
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
constexpr double corner=25*pi/180;
using std::max;
using std::min;
using std::abs;
void check(bool good,const char*name){if(!good)throw std::runtime_error(name);}
template<int n>Eigen::Matrix<double,n,1> read(const J &z){
    Eigen::Matrix<double,n,1> p;check(z.size()==n,"dimension");
    for(int i=0;i<n;i++)p[i]=z[i].asDouble();
    return p;
}
double sinc(double a){return abs(a)<1.e-6?1.-a*a/6.:std::sin(a)/a;}
struct Section {
    D start,end,initial,normal,terminal;
    double w;
    D point(double t)const{
        // Chord length times tangent at the half angle.
        double a=t*w*.5;
        return start+(88*t*sinc(a))*(std::cos(a)*initial+std::sin(a)*normal);
    }
    D tangent(double t)const{
        return std::cos(t*w)*initial+std::sin(t*w)*normal;
    }
    double extremum(const D &n,double l,double r,const D &a,const D &b)const{
        // Unit parameter t. There is at most one stationary point on a
        // subarc of length < pi radians unless the projection is constant.
        double x=n.dot(initial),y=n.dot(normal);
        double left=(l==0?x:n.dot(tangent(l)));
        double right=(r==1?n.dot(terminal):n.dot(tangent(r)));
        if(left<0&&right>0&&w>1.e-14){
            double t=std::atan2(-x,y)/w;
            return std::clamp(t,l,r);
        }
        return n.dot(a-b)<=0?l:r;
    }
};
struct Shape {
    Q q;double s,local=0,peak=0;
    std::array<Section,5> sec;
    L wire=L::Zero();
    D eye,tip,axis,up;
    explicit Shape(const J &v):Shape(read<10>(v["q"]),v["feed"].asDouble()){}
    Shape(Q x,double amount):q(x),s(amount){
        check(q.allFinite()&&std::isfinite(s),"NaN");
        Eigen::Quaterniond base=Eigen::Quaterniond::Identity();
        tip=D(0.,s-470.,0.);
        for(int j=0;j<5;j++){
            D w(q[2*j+1],0,q[2*j]);double angle=w.norm();
            D ax=angle==0?D(0,0,1):D(w/angle);
            auto &a=sec[j];
            a.w=angle;a.start=tip;a.initial=base*D::UnitY();
            a.normal=base*(ax.cross(D::UnitY()));
            peak=max(peak,angle);
            const D mid=base*(Eigen::AngleAxisd(.5*angle,ax)*D::UnitY());
            tip+=88*sinc(.5*angle)*mid;a.end=tip;
            auto next=base*Eigen::AngleAxisd(angle,ax);
            a.terminal=next*D::UnitY();
            if(angle>0){
                // Integral of the parallel-curve speed. This uses the
                // component of the guide offset in the bending plane.
                static const auto offsets=[](){
                    std::array<D,20> out;
                    for(int i=0;i<20;i++){
                        double phi=pi*((i%4)*.5+(i/4-2)/20.);
                        out[i]=D(20*std::cos(phi),0,20*std::sin(phi));
                    }
                    return out;
                }();
                D n=ax.cross(D::UnitY());
                for(int i=4*j;i<20;i++){
                    double change=-angle*n.dot(offsets[i]);
                    local=max(local,abs(change));wire[i]+=change;
                }
            }
            base=next;
        }
        axis=base*D::UnitY();up=base*D::UnitZ();eye=tip+30*axis;
    }
};
struct Solid {
    D o,h,a,u,lo,hi;
    double radius,length;
    M B;
    explicit Solid(const J &r):o(read<3>(r["c"])),h(read<3>(r["h"])),radius(r["radius"].asDouble()){
        for(int i=0;i<3;i++)B.row(i)=read<3>(r["r"][i]).transpose();
        if(radius){
            a=h-o;length=a.norm();u=length?D(a/length):D::UnitX();
            lo=o.cwiseMin(h);hi=o.cwiseMax(h);
        }else{
            a=B.transpose().cwiseAbs()*h;lo=o-a;hi=o+a;
        }
    }
    D vector(D x)const{
        if(radius){
            D r=x-o;return r-u*std::clamp(u.dot(r),0.,length);
        }
        D y=B*(x-o);return B.transpose()*(y-y.cwiseMax(-h).cwiseMin(h));
    }
    // A support function is exact even when the chosen separating normal
    // is approximate. No projection residual can cause a false pass.
    double support(D n)const{
        return radius?max(o.dot(n),h.dot(n)) : o.dot(n)+h.dot((B*n).cwiseAbs());
    }
    double direct(D p)const{return vector(p).norm()-radius-30.;}
    double chord_min(D a,D b)const{
        D v=b-a;
        if(vector(a).dot(v)>=0.)return 0;
        if(vector(b).dot(v)<=0.)return 1;
        double l=0,r=1;
        for(int i=0;i<15;i++){
            double m=.5*(l+r);
            if(vector(a+m*v).dot(v)<0)l=m;else r=m;
        }
        return .5*(l+r);
    }
    // Either the whole interval has a strict separation proof, or return
    // false. Spatial refinement is independent from the time subdivision.
    bool separate(const Section &q,double l,double r,D a,D b,double delta,double &slack,int level=0)const{
        double k=chord_min(a,b);
        D v=vector(a+k*(b-a));
        double distance=v.norm();
        const double barrier=30+radius+delta;
        if(distance>1.e-10){
            v/=distance;
            double t=q.extremum(v,l,r,a,b);
            D p=t==l?a:(t==r?b:q.point(t));
            double d=p.dot(v)-support(v)-barrier;
            if(d>1.e-8){slack=min(slack,d-1.e-8);return true;}
        }
        // A real arc point at distance <= barrier precludes a positive
        // spatial proof at this temporal resolution.
        D point=q.point(l+k*(r-l));
        if(vector(point).norm()<=barrier+1.e-8||level>=16)return false;
        double m=.5*(l+r);D e=q.point(m);
        return separate(q,l,m,a,e,delta,slack,level+1)&&separate(q,m,r,e,b,delta,slack,level+1);
    }
    // Enumerate intervals until support-plane lower bounds close the gap
    // to an evaluated upper bound. No unimodality of arc-to-solid distance.
    J refine(const Section &q)const{
        constexpr double pad=1.e-10, eps=8.e-10;
        double p=0.,high=1.e9,low=1.e9;
        int eval=0,depth=0;
        auto sample=[&](double t){
            ++eval;
            double val=direct(q.point(t))+pad;
            if(val<high){high=val;p=t;}
        };
        sample(0.);sample(1.);
        auto sub=[&](auto &self,double l,double r,const D &a,const D &b,int level)->void{
            check(level<=38&&eval<=1000000,"arc extremum unresolved");
            depth=max(depth,level);
            // Any nonzero normal yields a valid support bound. A poor
            // estimate only adds work. The extremum is on the true arc.
            double frac=chord_min(a,b);
            D line=a+frac*(b-a),v=vector(line);
            double u=l+frac*(r-l);
            sample(u);
            double lower=-radius-30.-pad;
            if(v.norm()>1.e-12){
                v.normalize();
                double x=q.extremum(v,l,r,a,b);
                lower=max(lower,v.dot(q.point(x))-support(v)-radius-30.-pad);
                sample(x);
            }
            if(lower>=high-eps){low=min(low,lower);return;}
            double m=.5*(l+r);D z=q.point(m);
            self(self,l,m,a,z,level+1);
            self(self,m,r,z,b,level+1);
        };
        sub(sub,0.,1.,q.start,q.end,0);
        check(low<=high&&high-low<=eps+1.e-11,"invalid witness gap");
        J out;out["contact_low"]=low;out["contact_high"]=high;out["contact_pos"]=p;
        out["contact_evaluations"]=eval;out["contact_depth"]=depth;
        out["old_distance"]=witness(q);out["old_missed"]=out["old_distance"].asDouble()>1.e-6;
        return out;
    }

    double witness(const Section &q)const{
        // For a failed edge only. Minimize true arc-to-object distance on
        // eight pieces. This is an upper bound, never a safety test.
        double result=min(direct(q.start),direct(q.end));
        for(int j=0;j<8;j++){
            double l=j/8.,r=(j+1)/8.;
            for(int i=0;i<52;i++){
                double x=(2*l+r)/3.,y=(l+2*r)/3.;
                if(direct(q.point(x))<direct(q.point(y)))r=y;else l=x;
            }
            result=min(result,direct(q.point(.5*(l+r))));
        }
        return result;
    }
};

struct Audit {
    const std::vector<Solid> &geometry;
    J refinement;
    int edges=0,via=0,probes=0,unproved=0,hits=0,failed=0,depth=0,stops=0;
    double fk=0.,wireerr=0.,angleerr=0.,axiserr=0.,eyeerr=0.,maxbend=0,maxwire=0.,lower=1.e5,hit=1.e5;
    static double mag(const L &v){return v.cwiseAbs().maxCoeff();}
    void vertex(const Shape &s){
        maxbend=max(maxbend,s.peak);maxwire=max(maxwire,mag(s.wire));
        check(maxbend<=corner+1.e-9&&maxwire<=16.000001&&s.local<=11.000001,"vertex limit");
        check(s.s>=-1.e-8&&s.s<=394.000001,"invalid support location");
    }
    void match(const Shape &s,const J &state){
        vertex(s);
        if(!state.isMember("tip"))return;
        fk=max(fk,(read<3>(state["tip"])-s.tip).norm());
        eyeerr=max(eyeerr,(read<3>(state["cam"]["p"])-s.eye).norm());
        axiserr=max({axiserr,(read<3>(state["cam"]["f"])-s.axis).norm(),(read<3>(state["cam"]["up"])-s.up).norm()});
        wireerr=max(wireerr,abs(state["peak_mm"].asDouble()-mag(s.wire)));
        angleerr=max(angleerr,abs(state["max_deg"].asDouble()-s.peak*180./pi));
    }
    bool sweep(const Shape &a,const Shape &b,int level){
        if(level>34||probes>1000000)return false;
        probes++;depth=max(depth,level);
        Shape c(.5*(a.q+b.q),.5*(a.s+b.s));
        bool ok=true;
        double err=0.,sum=abs(a.s-b.s),least=50.;
        for(int j=0;j<5&&ok;j++){
            // Tighter midpoint bound for a rotating backbone. At arclength
            // x within section j, the influence of dq_j is <= x/L.
            double w=(a.q-b.q).segment<2>(2*j).norm();
            sum+=88*(err+.5*w);err+=w;
            double bound=sum*.5;
            auto &s=c.sec[j];
            double sigma=88.*s.w/8.+1.e-8;
            D lo=s.start.cwiseMin(s.end),hi=s.start.cwiseMax(s.end);
            for(auto &o:geometry){
                double h=(lo-o.hi).cwiseMax(o.lo-hi).maxCoeff()-sigma-o.radius-30-bound;
                if(h>1.e-8){least=min(least,h-1.e-8);continue;}
                if(!o.separate(s,0,1,s.start,s.end,bound,least)){ok=false;break;}
            }
        }
        if(ok){lower=min(lower,least);return true;}
        return sweep(a,c,level+1)&&sweep(c,b,level+1);
    }
    void edge(const Shape &a,const Shape &b){
        vertex(b);edges++;
        check((a.q-b.q).norm()<=.4300001,"step norm");
        for(int j=0;j<5;j++)check((a.q-b.q).segment<2>(2*j).norm()<=.2600001,"step bend");
        check(b.s-a.s>=-1.e-8&&b.s-a.s<=22.000001,"feed");
        check(mag(a.wire-b.wire)<=7.000001,"tendon increment");
        if(!sweep(a,b,0))unproved++;
    }
    J run(const J &u){
        Shape last(Q::Zero(),0.);
        vertex(last);check(sweep(last,last,0),"initial overlap");
        if(u.isMember("path")){
            int moves=0;
            for(auto &k:u["path"]){
                Shape b(k);match(b,k);
                if(b.s!=last.s||(last.q-b.q).norm()>0){edge(last,b);moves++;}
                last=b;
            }
            check(last.tip.y()>=310.-1.e-8&&moves<=25,"certificate missing terminal depth");
        }else{
            for(auto &t:u["steps"]){
                auto &s=t["state"];match(last,s);
                check((read<10>(s["q"])-last.q).norm()<=1.e-8&&abs(s["feed"].asDouble()-last.s)<=1.e-8,"sequence mismatch");
                double norm=0.,turn=0.,start=last.s;L movement=L::Zero();
                if(t["execution"].size()>1)via++;
                for(auto &r:t["execution"]){
                    Shape goal(r["command"]);match(goal,r["command"]);
                    norm+=(goal.q-last.q).norm();double part=0.;
                    for(int j=0;j<5;j++)part=max(part,(goal.q-last.q).segment<2>(2*j).norm());
                    turn+=part;movement+=(goal.wire-last.wire).cwiseAbs();
                    if(!r.isMember("stop")){
                        edge(last,goal);last=goal;
                    }else{
                        stops++;
                        const double a=r["safe_t"].asDouble(),b=r["until_t"].asDouble();
                        check(a>=0.&&a<=b+1.e-10&&b<=1.00000001,"invalid failure interval");
                        Shape z(r["stop"]);match(z,r["stop"]);
                        check((z.q-last.q-a*(goal.q-last.q)).norm()<1.e-8&&abs(z.s-last.s-a*(goal.s-last.s))<1.e-8,"wrong stop");
                        if(r["uncertified"].asBool())failed++;
                        else{
                            hits++;
                            Shape v(last.q+b*(goal.q-last.q),last.s+b*(goal.s-last.s));
                            refinement=geometry.at(r["obj"].asInt()).refine(v.sec.at(r["link"].asInt()));
                            hit=refinement["contact_high"].asDouble();
                            check(hit<=1.e-6,"reported contact has no witness");
                        }
                        // The last 0.001% is exempt only on a failed move.
                        double pre=max(0.,a-.00001);
                        Shape before(last.q+pre*(goal.q-last.q),last.s+pre*(goal.s-last.s));
                        edge(last,before);last=z;
                    }
                }
                check(norm<=.4300001&&turn<=.2600001&&mag(movement)<=7.000001&&last.s-start<=22.000001,"aggregate movement");
            }
            check(abs(u["summary"]["y"].asDouble()-last.tip.y())<1.e-7,"terminal depth");
            if(u["summary"]["success"].asInt())check(stops==0&&last.tip.y()>=310.-1.e-8,"bad success");
        }
        check(max({fk,wireerr,angleerr,axiserr,eyeerr})<=1.e-7,"PCC forward mismatch");
        J v=refinement;
        v["steps"]=edges;v["via"]=via;v["probes"]=probes;v["depth"]=depth;
        v["contact"]=hits;v["uncertified"]=failed;v["unproved"]=unproved;
        v["lower_mm"]=lower;v["bend_deg"]=maxbend*180/pi;v["wire"]=maxwire;
        v["center_error"]=fk;v["wire_error"]=wireerr;v["bend_error"]=angleerr;
        v["eye_error"]=eyeerr;v["axis_error"]=axiserr;v["hit_gap"]=hit;
        return v;
    }
};
int main(){
    try{
        std::string line;Json::FastWriter out;
        while(std::getline(std::cin,line)){
            std::istringstream buf(line);J v;buf>>v;
            std::vector<Solid> o;for(auto &k:v["geom"])o.emplace_back(k);
            J r;
            for(auto &trial:v["items"])r.append(Audit{o}.run(trial));
            std::cout<<out.write(r)<<std::flush;
        }
    }catch(std::exception &e){std::cerr<<e.what()<<"\n";return 2;}
}

