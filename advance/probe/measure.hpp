#pragma once
#include <time.h>
#include <array>
#include <string>
#include <json/json.h>
#include <stdexcept>
namespace sampling {
enum Stage {INIT, REF, GENERATE, ENDPOINT, SCORE, PATH, EXTRA, OFFLINE,N};
const char *names[N]={"init","reference","generate","endpoint","score","path","other","offline"};
struct Pair {
    double wall,cpu;
    static Pair now(){
        timespec t{},u{};
        if(clock_gettime(CLOCK_MONOTONIC,&t)||clock_gettime(CLOCK_THREAD_CPUTIME_ID,&u))
            throw std::runtime_error("clock unavailable");
        return {double(t.tv_sec)*1000+1e-6*t.tv_nsec,double(u.tv_sec)*1000+1e-6*u.tv_nsec};
    }
};
struct Record{
    std::array<Pair,N> counts{};
    Pair old{};
    Stage slot=INIT;
    int reads=0;
    void reset(Stage x){*this=Record{};slot=x;old=Pair::now();}
    void move(Stage next){
        Pair nu=Pair::now();
        auto &v=counts[slot];
        v.wall+=nu.wall-old.wall;v.cpu+=nu.cpu-old.cpu;
        old=nu;slot=next;++reads;
    }
    Json::Value report()const{
        Json::Value z;
        for(int i=0;i<N;i++){
            z[names[i]]["cpu"]=counts[i].cpu;
            z[names[i]]["wall"]=counts[i].wall;
        }
        z["reads"]=reads;
        return z;
    }
};
inline Record current;
inline bool metres=false;
struct Scope {
    Stage old;
    explicit Scope(Stage s):old(current.slot){current.move(s);}
    ~Scope(){current.move(old);}
};
}

