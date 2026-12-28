// Secondary search from scratch, scalar long doubles. Enumerate inner
// endpoints directly. No matrix products, threshold inversion or simulator.
#include <jsoncpp/json/json.h>
#include <cmath>
#include <algorithm>
#include <array>
#include <iostream>
#include <vector>
#include <stdexcept>
using D=long double;
using J=Json::Value;
struct Vec {
    D x,y,z;
    Vec operator+(const Vec& v)const{return {x+v.x,y+v.y,z+v.z};}
    Vec operator-(const Vec& v)const{return {x-v.x,y-v.y,z-v.z};}
    Vec operator*(D s)const{return {x*s,y*s,z*s};}
    D dp(const Vec& a)const{return x*a.x+y*a.y+z*a.z;}
    Vec cross(const Vec& a)const{return {y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
    D l2()const{return dp(*this);}
    Vec unit()const{return *this*(1.L/sqrtl(l2()));}
};
Vec vec(J a){
    if(a.size()!=3)throw std::logic_error("not a point");
    return {a[0].asDouble(),a[1].asDouble(),a[2].asDouble()};
}
struct View {
    Vec eye;
    std::array<Vec,32> normals;
    explicit View(J c){
        eye=vec(c["p"]);
        Vec front=vec(c["f"]),up=vec(c["up"]),right=front.cross(up);
        int k=0;
        std::array<Vec,4> b{right-front*1.10L,up-front*.825L,right*(-1)-front*1.10L,up*(-1)-front*.825L};
        for(int i=0;i<4;i++)for(int u=0;u<8;u++){
            Vec n=(b[i]*(8-u)+b[(i+1)%4]*u).unit();
            for(int dx:{-1,1})for(int dy:{-1,1})
                if(n.dp(front+up*(.825L*dy)+right*(1.1L*dx))>1.e-12L)throw std::logic_error("polar test");
            normals[k++]=n;
        }
    }
    bool outside(Vec a,Vec b,D r)const{
        Vec x=a-eye,y=b-eye;
        for(const Vec& n:normals)if(n.dp(x)>=r+.01L&&n.dp(y)>=r+.01L)return true;
        return false;
    }
};
struct Scan {
    Vec tip;
    std::vector<View> views;
    explicit Scan(J q){
        tip=vec(q["tip"]);
        for(const auto &c:q["cams"])views.emplace_back(c);
        if(views.size()!=10)throw std::logic_error("missing frames");
    }
    bool valid(Vec a,Vec b,D r)const{
        D t=30+r-.01L;if((tip-a).l2()>t*t)return false;
        for(const View& v:views)if(!v.outside(a,b,r))return false;
        return true;
    }
};
int main(){
    J in;std::cin>>in;std::vector<Scan> tests;
    for(const auto &p:in)tests.emplace_back(p);
    if(tests.size()!=4)throw std::logic_error("need four policies");
    D pi=acosl(-1.L);
    std::cout<<"radius,policy,total,found,first_angle,first_l\n";
    for(int ir=24;ir;ir--){
        D r=ir*.25L;
        int counts[5]={},phi[5]={},l[5]={},size=0;
        for(int it=0;it<720;it++){
            D angle=pi*it/360.L;
            Vec axis{cosl(angle),0.L,sinl(angle)};
            Vec head{0.L,6.L+r,0.L},far=head+axis*230.L;
            for(int il=72+ir;il<=116;il++){
                size++;
                Vec near=head+axis*(.25L*il);
                bool all=true;
                for(int j=0;j<5;j++){
                    if(j<4&&!tests[j].valid(near,far,r)){all=false;continue;}
                    if(j==4&&!all)continue;
                    if(++counts[j]==1){phi[j]=it;l[j]=il;}
                }
            }
        }
        for(int j=0;j<5;j++)
            std::cout<<double(r)<<","<<j<<","<<size<<","<<counts[j]<<","<<phi[j]*.5<<","<<l[j]*.25<<"\n";
    }
}

