#pragma once
// Include after model constants. The following is a 5x5 regularized
// constrained least-squares kernel; only fixed, public dimensions enter.
namespace snake {
struct FitWeights {
    using A5=Eigen::Matrix<double,5,5>;
    using Vec=Eigen::Matrix<double,5,1>;
    using Map=Eigen::Matrix<double,19,5>;
    using U=Eigen::Matrix<double,5,2>;
    using Obs=Eigen::Matrix<double,19,2>;
    bool on=false;
    int passes=2;
    double curve=0.,movement=0.;
    Map basis,solve;
    Vec last,terminal;
    A5 keep;
    bool anchor=false;
    Eigen::Matrix<double,5,2> correction;
    void init(const JsonV&t,double length){
        on=t.isMember("fit");
        if(!on)return;
        auto &p=t["fit"];curve=p["curve"].asDouble();movement=p["movement"].asDouble();
        passes=p.get("passes",2).asInt();
        if(curve<0||movement<0||passes<1||passes>4||curve+movement<.1)
            throw std::runtime_error("bad regularizer");
        auto square=[](double z){return z>0?z*z:0.;};
        for(int i=0;i<20;i++)for(int j=0;j<5;j++){
            double t=(i+1)*.25-j;
            double v=.5*length*(square(t)-square(t-1.));
            if(i<19)basis(i,j)=v;else last(j)=v;
        }
        A5 d=basis.transpose()*basis+(curve*curve+movement*movement)*A5::Identity();
        A5 inv=d.ldlt().solve(A5::Identity());
        Vec h=inv*last;terminal=h/(last.dot(h));
        A5 z=inv-terminal*h.transpose();
        anchor=p.get("anchor",false).asBool();
        if(anchor){
            Eigen::Matrix2d G=z.topLeftCorner<2,2>();
            if(G.determinant()<=0)throw std::runtime_error("two-arc restriction lost rank");
            correction=z.leftCols<2>()*G.inverse();
            if((last.transpose()*correction).norm()>1.e-8)throw std::runtime_error("anchor terminal drift");
        }
        keep=(movement*movement)*z;
        solve=basis*z.transpose();
        if(!keep.allFinite()||!solve.allFinite()||std::abs(last.dot(terminal)-1.)>1.e-8)
            throw std::runtime_error("fit matrix failed");
    }
    static U coordinate(const Q&q){
        U u;
        for(int i=0;i<5;i++){
            u(i,0)=-q[2*i];u(i,1)=q[2*i+1];
        }
        return u;
    }
    static Q joints(const U&u){
        Q q;
        for(int i=0;i<5;i++){
            q[2*i]=-u(i,0);q[2*i+1]=u(i,1);
        }
        return q;
    }
    U projected(const U&previous,const U&z,const Obs&diff,const W&delta)const{
        Obs data=diff+basis*z;
        U u=keep*previous;
        u.noalias()+=solve.transpose()*data;
        u.noalias()+=terminal*(delta.transpose()+last.transpose()*z);
        if(anchor){
            Eigen::Matrix2d residual=previous.topRows<2>()-u.topRows<2>();
            u.noalias()+=correction*residual;
            u.topRows<2>()=previous.topRows<2>();
        }
        return u;
    }
};
}

