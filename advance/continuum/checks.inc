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

