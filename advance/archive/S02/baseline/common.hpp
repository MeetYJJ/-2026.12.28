#pragma once
#include <Eigen/Dense>
#include <Eigen/Geometry>
#include <json/json.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>

// All translations in mm, angles in radians, spatial twists in the base frame.
namespace nbv {
using V = Eigen::Vector3d;
using I = Eigen::Vector3i;
using M = Eigen::Matrix3d;
using Q = Eigen::Matrix<double,10,1>;
using J = Eigen::Matrix<double,6,10>;
using Twist = Eigen::Matrix<double,6,1>;
using JsonV = Json::Value;
using std::vector;
using std::string;
using Clock = std::chrono::steady_clock;
using Time = Clock::time_point;
constexpr double pi=3.14159265358979323846, deg=pi/180.0, inf=1e12;
inline double ms(Time a,Time b=Clock::now()) {return std::chrono::duration<double,std::milli>(b-a).count();}
inline double sat(double a,double lo=0,double hi=1) {return std::max(lo,std::min(hi,a));}
template<int N> Eigen::Matrix<double,N,1> readVec(const JsonV &x) {
    if(!x.isArray()||x.size()!=N) throw std::runtime_error("wrong vector length: "+x.toStyledString());
    Eigen::Matrix<double,N,1> y;
    for(int i=0;i<N;i++) y[i]=x[i].asDouble();
    return y;
}
template<class T> JsonV arr(const T &a) {
    JsonV y(Json::arrayValue);
    for(int i=0;i<int(a.size());i++) y.append(a[i]);
    return y;
}
inline JsonV jsonFile(const string &path) {
    std::ifstream is(path);
    if (!is) throw std::runtime_error("cannot open "+path);
    JsonV out; is>>out; return out;
}
inline void merge(JsonV &x,const JsonV &patch) {
    for(auto k:patch.getMemberNames()){
        if(patch[k].isObject()) merge(x[k],patch[k]); else x[k]=patch[k];
    }
}
struct Rng {
    std::mt19937_64 engine;
    std::normal_distribution<double> normal;
    explicit Rng(uint64_t seed):engine(seed){}
    double uniform(){return std::generate_canonical<double,53>(engine);}
    double gaussian(){return normal(engine);}
    Q noise(){Q q; for(int j=0;j<10;j++)q[j]=gaussian(); return q;}
};
inline M rx(double a){return Eigen::AngleAxisd(a,V::UnitX()).toRotationMatrix();}
inline M ry(double a){return Eigen::AngleAxisd(a,V::UnitY()).toRotationMatrix();}
inline M rz(double a){return Eigen::AngleAxisd(a,V::UnitZ()).toRotationMatrix();}
inline V rotlog(const M &r){
    Eigen::AngleAxisd a(r);
    return a.axis()*a.angle();
}
struct Pose {
    V p=V::Zero();
    M R=M::Identity();
    V front()const{return R.col(1);}
    JsonV json() const {JsonV v; v["p"]=arr(p);v["f"]=arr(front());v["up"]=arr(R.col(2));return v;}
};
inline M look(const V &f){
    M r;
    r.col(1)=f.normalized();
    V up=std::abs(r(2,1))>0.995?V::UnitY():V::UnitZ();
    r.col(0)=r.col(1).cross(up).normalized();
    r.col(2)=r.col(0).cross(r.col(1));
    return r;
}
inline double angle(const Pose &a,const Pose &b){
    return std::acos(sat(((a.R.transpose()*b.R).trace()-1)*0.5,-1,1));
}
inline double axisAngle(const Pose &a,const Pose &b){return std::acos(sat(a.front().dot(b.front()),-1,1));}
inline Twist error(const Pose &a,const Pose &b,double scale){
    Twist e;
    e.head<3>()=(b.p-a.p)/scale;
    e.tail<3>()=rotlog(b.R*a.R.transpose());
    return e;
}
inline Q dls(const J &j,const Twist &e,double lambda){
    Eigen::Matrix<double,6,6> h=j*j.transpose();
    h.diagonal().array()+=lambda*lambda;
    return j.transpose()*h.ldlt().solve(e);
}
struct Camera {
    int w,h;
    double tx,tz,near,far,noise,drop;
    vector<V> rays;
    explicit Camera(const JsonV &s):w(s["width"].asInt()),h(s["height"].asInt()),
        tx(s["tan_x"].asDouble()),tz(s["tan_z"].asDouble()),
        near(s["near"].asDouble()),far(s["far"].asDouble()),
        noise(s["noise_mm"].asDouble()),drop(s["dropout"].asDouble()){
        if(w<1||h<1||tx<=0||tz<=0||near<0||far<=near) throw std::runtime_error("bad intrinsics");
        rays=grid(w,h);
    }
    vector<V> grid(int u,int v)const{
        vector<V> dirs;
        for(int j=0;j<v;j++)for(int i=0;i<u;i++)
            dirs.push_back(V(tx*((2.*i+1)/u-1),1,tz*(1-(2.*j+1)/v)).normalized());
        return dirs;
    }
};
struct ROI {
    V lo,hi;
    V center()const{return .5*(lo+hi);}
    bool contains(const V &v)const{return (v.array()>=lo.array()).all()&&(v.array()<hi.array()).all();}
    explicit ROI(const JsonV &r):lo(readVec<3>(r[0])),hi(readVec<3>(r[1])){}
    ROI(V l,V h):lo(l),hi(h){}
};
} // namespace nbv
