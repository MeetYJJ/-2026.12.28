#include "model.hpp"
#include "io.hpp"
int main(){
    using namespace snake;
    return streamio::run([&](const JsonV &v){
        FitWeights f;
        f.init(v["task"],88.);
        auto before=FitWeights::coordinate(readVec<10>(v["before"]));
        auto seed=FitWeights::coordinate(readVec<10>(v["seed"]));
        FitWeights::Obs d;
        for(int k=0;k<19;k++)d.row(k)=readVec<2>(v["res"][k]).transpose();
        const auto x=f.projected(before,seed,d,readVec<2>(v["head"]));
        JsonV z;z["q"]=arr(FitWeights::joints(x));
        return z;
    });
}
