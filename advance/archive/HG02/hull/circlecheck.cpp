// Compare the integer inequality used by the view selector to enumeration
// of *all* completions. With duplicate measurements, the best cost cannot
// be worse than dropping them before using the remaining frame budget.
#include "new/spacing.hpp"
#include <iostream>
#include <cassert>
int span(unsigned subset,int n){
    int prev=-1,first=-1,largest=0;
    for(int k=0;k<n;k++)if(subset&(1u<<k)){
        if(first<0)first=k;
        if(prev>=0)largest=std::max(largest,k-prev);
        prev=k;
    }
    return std::max(largest,first+n-prev);
}
int main(){
    int evaluations=0,simulations=0;
    for(int n=1;n<=13;n++){
        unsigned all=(1u<<n)-1;
        for(unsigned mask=1;mask<=all;mask++){
            std::vector<int> dp(n+1,n),r;
            for(int k=0;k<n;k++)if(mask&(1u<<k))r.push_back(k);
            auto extra=all^mask;
            for(unsigned more=extra;;more=(more-1)&extra){
                int m=__builtin_popcount(more);
                dp[m]=std::min(dp[m],span(mask|more,n));
                simulations++;
                if(!more)break;
            }
            for(int k=0;k<=n;k++){
                if(k)dp[k]=std::min(dp[k],dp[k-1]);
                assert(snake::aperture::fairGap(r,k,n)==dp[k]);
                r.push_back(r.back());std::reverse(r.begin(),r.end());
                assert(snake::aperture::fairGap(r,k,n)==dp[k]);
                evaluations+=2;
            }
        }
    }
    for(int j=0;j<24;j++){
        std::vector<int> v;
        for(int k=0;k<8;k++){
            v.push_back((j+k*3)%24);
            assert(snake::aperture::fairGap(v,7-k)==3);
            assert(snake::aperture::fairGap(v,0)==24-3*k);
            evaluations+=2;
        }
    }
    std::cout<<"PASS equality for "<<evaluations<<" gap values and "<<simulations<<" completions"<<std::endl;
}

