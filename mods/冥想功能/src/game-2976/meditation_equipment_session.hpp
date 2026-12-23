#pragma once
#include "sheathed_layout.hpp"

namespace meditation::equipment {
inline constexpr bool ground_role(unsigned i){return i==0||i==2;}
// All mutations run on the owning update thread. Ground models stop inheriting
// bone transforms before one native world placement. No per-frame pose writes.
class Session {
    Snapshot snapshot_{};
    std::array<Transform,5> targets_{};
    std::array<Transform,5> locals_{};
    std::array<bool,5> touched_{};
    std::array<bool,5> frozen_{};
    bool active_{};
    bool sheathed_{};
    bool on_ground(unsigned i)const{return sheathed_?(i==2||i==3):ground_role(i);}
    bool managed_visibility(unsigned i)const{return sheathed_||!on_ground(i);}
public:
    enum class Failure {none,busy,layout,identity,freeze,world,visibility,renderer,opacity};
    Failure failure{Failure::none};
    unsigned failure_model{5};
    bool rollback_complete{true};
    bool active() const{return active_;}
    const Snapshot& snapshot() const{return snapshot_;}
    const Transform& target(unsigned index)const{return targets_.at(index);}
    template<class Api> bool restore(Api& api){
        bool complete=true;
        for(unsigned i=0;i<5;++i){
            if(!touched_[i])continue;
            const auto& model=snapshot_.models[i];
            if(!api.owns(snapshot_,model,frozen_[i])){complete=false;continue;}
            if(frozen_[i]){
                if(!api.freeze(model,false)){complete=false;continue;}
                if(!api.local(model,model.original))complete=false;
            }
            if(!api.hidden(snapshot_,model,(model.mask&2)!=0,(model.render_flags&1)!=0))complete=false;
#ifdef SEQUENCE_EQUIPMENT_V9
            if(managed_visibility(i)&&!api.opacity(model,model.opacity))complete=false;
#endif
            if(managed_visibility(i)&&!api.enabled(model,model.enabled!=0))complete=false;
        }
        touched_={};frozen_={};active_=false;snapshot_={};targets_={};locals_={};return complete;
    }
    template<class Api> bool hold(Api& api){
        if(!active_)return false;
        // Validate the entire batch before the first mutation. Every later API
        // also runs synchronously; no worker thread can access the model state.
        for(unsigned i=0;i<5;++i){const auto& model=snapshot_.models[i];
            if(model.record&&(!api.owns(snapshot_,model,frozen_[i])
                ||(frozen_[i]&&!api.fixed(model,locals_[i],targets_[i])))){restore(api);return false;}}
        for(unsigned i=0;i<5;++i){
            const auto& model=snapshot_.models[i];if(!model.record)continue;
            if(!api.hidden(snapshot_,model,!on_ground(i),true)){restore(api);return false;}
#ifdef SEQUENCE_EQUIPMENT_V9
            if(managed_visibility(i)&&!api.opacity(model,sheathed_&&on_ground(i)?1.f:0.f)){restore(api);return false;}
#endif
            if(managed_visibility(i)&&!api.enabled(model,sheathed_&&on_ground(i))){restore(api);return false;}
        }
        return true;
    }
    template<class Api> bool begin(Api& api,const Snapshot& s,std::array<float,3> feet,float heading,bool sheathed=false){
        failure=Failure::none;failure_model=5;rollback_complete=true;
        if(active_){failure=Failure::busy;return false;}
        std::array<Transform,5> targets{};if(sheathed?s.models[4].record!=0||!sheathed_layout(s,feet,heading,targets):!layout(s,feet,heading,targets)){failure=Failure::layout;return false;}
        // Preflight the entire batch before the first write.
        for(unsigned i=0;i<5;++i)if(s.models[i].record&&!api.owns(s,s.models[i],false)){
            failure=Failure::identity;failure_model=i;return false;}
        snapshot_=s;targets_=targets;active_=true;sheathed_=sheathed;
        auto failed=[&](Failure why,unsigned i){failure=why;failure_model=i;rollback_complete=restore(api);return false;};
        for(unsigned i=0;i<5;++i){const auto& model=snapshot_.models[i];if(!model.record)continue;
            touched_[i]=true;
            if(on_ground(i)){
                frozen_[i]=true;
                if(!api.freeze(model,true))return failed(Failure::freeze,i);
                if(!api.world(model,targets_[i],locals_[i]))return failed(Failure::world,i);
            }
            if(!api.hidden(snapshot_,model,!on_ground(i),true))return failed(Failure::visibility,i);
#ifdef SEQUENCE_EQUIPMENT_V9
            if(managed_visibility(i)&&!api.opacity(model,sheathed_&&on_ground(i)?1.f:0.f))return failed(Failure::opacity,i);
#endif
            if(managed_visibility(i)&&!api.enabled(model,sheathed_&&on_ground(i)))return failed(Failure::renderer,i);
        }
        return true;
    }
};
}
