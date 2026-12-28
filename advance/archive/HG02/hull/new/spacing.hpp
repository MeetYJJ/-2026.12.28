#pragma once
#include <vector>
#include <algorithm>
#include <stdexcept>
namespace snake {
namespace aperture {
// Best maximum circular gap if future positions can be chosen without motion
// or visibility constraints. All angles are indices relative to the moving aim.
inline int fairGap(std::vector<int> turns,int left,int full=24){
    if(turns.empty()||left<0||full<1)throw std::logic_error("turn history");
    std::sort(turns.begin(),turns.end());
    turns.erase(std::unique(turns.begin(),turns.end()),turns.end());
    if(turns.front()<0||turns.back()>=full)throw std::logic_error("direction");
    turns.push_back(turns[0]+full);
    for(int d=1;d<=full;d++){
        int used=0;
        for(unsigned k=1;k<turns.size();k++)used+=(turns[k]-turns[k-1]-1)/d;
        if(used<=left)return d;
    }
    throw std::logic_error("invalid spacing");
}
} // namespace aperture
} // namespace snake

