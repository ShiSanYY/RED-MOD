#pragma once
#include "meditation.hpp"
#include <optional>
#include <atomic>
#include <limits>

namespace meditation {
// Finite-clip feedback gate, not an engine implementation. The native bridge
// must establish these facts; resource names and elapsed time are not evidence.
struct PlaybackKey {
    std::uint64_t operation = 0, world = 0, instance = 0;
    bool operator==(const PlaybackKey& b) const {
        return operation == b.operation && world == b.world && instance == b.instance;
    }
};
// Mod-side correlation token, NOT an engine handle or proof of playback.
// The future native bridge must bind it to one verified native request.
inline std::optional<PlaybackKey> allocate_playback_key(std::uint64_t operation,
                                                       std::uint64_t world) {
    if (operation == 0) return std::nullopt;
    static std::atomic<std::uint64_t> last{0};
    auto previous = last.load(std::memory_order_relaxed);
    do {
        if (previous == std::numeric_limits<std::uint64_t>::max()) return std::nullopt;
    } while (!last.compare_exchange_weak(previous, previous + 1, std::memory_order_relaxed));
    return PlaybackKey{operation, world, previous + 1};
}
enum class PlaybackEvent { Started, NaturalEnd, Interrupted, Failed, Released };
enum class PlaybackState { AwaitingStart, Playing, AwaitingRelease, Finished, WorldLost };

class AnimationPlayback {
public:
    // Construct only after the bridge accepted a finite clip and returned its
    // unique instance identity. Never use a reusable resource pointer as ID.
    explicit AnimationPlayback(PlaybackKey key) : key_(key) {
        valid_ = key.operation != 0 && key.instance != 0;
    }
    // Duplicating a gate would duplicate its consumable completion/stop command.
    AnimationPlayback(const AnimationPlayback&) = delete;
    AnimationPlayback& operator=(const AnimationPlayback&) = delete;
    AnimationPlayback(AnimationPlayback&&) = delete;
    AnimationPlayback& operator=(AnimationPlayback&&) = delete;
    bool valid() const { return valid_; }
    PlaybackState state() const { return state_; }
    bool event(PlaybackKey key, PlaybackEvent event) {
        if (!valid_ || !(key == key_) || terminal()) return false;
        switch (event) {
        case PlaybackEvent::Started:
            if (state_ != PlaybackState::AwaitingStart) return false;
            started_ = true;
            state_ = PlaybackState::Playing;
            break;
        case PlaybackEvent::NaturalEnd:
            if (state_ != PlaybackState::Playing || cancelled_) return false;
            natural_ = true;
            state_ = PlaybackState::AwaitingRelease;
            break;
        case PlaybackEvent::Interrupted:
        case PlaybackEvent::Failed:
            cancelled_ = true;
            natural_ = false;
            state_ = PlaybackState::AwaitingRelease;
            break;
        case PlaybackEvent::Released:
            // Early release means interruption, never successful playback.
            result_ = Completion{key_.operation, started_ && natural_ && !cancelled_};
            state_ = PlaybackState::Finished;
            break;
        }
        return true;
    }
    void cancel() {
        if (!valid_ || terminal()) return;
        cancelled_ = true;
        natural_ = false;
        state_ = PlaybackState::AwaitingRelease;
    }
    // A timeout may call cancel(); it must never manufacture NaturalEnd.
    // Consume at most one stop request for the matching, still-live world.
    std::optional<PlaybackKey> take_stop_request(std::uint64_t live_world) {
        if (!valid_ || terminal() || !cancelled_ || stop_sent_ || live_world != key_.world)
            return std::nullopt;
        stop_sent_ = true;
        return key_;
    }
    void world_changed(std::uint64_t live_world) {
        if (!valid_ || terminal() || live_world == key_.world) return;
        // No native stop/release call on stale actor addresses. Controller must
        // restore still-valid global effects through its separate cleanup path.
        state_ = PlaybackState::WorldLost;
        result_ = Completion{key_.operation, false};
    }
    std::optional<Completion> take_completion() {
        auto result = result_;
        result_.reset();
        return result;
    }
private:
    bool terminal() const {
        return state_ == PlaybackState::Finished || state_ == PlaybackState::WorldLost;
    }
    PlaybackKey key_;
    PlaybackState state_ = PlaybackState::AwaitingStart;
    bool valid_ = false, started_ = false, natural_ = false, cancelled_ = false, stop_sent_ = false;
    std::optional<Completion> result_;
};
} // namespace meditation
