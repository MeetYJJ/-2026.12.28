#pragma once
#include "differential.hpp"
// Supplementary continuous-work comparator for the force law in
// Sensors 23 (2023) 3840, Eqs. (1)-(8). This file implements our own
// primal simplex for feasible-origin bounded LPs. No external LP package.
namespace snake {
using D11=Eigen::Matrix<double,11,1>;
using J11=Eigen::Matrix<double,3,11>;
struct PccWork {
    Q gradient=Q::Zero();
    double slide=0;
    V goal;
    int active=0;
    PccWork(const Node &cur,const Cloud &cloud,const V &target,const M &view,double rho,double ratio,
         double d1=2.,double d2=800.):goal(target){
        auto force=[&](const V &p,const V &aim,int links){
            const V delta=aim-p;double d=delta.norm();V f=V::Zero();
            if(d<=d1)f=delta;
            else if(d<=d2)f=delta/d;
            V obs;double r=cloud.closest(p,obs,rho+.001);
            if(r>1e-9&&r<=rho){
                f+=ratio*std::pow(1/r-1/rho,2)*((p-obs)/r);
                active++;
            }
            slide+=f.y();
            for(int j=0;j<links*2;j++)gradient[j]+=f.dot(column(cur,j).at(cur,j,p));
        };
        for(int i=1;i<6;i++)force(cur.st.p[i],goal,i);
        for(int j=0;j<2;j++)force(cur.st.tip.p+cur.st.tip.R.col(j),goal+view.col(j),5);
    }
    double operator()(const Node &a,const Node &b)const{
        return gradient.dot(b.q-a.q)+slide*(b.s-a.s);
    }
};

struct LinearWork {
    vector<D11> lhs;
    vector<double> rhs;
    D11 target=D11::Zero(),scale=D11::Ones();
    void le(const D11 &row,double b){
        if(!row.allFinite()||!std::isfinite(b)||b< -1e-8)throw std::runtime_error("LP needs feasible origin");
        lhs.push_back(row);rhs.push_back(std::max(0.,b));
    }
    void bounds(const D11 &row,double b){le(row,b);le(-row,b);}
    double excess(const D11 &x)const{
        double u=-x[10];for(int i=0;i<int(lhs.size());i++)u=std::max(u,lhs[i].dot(x)-rhs[i]);return std::max(0.,u);
    }
    struct Result {
        D11 x=D11::Zero();double value=0,residual=0,maxCost=0,dual=0,dualgap=0;int pivots=0;bool ok=false,refined=false;
        JsonV json()const{
            JsonV j;j["x"]=arr(x);j["v"]=value;j["res"]=residual;j["rc"]=maxCost;j["pivots"]=pivots;j["optimal"]=ok;
            j["dual_res"]=dual;j["primal_dual_gap"]=dualgap;j["refined"]=refined;return j;
        }
    };
    template<class T> Result solveAs()const{
        // Columns 0..9 and 10..19 are positive/negative angular changes.
        // Column 20 is nonnegative carriage motion. Last entry is constant.
        constexpr int dim=21;
        using Row=std::array<T,dim+1>;
        const T eps=sizeof(T)>8?T(1e-20):T(1e-10);
        int n=lhs.size();vector<Row> a(n);vector<int> basic(n);
        Row c{};std::array<int,dim> free;
        auto fill=[&](Row &r,const D11 &b,double v){
            for(int j=0;j<10;j++){r[j]=b[j]*scale[j];r[j+10]=-r[j];}
            r[20]=b[10]*scale[10];r[21]=v;
        };
        vector<double> norms(n);
        for(int i=0;i<n;i++){
            basic[i]=i+dim;fill(a[i],lhs[i],rhs[i]);
            norms[i]=std::max(1e-6,peak(lhs[i].cwiseProduct(scale)));
            for(auto &z:a[i])z/=norms[i];
        }
        fill(c,target,0);
        double coef=std::max(1e-6,peak(target.cwiseProduct(scale)));
        for(auto &z:c)z/=coef;
        std::iota(free.begin(),free.end(),0);
        Result out;
        for(;out.pivots<512;out.pivots++){
            // Largest reduced cost, then Bland as an anti-cycling fallback.
            int k=-1;
            for(int j=0;j<dim;j++)if(c[j]>eps&&(k<0||(out.pivots<140?c[j]>c[k]:free[j]<free[k])))k=j;
            if(k<0){out.ok=true;break;}
            // Two-pass ratio test. Prefer a well-scaled pivot if several
            // constraints are binding within primal feasibility tolerance.
            int h=-1;T ratio=T(1e27);
            for(int i=0;i<n;i++){
                if(a[i][k]>eps)ratio=std::min(ratio,(std::max(T(0),a[i][dim])+eps)/a[i][k]);
            }
            for(int i=0;i<n;i++)if(a[i][k]>eps&&a[i][dim]<=ratio*a[i][k]&&
                (h<0||(out.pivots<140?a[i][k]>a[h][k]:basic[i]<basic[h])))h=i;
            if(h<0)break;
            // Dictionary: basic_i = rhs_i - row_i * nonbasic.
            T inv=1/a[h][k];
            for(int j=0;j<=dim;j++)a[h][j]*=inv;
            a[h][k]=inv;
            for(int i=0;i<n;i++)if(i!=h){
                T z=a[i][k];a[i][k]=0;
                if(z!=0)for(int j=0;j<=dim;j++)a[i][j]-=z*a[h][j];
            }
            T z=c[k];c[k]=0;
            for(int j=0;j<dim;j++)c[j]-=z*a[h][j];
            c[dim]+=z*a[h][dim];std::swap(free[k],basic[h]);
        }
        for(int i=0;i<n;i++){
            int j=basic[i];
            if(j<10)out.x[j]+=a[i][dim];
            else if(j<20)out.x[j-10]-=a[i][dim];
            else if(j==20)out.x[10]+=a[i][dim];
        }
        out.x=out.x.cwiseProduct(scale);
        out.value=target.dot(out.x);
        out.maxCost=*std::max_element(c.begin(),c.begin()+dim);
        out.residual=excess(out.x);
        // Recover multipliers of original, unscaled rows. Check stationarity
        // on all signed controls and the dual objective independently.
        D11 grad=-target; double cost=0;
        for(int j=0;j<dim;j++)if(free[j]>=dim){
            int i=free[j]-dim;
            double lambda=std::max(0.,-double(c[j])*coef/norms[i]);
            grad+=lambda*lhs[i];cost+=lambda*rhs[i];
        }
        grad[10]=std::min(0.,grad[10]);
        out.dual=peak(grad.cwiseProduct(scale))/(1+coef);
        out.dualgap=std::abs(cost-out.value)/(1+std::abs(out.value));
        if(!out.x.allFinite()||out.residual>1e-6||out.dual>1e-7||out.dualgap>1e-7||
            std::abs(out.value-c[dim]*coef)>1e-5)out.ok=false;
        return out;
    }
    Result solve()const{
        auto x=solveAs<double>();if(x.ok)return x;
        auto y=solveAs<long double>();y.refined=true;return y;
    }
};
inline J11 keyJac(const Node &a,const V &p,int links){
    J11 j=J11::Zero();j.col(10)=V::UnitY();
    for(int k=0;k<2*links;k++)j.col(k)=column(a,k).at(a,k,p);
    return j;
}
inline D11 cordJac(const Model &m,const Node &a,int i){
    (void)a;D11 g=D11::Zero();
    for(int j=0;j<=i/4;j++){
        g[2*j]=m.in[i].x();
        g[2*j+1]=-m.in[i].z();
    }
    return g;
}
inline LinearWork maxWork(const Bank &b,const PccWork &w,double maxShift,double maxAngle,bool geometry){
    auto &r=b.r;auto &m=r.m;auto &a=r.a;
    LinearWork lp;lp.target.head<10>()=w.gradient;lp.target[10]=w.slide;
    lp.scale.head<10>()*=.1;lp.scale[10]=m.step;
    for(int k=0;k<10;k++){
        D11 e=D11::Unit(k);
        lp.le( e,std::min(maxAngle,m.arm.maxB-a.q[k]));
        lp.le(-e,std::min(maxAngle,m.arm.maxB+a.q[k]));
    }
    lp.le(D11::Unit(10),std::min(m.step,m.feedCap-a.s));
    auto limit=[&](const V &p,int links,bool body){
        J11 j=keyJac(a,p,links);
        for(int i=0;i<3;i++)lp.bounds(j.row(i).transpose(),maxShift);
        if(geometry&&body){
            V q;double d=r.mem.cloud.closest(p,q,90);
            if(d<90&&d>0)lp.le(j.transpose()*((q-p)/d),std::max(0.,d-m.arm.r-b.margin));
        }
    };
    for(int i=1;i<=5;i++)limit(a.st.p[i],i,true);
    for(int j=0;j<2;j++)limit(a.st.tip.p+a.st.tip.R.col(j),5,false);
    if(geometry){
        for(int i=0;i<20;i++){
            auto g=cordJac(m,a,i);
            lp.le(g,std::min(m.slew,m.spool-a.l[i]));
            lp.le(-g,std::min(m.slew,m.spool+a.l[i]));
        }
        for(int i=0;i<5;i++)for(int k=0;k<8;k++){
            D11 g=D11::Zero();g.segment<2>(2*i)=unit2(k*pi/4);
            lp.le(g,std::min(m.turn,std::max(0.,m.arm.maxB-g.head<10>().dot(a.q))));
        }
    }
    return lp;
}
inline void continuousWork(Bank &b,const JsonV &par){
    auto &r=b.r;auto &m=r.m;auto &a=r.a;
    V target(0,m.goal+30,0),axis=V::UnitY();Aim aim;
    if(par.get("visual",true).asBool()){
        Image im(m.cam,a,r.mem.z);
        aim=im.nearest(par.get("edge",.06).asDouble());
        if(aim.valid){
            W u=cap(.88*aim.velocity+.12*r.prior,.86);
            axis=up3(u,1).normalized();
            target=a.st.tip.p+up3(u,1)*par.get("range",72.).asDouble();
        }
    }
    PccWork work(a,r.mem.cloud,target,look(axis),par.get("rho",67.).asDouble(),par.get("ratio",8000.).asDouble());
    LinearWork lp=maxWork(b,work,par.get("a",25.).asDouble(),par.get("b",.14).asDouble(),par.get("constrain",true).asBool());
    auto result=lp.solve();
    b.extra["lp"]=result.json();b.extra["aim"]=aim.json();
    if(result.ok&&result.x.norm()>1e-7){
        for(double f:{1.,.95,.85,.75,.625,.5,.375,.25,.125,.0625}){
            double ds=sat(result.x[10]*f,0,m.step);
            if(ds<1e-6)ds=0;
            b.direct(a.q+result.x.head<10>()*f,ds,"simplex");
        }
    }
    if(par.get("union",false).asBool())b.sample({aim.velocity});
    for(auto &p:b.actions){
        D11 delta;delta.head<10>()=p.x.q-a.q;delta[10]=p.ds;
        if(lp.excess(delta)<1e-6)p.score=work(a,p.x);
    }
    if(!result.ok&&!par.get("union",false).asBool())b.error="lp_failure";
}
} // namespace snake
