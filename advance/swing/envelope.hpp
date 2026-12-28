#pragma once
#include "../relay/mixed.hpp"
namespace snake {
namespace chamber {
using aperture::Row;
// A sufficient test against the measured support *lower* bounds only.
// A failed inner test does not certify a collision in the world.
inline double room(const aperture::Sections<30> &s){
    double least=inf;
    for(int k=0;k<30;++k){
        double r=30.*std::sqrt(1.+.16*.16)+2.62+.16*(7.+k);
        least=std::min(least,*std::min_element(s.lower[k].begin(),s.lower[k].end())-r);
    }
    return least;
}
struct Envelope {
    const Model &m;
    Row h;
    double low;
    int tried=0,denied=0,first=-1,firstRank=-1,cells=0,maximum=0,start=0,stops=0;
    string source="",last="",firstWhy="";
    int link=-1,firstLink=-1;
    static constexpr double pad=1.e-7;
    static double angular(){
        static const double val=1.-std::cos(pi/aperture::count);
        return val;
    }
    Envelope(const Model &model,const Row &measured):
      m(model),h(measured),low(*std::min_element(h.begin(),h.end())){
        if(std::abs(m.arm.L-88.)>1.e-9||std::abs(m.arm.r-30.)>1.e-9)
            throw std::runtime_error("SWP01 envelope dimensions");
    }
    // The support of the center interpolant never exceeds the maximum
    // over the four corners. A positive dot product in the interior of
    // a sector exceeds the two endpoint maximum by at most ||x||*sag.
    bool disk(const V &v,double r)const{
        W x=side(v);
        const double length=x.norm();
        if(length+r+pad<low)return true;
        const auto &n=aperture::lattice().n;
        double allowance=length*angular()+r+pad;
        double a=x.dot(n[0]);
        for(int j=0;j<aperture::count;j++){
            double b=x.dot(n[j+1]);
            if(std::max(a,b)+allowance>=h[j])return false;
            a=b;
        }
        return true;
    }
    static double r2(double l,double u,double radius){
        double gap=std::max({aperture::front-u,l-aperture::limit,0.});
        return radius*radius-gap*gap;
    }
    // Reject early if even one physical endpoint requires more support
    // than available at a sector boundary. Strictly an inner-set test.
    bool endpoint(const V &v)const{
        double sq=r2(v.y(),v.y(),30.);
        if(sq<0.)return true;
        W x=side(v);double r=std::sqrt(sq);
        if(x.norm()+r+pad<low)return true;
        const auto &n=aperture::lattice().n;
        for(int j=0;j<aperture::count;j++)
            if(std::max(x.dot(n[j]),x.dot(n[j+1]))+r>=h[j])return false;
        return true;
    }
    // Curvature in normalized edge time, including all proximal products.
    static double temporal(const Node &a,const Node &b,int i){
        double s=0.,sum=0.;
        for(int m=0;m<=i;m++){
            s+=(a.q.segment<2>(2*m)-b.q.segment<2>(2*m)).norm();
            sum+=s*s;
        }
        return 11.*sum;
    }
    static double curved(const Node &a,const Node &b,int i,double span){
        return 11.*std::max(a.arc[i].theta,b.arc[i].theta)*span*span;
    }
    bool cell(const Node &a,const Node &b,int i,double l,double u,int depth){
        ++cells;maximum=std::max(maximum,depth);
        if(cells-start>4096){++stops;last="count";return false;}
        V corners[4]={a.arc[i].at(l),a.arc[i].at(u),b.arc[i].at(l),b.arc[i].at(u)};
        double small=inf,large=-inf;
        for(auto &v:corners){small=std::min(small,v.y());large=std::max(large,v.y());}
        double space=curved(a,b,i,u-l),time=temporal(a,b,i);
        double sq=r2(small,large,30.+space+time+1.e-8);
        if(sq<0.)return true;
        const double r=std::sqrt(sq);
        bool ok=true;
        for(auto &v:corners)if(!disk(v,r)){ok=false;break;}
        if(ok)return true;
        for(auto &v:corners)if(!endpoint(v)){last="support";return false;}
        if(depth>=20){++stops;last="depth";return false;}
        if(time>space){
            Node v=m.interp(a,b,.5);
            return cell(a,v,i,l,u,depth+1)&&cell(v,b,i,l,u,depth+1);
        }
        double x=.5*(l+u);
        return cell(a,b,i,l,x,depth+1)&&cell(a,b,i,x,u,depth+1);
    }
    bool edge(const Node &a,const Node &b){
        for(int i=4;i>=0;--i){
            link=i;
            if(!cell(a,b,i,0.,1.,0))return false;
        }
        return true;
    }
    bool path(const Node &a,Candidate &p){
        ++tried;start=cells;
        const Node *from=&a;
        bool pass=true;
        for(const auto &mid:p.via){
            if(!edge(*from,mid)){pass=false;break;}
            from=&mid;
        }
        if(pass)pass=edge(*from,p.x);
        p.terms["room_ok"]=pass;p.terms["cells"]=cells-start;
        if(pass)return true;
        if(!denied++){
            first=p.order;firstRank=p.rank;source=p.origin;firstLink=link;firstWhy=last;
        }
        p.terms["room_failure"]=last;
        return false;
    }
    void log(JsonV &z) const{
        z["tests"]=tried;z["denials"]=denied;z["cells"]=cells;
        z["max_depth"]=maximum;z["limits"]=stops;
        if(denied){
            z["order"]=first;z["rank"]=firstRank;z["origin"]=source;
            z["link"]=firstLink;z["reason"]=firstWhy;
        }
    }
};
} // chamber
} // snake

