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

// q[2j],q[2j+1] are rotation-vector components in the local z,x
// directions. This is a separate kinematic sensitivity model only.
inline double maxBend(const Q &q){return edgeTurn(q);}
struct Arc {
    V origin,u,n;
    double length,theta;
    V at(double fraction)const{
        const double z=theta*fraction;
        if(theta<1e-10)return origin+length*fraction*(u+.5*z*n);
        const double h=std::sin(z*.5);
        return origin+(length/theta)*(std::sin(z)*u+2*h*h*n);
    }
    double sag()const{return length*theta/8.;}
};
inline M noTwist(const W &v,V &normal){
    double theta=v.norm();normal=theta==0?V::UnitX():V(-v.x()/theta,0.,v.y()/theta);
    const V tangent=V::UnitY();
    return M::Identity()+std::sin(theta)*(normal*tangent.transpose()-tangent*normal.transpose())+
           (std::cos(theta)-1)*(normal*normal.transpose()+tangent*tangent.transpose());
}
struct WitnessPoint {
    double d=inf;
    int link=-1,obj=-1;
    bool unresolved=false;
};
// Distance brush. A distance over a chord brackets the arc distance by
// ±sag. Only a nonpositive upper bound is a proved collision.
template<class Dist> inline void arcGap(const Arc &arc,const V &a,const V &b,
       int section,double radius,WitnessPoint &best,const Dist &distance,
       double sg,double t=0.,double span=1.){
    int id=-1;
    double raw=distance(a,b,best.d+radius+sg,id)-radius;
    double low=raw-sg;
    if(id<0||low>=best.d)return;
    if(low>1.5 || (sg<.025 && (low>0.||raw+sg<=0.)) || sg<=1.e-10){
        best={low,section,id,low<=0.&&raw+sg>0.};
        return;
    }
    V mid=arc.at(t+span*.5);
    arcGap(arc,a,mid,section,radius,best,distance,sg*.25,t,.5*span);
    arcGap(arc,mid,b,section,radius,best,distance,sg*.25,t+.5*span,.5*span);
}

}
#include "linear.hpp"
namespace snake {
struct Model;
struct Node {
    std::array<Arc,5> arc;
    Q q;
    double s;
    State st;
    L20 l;
    double local;
    JsonV json(bool detail=false)const{
        JsonV v;
        v["q"]=arr(q); v["feed"]=s; v["tip"]=arr(st.tip.p);v["cam"]=st.cam.json();
        v["max_deg"]=maxBend(q)/deg; v["peak_mm"]=peak(l);
        if(detail){
            for(auto &s:arc)for(int k=0;k<12;k++)v["arc"].append(arr(s.at(k/12.)));
            v["arc"].append(arr(st.p[5]));
            for(auto &x:st.p)v["line"].append(arr(x));
            v["cable"]=arr(l);}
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
    int budget,bridges;bool smoothed=false; FitWeights fit;
    std::array<V,20> in,out;
    double lip;
    explicit Model(const JsonV &c):arm(c["arm"]),cam(c["sensor"]),roi(c["task"]["roi"]){
        auto &b=c["arm"],&t=c["task"];
        stagger=b["stagger_rad"].asDouble();spool=b["spool_mm"].asDouble();slew=b["spool_move_mm"].asDouble();
        feedCap=t["carriage_mm"].asDouble();step=t["step_mm"].asDouble();stepCap=t["max_action_feed"].asDouble();goal=t["goal_y"].asDouble();
        turn=t["max_turn_rad"].asDouble();move=t["max_norm_rad"].asDouble();eps=t["uncertified_mm"].asDouble();
        budget=t["frames"].asInt(); bridges=t["bridges"].asInt();
        fit.init(t,arm.L);
        smoothed=t.get("smooth_follow",false).asBool();spacing=t["cloud_spacing"].asDouble(); margin=t["map_margin"].asDouble();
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
    L20 tendons(const Q &q,double &local)const{
        L20 z;local=0;
        for(int i=0;i<20;i++){
            double sum=0;
            for(int j=0;j<=i/4;j++){
                double v=in[i].x()*q[2*j]-in[i].z()*q[2*j+1];
                local=std::max(local,std::abs(v));sum+=v;
            }
            z[i]=sum;
        }
        return z;
    }
    Node node(const Q &q=Q::Zero(),double s=0)const{
        Node x; x.q=q;x.s=s;x.l=tendons(q,x.local);
        auto &st=x.st;st.p[0]=arm.base+s*V::UnitY();
        M rot=M::Identity();
        for(int j=0;j<5;j++){
            W v=q.segment<2>(2*j);
            V n;st.relative[j]=noTwist(v,n);
            // The following two axes describe the local material frame.
            // No universal-joint Jacobian is used by this program.
            st.axes[2*j]=rot.col(2);st.axes[2*j+1]=rot.col(0);
            Arc &s=x.arc[j];
            s={st.p[j],rot.col(1),rot*n,arm.L,v.norm()};
            st.p[j+1]=s.at(1.);
            st.body[j]={st.p[j],st.p[j+1],arm.r};
            rot=rot*st.relative[j];
        }
        st.tip={st.p.back(),rot};
        st.cam={st.tip.p+rot*arm.hand,rot*arm.mount};
        V center=st.cam.p-arm.cr*st.cam.front();
        st.body[5]={center,center,arm.cr};return x;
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
        // Nonadjacent sections cannot meet. The tangent rotates by at
        // most 25 degrees per 88 mm. The projective proof also covers
        // every intermediate material point of each arc.
        for(int i=0;i<3;i++)for(int j=i+2;j<5;j++){
            auto &a=x.st.body[i],&b=x.st.body[j];
            const double rad=2*arm.r+x.arc[i].sag()+x.arc[j].sag();
            if(segment2(a.a,a.b,b.a,b.b)<=rad*rad)return SELF;
        }
        return OK;
    }
    // Cable spans are affine, norms and absolute values are convex.
    bool cables(const Node &a,const Node &b,const L20 &initial)const{
        return std::max({peak(a.l-initial),peak(b.l-initial)})<=slew+1e-10;
    }
    Reason edge(const Node &a,const Node &b)const{
        if(b.s<a.s-1e-9||b.s>a.s+stepCap+1e-9)return REAR;
        if(edgeTurn(b.q-a.q)>turn+1e-10||(b.q-a.q).norm()>move+1e-10)return CHANGE;
        if(peak(b.l-a.l)>slew+1e-10)return SLEW;
        return check(b);
    }
    double cover(const Node &a,const Node &b)const{
        // Bound material-point speed on a linear q,s path. Rotation
        // exponential has norm of derivative <= norm of angular change.
        double sum=0,d=std::abs(a.s-b.s);
        for(int j=0;j<5;j++){
            sum+=(a.q-b.q).segment<2>(2*j).norm();
            d+=sum*arm.L;
        }
        return d*.5;
    }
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
                a.first=l.d<=0?t:u; a.uncertain=v.unresolved; a.link=v.link;a.obj=v.obj;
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
