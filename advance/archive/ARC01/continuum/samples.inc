    WitnessPoint gap(const Node &x)const{
        WitnessPoint top;top.d=110;
        auto d=[&](const V &a,const V &b,double limit,int &id){
            return std::sqrt(near2(a,b,limit*limit,id));
        };
        for(int j=4;j>=0;j--){
            auto &s=x.arc[j];
            arcGap(s,x.st.p[j],x.st.p[j+1],j,r,top,d,s.sag());
        }
        return top;
    }

