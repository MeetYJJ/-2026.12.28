// Greedy, chronological camera-pose de-duplication AFTER imposing each
// offline criterion. The full rotation, including roll, enters the tolerance.
#include "io.hpp"
namespace nbv {
struct Observation {
    V p,f,z,x;
    int gain,kind;
};
struct Groups {
    double r2,tr;
    int count=0;
    vector<Observation> kept;
    Groups(double radius=3,double angle=2.5):r2(radius*radius),tr(1+2*std::cos(angle*deg)){}
    void take(const Observation &v){
        count++;
        for(auto &s:kept){
            if((v.p-s.p).squaredNorm()>r2)continue;
            if(v.x.dot(s.x)+v.f.dot(s.f)+v.z.dot(s.z)>=tr)return;
        }
        kept.push_back(v);
    }
};
JsonV audit(const JsonV &d){
    const vector<string> labels={"legal","arrived","d1","d10","d100","d500","fine","coarse"};
    std::array<Groups,8> sets={Groups(),Groups(),Groups(),Groups(),Groups(),Groups(),Groups(1,1),Groups(5,5)};
    JsonV rows;int i=0,failed=0,hits=0,un=0;
    for(auto &n:d["stops"]){
        if(n.asInt()<i||n.asInt()>int(d["points"].size()))throw std::runtime_error("bad counter");
        while(i<n.asInt()){
            auto &q=d["points"][i++];
            auto p=readVec<3>(q[0]),f=readVec<3>(q[1]),z=readVec<3>(q[2]);
            if(std::abs(f.norm()-1)+std::abs(z.norm()-1)+std::abs(f.dot(z))>1.e-8)throw std::runtime_error("rotation");
            int gain=q[4].asInt();string status=q[3].asString();
            Observation v{p,f,z,f.cross(z),gain,0};
            sets[0].take(v);
            if(status=="arrived")sets[1].take(v);
            else if(status=="known_path")failed++;
            else if(status=="contact")hits++;
            else if(status=="uncertified")un++;
            else throw std::runtime_error("status");
            if(gain>0){
                if(status!="arrived")throw std::runtime_error("invalid gain");
                sets[2].take(v);sets[6].take(v);sets[7].take(v);
                if(gain>=10)sets[3].take(v);
                if(gain>=100)sets[4].take(v);
                if(gain>=500)sets[5].take(v);
            }
        }
        JsonV row;
        for(int j=0;j<8;j++){row[labels[j]]=sets[j].count;row["unique_"+labels[j]]=int(sets[j].kept.size());}
        row["contact"]=hits;row["uncertified"]=un;row["failed"]=failed;
        rows.append(row);
    }
    return rows;
}
} // namespace nbv
int main(){return streamio::run([](const nbv::JsonV &j){return nbv::audit(j);});}

