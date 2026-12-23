#pragma once
#include "native_clip_trial.hpp"
#include <array>
#include <memory>

namespace meditation::native {
// Native-owned request copies, captured before the dance. No borrowed stack
// request or resource handle survives capture. All methods run on the verified
// native update/submit thread; there is no worker-thread reference release.
class PreparedSitPair {
    std::array<std::unique_ptr<OwnedRequestCopy>,2> requests_{};
    std::uintptr_t receiver_{};
    std::uint32_t thread_{};
    bool spent_{};
public:
    bool has(int channel) const {return channel>=0&&channel<=1&&bool(requests_[channel]);}
    bool ready() const {return has(0)&&has(1)&&!spent_;}
    bool capture(const RequestApi& api,const Request98& source,std::uintptr_t receiver,std::uint32_t thread){
        if(spent_||!receiver||!thread||has(source.channel)||source.channel<0||source.channel>1
            ||!api.valid()||!source.clip.name_space||!source.clip.resource||source.reference70||source.reference80)return false;
        for(auto flag:source.flags40)if(flag)return false;
        if(receiver_&&(receiver_!=receiver||thread_!=thread))return false;
        auto owned=std::make_unique<OwnedRequestCopy>(api,source);
        receiver_=receiver;thread_=thread;requests_[source.channel]=std::move(owned);return true;
    }
    const Request98& source(int channel) const {return requests_.at(channel)->get();}
    void clear(){requests_[0].reset();requests_[1].reset();spent_=true;}
    struct Result {
        std::array<TrialResult,2> channels{{{TrialStatus::PassedThrough,0xffffffffu},{TrialStatus::PassedThrough,0xffffffffu}}};
        unsigned calls{};
    };
    template<class Submit> Result dispatch(const RequestApi& api,const std::array<SelectedClip,2>& targets,
                                         std::uintptr_t receiver,std::uint32_t thread,Submit&& submit){
        Result result{};
        if(!api.valid()||!ready()||receiver_!=receiver||thread_!=thread)return result;
        for(const auto& target:targets)if(!target.name_space||!target.resource||!target.name_key
            ||!std::isfinite(target.duration)||target.duration<=0||target.duration>10)return result;
        spent_=true;
        struct Cleanup {PreparedSitPair& pair;~Cleanup(){pair.clear();}} cleanup{*this};
        for(unsigned i=0;i<2;++i){
            result.channels[i]=submit_clip_trial(api,true,requests_[i]->get(),targets[i],[&](const Request98& request){
                ++result.calls;return submit(receiver,request);
            });
            if(result.channels[i].status!=TrialStatus::SubmittedReplacement)break;
        }
        return result;
    }
};
} // namespace meditation::native
