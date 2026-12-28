#pragma once
#include "arm.hpp"
#include <functional>
#include <unordered_map>
#include <iomanip>
#include <sstream>
// Planning units: mm, rad. xz are transverse, +Y is the insertion axis.
namespace snake {
using namespace nbv;
using W=Eigen::Vector2d;
using L20=Eigen::Matrix<double,20,1>;
inline W side(const V &v){return W(v.x(),v.z());}
inline V up3(const W &u,double y=0){return V(u.x(),y,u.y());}
inline W unit2(double t){return W(std::cos(t),std::sin(t));}
inline W cap(const W &u,double r){return u*(r/std::max(r,u.norm()));}
template<class T> double peak(const T &v){return v.cwiseAbs().maxCoeff();}
inline double edgeTurn(const Q &x){double a=0;for(int j=0;j<10;j+=2)a=std::max(a,x.segment<2>(j).norm());return a;}
inline double maxBend(const Q &q){
    double m=1;
    for(int j=0;j<10;j+=2)m=std::min(m,std::cos(q[j])*std::cos(q[j+1]));
    return std::acos(sat(m,-1,1));
}
struct Model;
struct Node {
    Q q;
    double s;
    State st;
    L20 l;
    double local;
    JsonV json(bool detail=false)const{
        JsonV v;
        v["q"]=arr(q); v["feed"]=s; v["tip"]=arr(st.tip.p);v["cam"]=st.cam.json();
        v["max_deg"]=maxBend(q)/deg; v["peak_mm"]=peak(l);
        if(detail){for(auto &x:st.p)v["line"].append(arr(x));v["cable"]=arr(l);}
        return v;
    }
};
enum Reason {OK,ANGLE,TRAVEL,SLEW,TENSION_PATH,CHANGE,STROKE,SELF,REAR,OBS_END,OBS_PATH,REPEAT,NO_VALUE,NREASON};
inline string label(Reason r){
    static const char* key[]={"ok","bend","spool","spool_step","cable_path","joint_step","guide","self","feed","known_end","known_path","duplicate","invalid"};
    return key[int(r)];
}
struct Model {
    Arm arm;
    Camera cam;
    ROI roi;
    double stagger,spool,slew,feedCap,step,stepCap,goal,turn,move,eps,spacing,margin;
    int budget,bridges;
    std::array<V,20> in,out;
    double lip;
    explicit Model(const JsonV &c):arm(c["arm"]),cam(c["sensor"]),roi(c["task"]["roi"]){
        auto &b=c["arm"],&t=c["task"];
        stagger=b["stagger_rad"].asDouble();spool=b["spool_mm"].asDouble();slew=b["spool_move_mm"].asDouble();
        feedCap=t["carriage_mm"].asDouble();step=t["step_mm"].asDouble();stepCap=t["max_action_feed"].asDouble();goal=t["goal_y"].asDouble();
        turn=t["max_turn_rad"].asDouble();move=t["max_norm_rad"].asDouble();eps=t["uncertified_mm"].asDouble();
        budget=t["frames"].asInt(); bridges=t["bridges"].asInt();
        spacing=t["cloud_spacing"].asDouble(); margin=t["map_margin"].asDouble();
        if(std::abs(5*arm.L+2*arm.r)>500+1e-9||std::abs(arm.r-30)>1e-9||arm.maxB>25*deg+1e-12||
           (arm.hand-arm.mount.col(1)*arm.cr).norm()+arm.cr>arm.r+1e-9||
           std::abs(arm.hand.norm()-arm.r)>1e-9||arm.h*2>=arm.L||arm.guide>=arm.r||
           (arm.hand-arm.r*arm.mount.col(1)).norm()>1e-8||
           step<1||step>stepCap||eps<=0||turn<=0||budget<1||spacing<=0||
           cam.noise!=0||cam.drop!=0||cam.near!=0||arm.L<=2*arm.r||spool<=0||slew<=0)
            throw std::runtime_error("model exceeds envelope or outside tested sensor/drive assumptions");
        for(int i=0;i<20;i++){
            const V g=up3(arm.guide*unit2((i/4-2)*stagger+(i%4)*pi/2));
            in[i]=g-V::UnitY()*arm.h;out[i]=g+V::UnitY()*arm.h;
        }
        lip=out[0].norm();
    }
    Arm at(double s)const{Arm a=arm; a.base.y()+=s;return a;}
    // Four antagonistic cables terminate per link. The free spans across
    // each proximal joint change length. Inter-guide spans on one link cancel.
    L20 tendons(const State &st,double &local)const{
        L20 outlen;
        local=0;
        for(int i=0;i<20;i++){
            double l=0;
            for(int j=0;j<=i/4;j++){
                double e=(st.relative[j]*out[i]-in[i]).norm()-2*arm.h;
                l+=e; local=std::max(local,std::abs(e));
            }
            outlen[i]=l;
        }
        return outlen;
    }
    Node node(const Q &q=Q::Zero(),double s=0)const{
        Node x; x.q=q; x.s=s; x.st=at(s).fk(q); x.l=tendons(x.st,x.local); return x;
    }
    Node interp(const Node &a,const Node &b,double f)const{return node(a.q+f*(b.q-a.q),a.s+f*(b.s-a.s));}
    Reason stop(const Q &q)const{
        if(!q.allFinite()||peak(q)>arm.maxB+1e-11||maxBend(q)>arm.maxB+1e-11)return ANGLE;
        return OK;
    }
    Reason check(const Node &x)const{
        if(!std::isfinite(x.s)||x.s< -1e-9||x.s>feedCap+1e-9)return REAR;
        if(stop(x.q)!=OK)return ANGLE;
        if(x.local>arm.stroke+1e-10)return STROKE;
        if(peak(x.l)>spool+1e-10)return TRAVEL;
        // Kept explicit also for a camera contained in the last capsule.
        for(int i=0;i<4;i++)for(int k=i+2;k<6;k++){
            auto &u=x.st.body[i],&v=x.st.body[k];
            if(segment2(u.a,u.b,v.a,v.b)<=std::pow(u.r+v.r,2))return SELF;
        }
        return OK;
    }
    // For each span, |d ell| <= norm(out) * (|da|+|db|).
    // Refine only when a worst-case bound cannot certify the interval.
    bool cables(const Node &a,const Node &b,const L20 &initial,int depth=0)const{
        double slack=std::min({arm.stroke-std::max(a.local,b.local),spool-std::max(peak(a.l),peak(b.l)),
                               slew-std::max(peak(a.l-initial),peak(b.l-initial))});
        if(slack< -1e-10)return false;
        if(slack>=(b.q-a.q).cwiseAbs().sum()*lip*.5)return true;
        if(depth>=18)return false;
        Node mid=interp(a,b,.5);
        return cables(a,mid,initial,depth+1)&&cables(mid,b,initial,depth+1);
    }
    Reason edge(const Node &a,const Node &b)const{
        if(b.s<a.s-1e-9||b.s>a.s+stepCap+1e-9)return REAR;
        if(edgeTurn(b.q-a.q)>turn+1e-10||(b.q-a.q).norm()>move+1e-10)return CHANGE;
        if(peak(b.l-a.l)>slew+1e-10)return SLEW;
        auto r=check(b);
        if(r!=OK)return r;
        // Joint bend is bounded on the entire linear interpolation by
        // concavity of log cos a + log cos b in the allowed angle box.
        if(!cables(a,b,a.l))return TENSION_PATH;
        return OK;
    }
    // For a linear interpolation of angles, each time derivative of a
    // rotation contributes at most |dq|. A chord departs from the true
    // curve by <= sup ||x''||/8. Linear base motion adds no curvature.
    double chordError(const Node &a,const Node &b)const{
        double w=0,h=0;
        for(int i=0;i<10;i+=2){
            w+=std::abs(a.q[i]-b.q[i])+std::abs(a.q[i+1]-b.q[i+1]);
            h+=w*w;
        }
        return arm.L*h/8;
    }
    double cover(const Node &a,const Node &b)const{
        double d=0;for(int i=0;i<6;i++)d=std::max(d,(a.st.p[i]-b.st.p[i]).squaredNorm());
        return std::sqrt(d)*.5+chordError(a,b);
    }
};
struct WitnessPoint {
    double d=inf;
    int link=-1,obj=-1;
};
// Distance oracle here is either measured points or the separate execution
// monitor. A non-positive gap stops the action. An interval too close to
// certify is explicitly distinguished from a detected contact.
struct Audit {
    bool pass=true,uncertain=false;
    double last=1,first=1,min_sample=inf,lower=inf;
    int link=-1,obj=-1,eval=0;
};
template<class Space> struct Sweep {
    const Model &m;
    const Space &obs;
    Audit a;
    double tol;
    double margin;
    bool firstHit;
    WitnessPoint measure(const Node &x){
        auto z=obs.gap(x);z.d-=margin;
        a.min_sample=std::min(a.min_sample,z.d); a.eval++;
        return z;
    }
    bool rec(const Node &x,const Node &y,const WitnessPoint &l,const WitnessPoint &r,double t,double u,int depth){
        double b=m.cover(x,y), lo=std::min(l.d,r.d)-b;
        if(lo>0){a.lower=std::min(a.lower,lo);return true;}
        if(l.d<=0||(!firstHit&&r.d<=0)||b<=tol||depth>=32||a.eval>50000){
            auto &v=l.d<=r.d?l:r;
            if(!a.uncertain){
                a.last=t;a.first=u;a.link=v.link;a.obj=v.obj;
            }
            a.lower=std::min(a.lower,lo);
            if(v.d<=0){
                a.first=l.d<=0?t:u; a.uncertain=false; a.link=v.link;a.obj=v.obj;
                return false;
            }
            // Preserve the first uncertified point. Continue on the right
            // for a positive witness of actual penetration, if any.
            a.uncertain=true;
            return firstHit&&a.eval<=50000;
        }
        auto z=m.interp(x,y,.5);auto w=measure(z);
        return rec(x,z,l,w,t,(t+u)/2,depth+1)&&rec(z,y,w,r,(t+u)/2,u,depth+1);
    }
    Audit operator()(const Node &x,const Node &y){
        auto l=measure(x),r=measure(y); a.pass=rec(x,y,l,r,0,1,0)&&!a.uncertain;
        return a;
    }
};
template<class Space> Audit sweep(const Model &m,const Space &obs,const Node &a,const Node &b,double margin=0,double tol=-1,bool first=true){
    return Sweep<Space>{m,obs,{},tol<0?m.eps:tol,margin,first}(a,b);
}
} // namespace snake
