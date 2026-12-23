#pragma once
#include "sequence_trial_gate.hpp"
namespace meditation {
enum class Entry { meditation, action, direct_sit };
// One worker publishes commands; the game thread alone completes claimed cycles.
// Publish mode before Gate's release store. Never change it for a busy command.
class SharedEntry : public sequence_trial::Gate {
    std::atomic<Entry> entry_{Entry::meditation};
public:
    bool request(Entry entry,std::uint64_t serial,std::uint64_t now) {
        if(state()!=idle)return false;
        entry_.store(entry,std::memory_order_release);
        return arm(serial,now);
    }
    bool action() const {return entry_.load(std::memory_order_acquire)==Entry::action;}
    bool direct() const {return entry_.load(std::memory_order_acquire)==Entry::direct_sit;}
    bool can_reset(std::uint64_t key,bool finalized) const {
        return !action()||!key||finalized;
    }
    bool meditation_claimed() const {return state()==claimed&&!action();}
};
}
