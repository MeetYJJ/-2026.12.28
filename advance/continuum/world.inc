    WitnessPoint gap(const Node &x)const{
        WitnessPoint top;
        for(int section=4;section>=0;section--){
            const Arc &s=x.arc[section];
            for(int j=0;j<int(geom.size());j++){
                auto d=[&](const V &a,const V &b,double,int &id){
                    id=j;return geom[j].distance(a,b);
                };
                arcGap(s,x.st.p[section],x.st.p[section+1],section,x.st.body[section].r,top,d,s.sag());
            }
        }
        return top;
    }

