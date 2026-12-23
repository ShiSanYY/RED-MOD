#pragma once
#include <atomic>
#include <cstdint>

namespace meditation::sequence_sit {
struct Identity {
    std::uintptr_t actor{},world{},manager{},system{};
    std::uint32_t actor_handle{};
    bool operator==(const Identity&) const = default;
    bool valid() const {return actor&&world&&manager&&system&&actor_handle;}
};
struct Completion {
    bool started{},menu_suppressed{},cleanup_returned{},finalizer_returned{},current_context{};
    std::uint8_t reason{};
    bool valid() const {return started&&menu_suppressed&&cleanup_returned&&finalizer_returned&&current_context&&reason==0;}
};

// One completed native performance may offer one sit request on each body
// channel. Identity is immutable after publication. Candidate/reserve/accepted
// are called only under the native submit wrapper's nonblocking busy guard.
// The worker may cancel/expire; it never calls an animation function.
class Handoff {
public:
    enum State : unsigned {idle,preparing,pending,complete,cancelled};
    bool arm(Completion proof,Identity identity,std::uint64_t now) noexcept {
        if(!proof.valid()||!identity.valid())return false;
        unsigned expected=idle;
        if(!state_.compare_exchange_strong(expected,preparing,std::memory_order_acq_rel))return false;
        identity_=identity;deadline_=now+10000;
        state_.store(pending,std::memory_order_release);return true;
    }
    State state() const noexcept {return State(state_.load(std::memory_order_acquire));}
    void cancel() noexcept {unsigned expected=pending;state_.compare_exchange_strong(expected,cancelled,std::memory_order_acq_rel);}
    void expire(std::uint64_t now) noexcept {if(state()==pending&&now>=deadline_)cancel();}
    bool candidate(std::uint64_t now,bool foreground,bool direction) noexcept {
        expire(now);if(state()!=pending)return false;
        if(!foreground||direction||++attempts_>256){cancel();return false;}
        return true;
    }
    bool unused(int channel) const noexcept {return channel>=0&&channel<=1&&!(channels_&(1u<<channel));}
    bool reserve(int channel,Identity current,std::uint64_t now) noexcept {
        expire(now);if(state()!=pending||!unused(channel))return false;
        if(current!=identity_){cancel();return false;}
        channels_|=1u<<channel;return true;
    }
    void accepted(bool ok) noexcept {
        if(!ok){cancel();return;}
        if(channels_==3){unsigned expected=pending;state_.compare_exchange_strong(expected,complete,std::memory_order_acq_rel);}
    }
private:
    std::atomic<unsigned> state_{idle};
    Identity identity_{};
    std::uint64_t deadline_{};
    unsigned attempts_{},channels_{};
};
} // namespace meditation::sequence_sit
