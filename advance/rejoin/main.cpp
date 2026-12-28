#include "resume.hpp"
#include "io.hpp"
int main(){
    using namespace bench;
    auto c=jsonFile("config/arm.json");
    auto original=jsonFile("baseline/config/p0.json")["policy"];
    original["compare"]=jsonFile("baseline/config/comparison.json");
    Model m(c);
    return streamio::run([&](const JsonV &j){
        Policy pi(j["policy"],original);
        if(pi.name!="R2")throw std::runtime_error("fixed method expected");
        auto w=World::parse(j["scene"]);int n=j["at"].asInt();
        History a(m,c["sensor"],w,j["a"],n),b(m,c["sensor"],w,j["b"],n);
        if(peak(a.node.q-b.node.q)>1e-8||std::abs(a.node.s-b.node.s)>1e-7)
            throw std::runtime_error("different configurations");
        JsonV out;out["a"]=a.describe();out["b"]=b.describe();
        for(int s=0;s<2;++s){
            for(int k=0;k<16;++k){
                JsonV v=resumeEpisode(m,c["sensor"],w,pi,j["stream"].asUInt64(),
                    s?b.node:a.node,n,k&8?b:a,k&4?b:a,k&2?b:a,k&1?b:a);
                v["physical"]=s;v["bits"]=k;
                out["trials"].append(v);
            }
        }
        return out;
    });
}
