#pragma once
#include <atomic>
#include <cstdint>
namespace meditation::sequence_trial {
// One command in this module's lifetime. The file worker can only publish or
// cancel a pending command; only a game update can claim and execute it.
class Gate {
public:
    enum State : unsigned { idle, pending, claimed, expired, cancelled };
    bool arm(std::uint64_t serial,std::uint64_t now) noexcept {
#ifdef SEQUENCE_REPEATABLE
        if(serial<=serial_.load(std::memory_order_acquire))return false;
#endif
        if(!serial||state_.load(std::memory_order_acquire)!=idle)return false;
        serial_=serial;deadline_=now+10000;
        state_.store(pending,std::memory_order_release);return true;
    }
    std::uint64_t take(std::uint64_t now) noexcept {
        unsigned expected=pending;
        if(state_.load(std::memory_order_acquire)!=pending)return 0;
        if(now>=deadline_){state_.compare_exchange_strong(expected,expired,std::memory_order_acq_rel);return 0;}
        return state_.compare_exchange_strong(expected,claimed,std::memory_order_acq_rel)?serial_.load(std::memory_order_acquire):0;
    }
    void cancel() noexcept {unsigned expected=pending;state_.compare_exchange_strong(expected,cancelled,std::memory_order_acq_rel);}
    void expire(std::uint64_t now) noexcept {
        if(state_.load(std::memory_order_acquire)!=pending||now<deadline_)return;
        unsigned expected=pending;state_.compare_exchange_strong(expected,expired,std::memory_order_acq_rel);
    }
    State state() const noexcept {return State(state_.load(std::memory_order_acquire));}
#ifdef SEQUENCE_REPEATABLE
    // Caller holds exclusive cycle-reset ownership, after a verified idle
    // update. A claimed command can no longer be read by take/expire.
    bool finish_cycle() noexcept {
        unsigned expected=claimed;
        return state_.compare_exchange_strong(expected,idle,std::memory_order_acq_rel);
    }
    bool finish_unclaimed() noexcept {
        unsigned expected=expired;
        if(state_.compare_exchange_strong(expected,idle,std::memory_order_acq_rel))return true;
        expected=cancelled;return state_.compare_exchange_strong(expected,idle,std::memory_order_acq_rel);
    }
#endif
private:
    std::atomic<unsigned> state_{idle};
    std::atomic<std::uint64_t> serial_{},deadline_{};
};
} // namespace meditation::sequence_trial
