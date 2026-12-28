#pragma once
#include "differential.hpp"
#include "methods.hpp"
#include <Eigen/SVD>
#include <ctime>

namespace snake {
using ClockRead=long long;
inline ClockRead now(){
    timespec tsp;
    if(clock_gettime(CLOCK_THREAD_CPUTIME_ID,&tsp))throw std::runtime_error("clock");
    return ClockRead(tsp.tv_sec)*1000000000+tsp.tv_nsec;
}
inline double cpu(ClockRead from){return (now()-from)*1.e-6;}
using Square=Eigen::Matrix<double,10,10>;
struct Decompose{
    Square vis=Square::Zero();
    int rank=0,zero=0;
    void build(const J &j){
        Eigen::JacobiSVD<J> svd(j,Eigen::ComputeFullV);
        for(int i=0;i<6;i++)if(svd.singularValues()[i]>1.e-9)rank++;
        vis=svd.matrixV().leftCols(rank)*svd.matrixV().leftCols(rank).transpose();
        if((j*vis-j).norm()>3.e-9)throw std::runtime_error("numerical kernel");
    }
    void split(Proposal &x,bool row,bool match,const Q &current){
        Q u=vis*x.eps;
        if(!row)u=x.eps-u;
        if(u.norm()<1.e-14){u.setZero();zero++;}
        else if(match)u*=x.eps.norm()/u.norm();
        x.eps=u;
        x.q=current+x.alpha*x.guide+x.eps;
    }
};
// Projected updates for the IK comparators. Cyclic projections do not
// guarantee the nearest feasible point. Every candidate is checked again.
struct Constraints {
    const Request &r;
    std::array<Q,20> normal;
    std::array<double,20> lo,hi,n2;
    explicit Constraints(const Request &x):r(x){
        const auto &m=r.m;
        for(int i=0;i<20;i++){
            Q &n=normal[i];
            n.setZero();
            for(int j=0;j<=i/4;j++){
                n[2*j]=m.in[i].x();
                n[2*j+1]=-m.in[i].z();
            }
            n2[i]=n.squaredNorm();
            if(std::abs(n.dot(r.a.q)-r.a.l[i])>1.e-8)throw std::runtime_error("cable derivative");
            lo[i]=std::max(-m.spool,r.a.l[i]-m.slew);
            hi[i]=std::min( m.spool,r.a.l[i]+m.slew);
        }
    }
    Q feasible(Q u)const{
        const auto &m=r.m;
        const auto &q0=r.a.q;
        // Local stroke is at most guide*maxB, strictly below its limit.
        if(m.arm.guide*m.arm.maxB>m.arm.stroke)throw std::runtime_error("local stroke");
        for(int iter=0;iter<12;iter++){
            for(int i=0;i<5;i++){
                auto p=u.segment<2>(2*i);
                const W ref=q0.segment<2>(2*i);
                if(p.norm()>m.arm.maxB)p*=m.arm.maxB/p.norm();
                W d=p-ref;
                if(d.norm()>m.turn)p=ref+(m.turn/d.norm())*d;
            }
            Q d=u-q0;
            if(d.norm()>m.move)u=q0+d*(m.move/d.norm());
            bool changed=false;
            for(int i=0;i<20;i++){
                const double p=u.dot(normal[i]),q=sat(p,lo[i],hi[i]);
                if(std::abs(p-q)>1.e-11){
                    u+=(q-p)/n2[i]*normal[i];
                    changed=true;
                }
            }
            if(!changed)break;
        }
        // Residual at an intersection of active sets: retract towards
        // the valid state along a single segment (all sets are convex).
        Q d=u-q0;
        double alpha=std::min(1.,m.move/std::max(1.e-15,d.norm()));
        for(int i=0;i<5;i++){
            const W v=q0.segment<2>(2*i),w=d.segment<2>(2*i);
            alpha=std::min(alpha,m.turn/std::max(1.e-15,w.norm()));
            if((v+alpha*w).norm()>m.arm.maxB+1.e-12&&w.squaredNorm()>1.e-24){
                double b=v.dot(w),c=v.squaredNorm()-m.arm.maxB*m.arm.maxB;
                alpha=std::min(alpha,(-b+std::sqrt(std::max(0.,b*b-w.squaredNorm()*c)))/w.squaredNorm());
            }
        }
        for(int i=0;i<20;i++){
            double v=normal[i].dot(d);
            if(r.a.l[i]+alpha*v<lo[i]-1.e-11&&v<0)alpha=std::min(alpha,(lo[i]-r.a.l[i])/v);
            if(r.a.l[i]+alpha*v>hi[i]+1.e-11&&v>0)alpha=std::min(alpha,(hi[i]-r.a.l[i])/v);
        }
        return q0+std::max(0.,alpha)*d;
    }
    Proposal solve(const IK &ik,const Pose &goal,const Q &init,double ds,bool axis)const{
        const auto &m=r.m;
        double s=r.a.s+ds,scale=ik.mm/ik.ang;
        Proposal x;x.q=feasible(init);x.solved=false;
        auto pose=m.node(x.q,s);
        const auto err=[&](const Node &v)->Twist{
            Twist t=error(v.st.cam,goal,scale);
            if(axis){
                V f=v.st.cam.front(),g=goal.front(),a=f.cross(g);
                double len=a.norm();
                if(len>1.e-12)t.tail<3>()=a*(std::atan2(len,f.dot(g))/len);
                else if(f.dot(g)<0)t.tail<3>()=pi*v.st.cam.R.col(0);
                else t.tail<3>().setZero();
            }
            return t;
        };
        Twist e=err(pose);
        auto done=[&](){return e.head<3>().norm()<=ik.ang&&e.tail<3>().norm()<=ik.ang;};
        double mu=ik.damping;
        for(int step=0;step<ik.iterations&&!done();step++){
            x.iters++;
            J jq=lens(pose,scale);
            if(axis){
                const V f=pose.st.cam.front();
                jq.bottomRows<3>()=((M::Identity()-f*f.transpose())*jq.bottomRows<3>()).eval();
            }
            Q inc=dls(jq,e,mu);
            if(inc.norm()>ik.trust)inc*=ik.trust/inc.norm();
            bool improved=false;
            for(double gain:{1.,.5,.25,.125}){
                Q q=feasible(x.q+gain*inc);
                auto nxt=m.node(q,s);Twist h=err(nxt);
                if(h.squaredNorm()<e.squaredNorm()-1.e-11){
                    e=h;pose=nxt;x.q=q;improved=true;mu=std::max(.006,mu*.65);break;
                }
            }
            if(!improved){mu*=3.;if(mu>2.5)break;}
        }
        if(m.edge(r.a,pose)!=OK)throw std::runtime_error("projection infeasible");
        x.solved=done();return x;
    }
};
} // namespace snake

