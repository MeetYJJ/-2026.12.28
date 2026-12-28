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

