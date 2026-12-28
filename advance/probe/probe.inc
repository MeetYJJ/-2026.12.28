    if(timed)throw std::runtime_error("only fixed number of attempts in profile");
    vector<std::unique_ptr<Run>> planned;
    vector<sampling::Record> records;
    vector<string> labels;
    for(auto &p:input["methods"]){
        JsonV setup=pars;
        if(p.isMember("custom"))for(auto &key:p["custom"].getMemberNames())setup[key]=p["custom"][key];
        sampling::metres=p.get("metres",false).asBool();labels.push_back(p["tag"].asString());
        sampling::current.reset(sampling::INIT);
        Time t=Clock::now();auto v=std::make_unique<Run>(rq);
        v->generate(p,setup,t,false);sampling::current.move(sampling::EXTRA);
        records.push_back(sampling::current);planned.emplace_back(std::move(v));
    }
    Evaluate eval(w,rq);
    for(int j=0;j<int(planned.size());j++){
        auto &v=planned[j];auto &b=v->b;
        JsonV q;q["attempts"]=b.attempts;q["valid"]=int(b.actions.size());q["solved"]=v->solved;
        q["iterations"]=v->iters;q["plan"]=b.report();
        q["refs"]=int(v->refs.size());q["ms"]=v->total;q["prepare"]=v->prepare;
        if(b.chosen>=0){
            auto &p=b.actions.at(b.chosen);
            q["end"]=p.x.json();q["order"]=p.order;q["score"]=p.score;
            if(v->legacy)q["terms"]=v->scored.at(b.chosen).json();
            sampling::current.reset(sampling::OFFLINE);
            q["check"]=eval.execute(p,true);
            sampling::current.move(sampling::INIT);
            records[j].counts[sampling::OFFLINE]=sampling::current.counts[sampling::OFFLINE];
        }
        q["stages"]=records[j].report();
        if(labels[j]=="P0"||labels[j]=="Metre"){
            for(auto &d:v->detail){
                q["guides"].append(arr(d.guide));q["proposals"].append(arr(d.q));
            }
            for(auto &k:v->scored)q["scores"].append(k.S);
            q["codes"]=JsonV(Json::arrayValue);
            for(int k:v->states)q["codes"].append(k);
        }
        out["methods"][labels.at(j)]=std::move(q);
    }

