#pragma once
// Extra IK baselines for frozen maps. Only the same public Request is accessible.
#include "policy.hpp"
namespace snake {
struct ConstrainedIK {
    using Mat=Eigen::Matrix<double,10,10>;
    struct Item{int ref;double ds;};
    struct Value{
        Node x;
        Twist e;
        WitnessPoint gap;
        double pos,rot,cost;
        L20 wire;
    };
    Bank &bank;
    Methods &old;
    const Model &m;
    const Node &a;
    bool enabled,compensate,axis,full,block;
    double mm,ang,scale;
    vector<Item> active;
    int pairs=0,made=0;
    ConstrainedIK(Bank &b,Methods &f,const string &kind):bank(b),old(f),m(b.r.m),a(b.r.a){
        enabled=kind=="Bound2"||kind=="Bound20"||kind=="Axis20"||kind=="Bound80"||kind=="Bound20F";
        axis=kind=="Axis20";
        full=kind=="Bound20F";
        compensate=kind=="Comp";
        block=false;mm=20;ang=15*deg;
        if(!enabled)return;
        if(kind=="Bound2"){mm=2;ang=2*deg;}
        if(kind=="Bound80"){mm=80;ang=45*deg;}
        scale=mm/ang;
        double d=std::min(m.step,m.feedCap-a.s);
        for(double ds:{d,d*.5,0.}){
            if(full&&ds!=d)continue;
            for(int i=0;i<std::min(old.p.top,int(old.refs.size()));i++){
                pairs++;
                auto &goal=old.refs[i].pose;
                V base=m.arm.base+(a.s+ds)*V::UnitY();
                V c=goal.p-base;double l=m.arm.L+m.arm.r;
                if(c.norm()>4*m.arm.L+l+mm+1.e-8)continue;
                if((c-l*goal.front()).norm()>4*m.arm.L+mm+2*l*std::sin(ang/2)+1.e-8)continue;
                active.push_back({i,ds});
            }
        }
        block=active.empty();
        bank.extra["candidate_pairs"]=pairs;
        bank.extra["not_excluded"]=int(active.size());
        if(block)bank.error="reach_certificate";
    }
    Proposal shifted(int i,double ds){
        // Same reference, scales, alpha draw and noise as P0. Compensate only translation by the feed.
        Proposal v;v.ref=i%std::min(old.p.top,int(old.refs.size()));
        Pose t=old.refs[v.ref].pose;t.p.y()-=ds;
        v.guide=dls(old.j,error(a.st.cam,t,old.p.scale),old.p.lambda);
        v.alpha=old.alphaMax(v.guide)*(.55+.45*old.rng.uniform());
        v.eps=old.p.perturb*old.rng.noise();v.q=a.q+v.alpha*v.guide+v.eps;
        return v;
    }
    Q project(Q q)const{
        // Keep the physical cone and both displacement balls throughout IK.
        for(int k=0;k<10;k+=2){
            W start=a.q.segment<2>(k),d=cap(q.segment<2>(k)-start,m.turn);
            W x=start+d;
            if(std::cos(x[0])*std::cos(x[1])<std::cos(m.arm.maxB)){
                double lo=0,hi=1;
                for(int j=0;j<20;j++){
                    double f=(lo+hi)/2.;
                    W v=start+f*d;
                    if(std::cos(v[0])*std::cos(v[1])>=std::cos(m.arm.maxB))lo=f;else hi=f;
                }
                x=start+lo*d;
            }
            q.segment<2>(k)=x;
        }
        if((q-a.q).norm()>m.move)q=a.q+(q-a.q)*(m.move/(q-a.q).norm());
        return q;
    }
    Value evaluate(const Q &q,double ds,const Pose &goal)const{
        Value v;v.x=m.node(q,a.s+ds);
        auto &x=v.x;
        v.e=error(x.st.cam,goal,scale);
        if(axis){
            V dir=x.st.cam.front().cross(goal.front());
            if(dir.norm()>1.e-10)v.e.tail<3>()=dir.normalized()*axisAngle(x.st.cam,goal);
            else if(x.st.cam.front().dot(goal.front())>0.)v.e.tail<3>().setZero();
        }
        v.pos=v.e.head<3>().norm();v.rot=v.e.tail<3>().norm();
        // Small setbacks on soft constraints. Final exact tests have no such changes.
        v.wire=L20::Zero();
        for(int k=0;k<20;k++){
            double lo=std::max(-m.spool,a.l[k]-m.slew)+.025;
            double hi=std::min(m.spool,a.l[k]+m.slew)-.025;
            v.wire[k]=sat(x.l[k],lo,hi)-x.l[k];
        }
        v.gap=bank.r.mem.cloud.gap(x);
        double pen=std::max(0.,bank.margin+.12-v.gap.d);
        v.cost=v.e.squaredNorm()+v.wire.squaredNorm()/25+pen*pen/625;
        return v;
    }
    bool poseOK(const Value &v)const{return v.pos<=ang+1e-13&&v.rot<=ang+1e-13;}
    bool fits(const Value &v)const{
        return poseOK(v)&&peak(v.x.l)<=m.spool&&peak(v.x.l-a.l)<=m.slew&&v.gap.d>bank.margin;
    }
    Q update(const Value &v,double mu)const{
        auto &x=v.x;
        J j=x.st.jac(scale);
        if(axis){
            V f=x.st.cam.front();
            j.bottomRows<3>()=(M::Identity()-f*f.transpose())*j.bottomRows<3>().eval();
        }
        Mat h=j.transpose()*j;
        h.diagonal().array()+=mu*mu;
        Q g=j.transpose()*v.e;
        for(int i=0;i<20;i++)if(v.wire[i]!=0){
            Q row=cordJac(m,x,i).head<10>();
            h+=row*row.transpose()/25;g+=row*(v.wire[i]/25);
        }
        double pen=bank.margin+.12-v.gap.d;
        if(pen>0){
            int k=v.gap.link;
            V p=bank.r.mem.cloud.points.at(v.gap.obj);
            V d=x.st.p[k+1]-x.st.p[k];
            V w=x.st.p[k]+sat(d.dot(p-x.st.p[k])/d.squaredNorm())*d;
            if((w-p).norm()>1.e-10){
                Q row=keyJac(x,w,k+1).leftCols<10>().transpose()*(w-p).normalized();
                h+=row*row.transpose()/625;g+=row*(pen/625);
            }
        }
        Q dq=h.ldlt().solve(g);
        if(dq.norm()>.30)dq*=.30/dq.norm();
        return dq;
    }
    Proposal solve(int i,double &ds){
        const auto &item=active.at(i%active.size());ds=item.ds;
        auto &goal=old.refs[item.ref].pose;
        Q q=a.q;
        if(i>=int(active.size()))q+=.115*old.rng.noise();
        q=project(q);
        Proposal v;v.solved=false;v.ref=item.ref;v.eps=q-a.q;
        auto x=evaluate(q,ds,goal);double mu=.055;
        for(int j=0;j<28&&!fits(x);j++){
            v.iters++;
            auto dq=update(x,mu);bool better=false;
            for(double t:{1.,.5,.25,.125}){
                Value y=evaluate(project(x.x.q+t*dq),ds,goal);
                if(fits(y)||y.cost<x.cost-1.e-11){
                    mu=std::max(.006,.65*mu);x=y;better=true;break;
                }
            }
            if(!better){mu*=3.;if(mu>2.5)break;}
        }
        v.q=x.x.q;v.solved=poseOK(x);made++;
        return v;
    }
};
} // namespace snake

