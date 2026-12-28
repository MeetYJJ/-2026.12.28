#pragma once
#include "shape.hpp"
namespace snake {
// Match the measured tip history at interior stations, preserving the
// exact requested transverse terminal location with a final arc inverse.
inline Reason fitCommand(const Model&m,const Node&a,const Track&t,
                         const W&target,double s,Node&b){
    const auto &fit=m.fit;
    FitWeights::U old=fit.coordinate(a.q),z=old;
    Node at=a;
    for(int repeat=0;repeat<fit.passes;repeat++){
        if(repeat)at=m.node(fit.joints(z),s);
        const double shift=repeat?0.:s-a.s;
        FitWeights::Obs dx;
        for(int i=0;i<19;i++){
            V p=at.arc[i/4].at(.25*(i%4+1));
            dx.row(i)=(t.at(p.y()+shift)-side(p)).transpose();
        }
        z=fit.projected(old,z,dx,target-side(at.st.tip.p));
        if(!z.allFinite()||z.cwiseAbs().maxCoeff()>2.)return ANGLE;
    }
    Q q=fit.joints(z);
    if(edgeTurn((Q()<<q.head<8>(),0.,0.).finished())>m.arm.maxB+1.e-9)return ANGLE;
    // The fifth pair is recomputed analytically. Only the first four
    // arcs of the regularized estimate enter the final forward map.
    Chain c(m,s);
    for(int i=0;i<4;i++){
        W v=q.segment<2>(2*i);V n;
        M d=noTwist(v,n);
        Arc part{c.p,c.rot.col(1),c.rot*n,c.length,v.norm()};
        c.p=part.at(1.);c.rot=c.rot*d;
        c.q.segment<2>(2*i)=v;c.j++;
    }
    auto reason=forward(m,a,c,target,s,b);
    if(reason==OK && (side(b.st.tip.p)-target).norm()>1.0001e-6)
        throw std::runtime_error("PCC transverse mismatch");
    return reason;
}
}

