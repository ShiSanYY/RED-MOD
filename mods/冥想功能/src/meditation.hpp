#pragma once
#include <cstdint>
#include <cmath>
#include "dance_catalog.hpp"

// Engine-independent controller. It does NOT inject into or call the game.
// A future verified engine bridge must apply Desired atomically and acknowledge
// transitions only after the requested engine operation actually completes.
namespace meditation {
enum class Combat { Unknown, Peaceful, Fighting };
enum class Phase { Idle, SitDown, SwordDance, ReleaseDanceCamera, FadeOut, SetSeatedPose, FadeIn,
                   Seated, StandUp, Restore, Fault };
enum class CameraIntent { Unchanged, PairedDance, ReleaseDance, FreePoseFollow, RestoreOwned };
struct Capabilities {
    bool combat = false, invulnerability = false, global_speed = false;
    bool input_lock = false, pose = false, stand_up = false;
    bool sit_down = false, sword_dance = false, fade = false;
    bool restore = false;
    bool paired_dance_camera = false, pose_camera_follow = false;
    std::uint8_t ready_dance_pairs = 0; // Native body AND camera availability, not file existence.
    bool ready() const {
        return combat && invulnerability && global_speed && input_lock && pose &&
               stand_up && restore && sword_dance && (sit_down || fade) && paired_dance_camera
               && pose_camera_follow && ready_dance_pairs && !(ready_dance_pairs & ~0x1fu);
    }
};
struct Frame {
    double real_seconds = 0; // Unscaled monotonic clock, never the sped-up clock.
    bool player_valid = false, alive = false, grounded = false;
    bool focused = false, gameplay = false; // Focus is separate from menus/loading/pauses.
    std::uint64_t world_generation = 0; // Must change on load/actor replacement.
    Combat combat = Combat::Unknown;
    bool enter_down = false, accelerate_down = false;
    bool direction_down = false; // Movement input before the action lock.
    bool direction_pressed = false; // Any fresh direction press, including chords.
    bool allow_background_playback = true;
};
struct Completion {
    std::uint64_t operation = 0;
    bool success = true;
};
struct Desired {
    Phase phase;
    std::uint64_t operation;
    double speed;
    bool protect_player, lock_actions, restore_owned_effects;
    bool loop_seated_pose; // Persistent intent; independent of playback IDs.
    CameraIntent camera;
    int dance_variant; // Chosen once on entry; pairs body with its camera sequence.
};

class Controller {
public:
    explicit Controller(Capabilities capabilities, std::uint32_t seed = std::random_device{}())
        : caps_(capabilities), random_(seed) {}
    Desired tick(const Frame& f) {
        const bool enter = f.focused && f.enter_down && !enter_was_down_;
        const bool direction = f.focused && (f.direction_pressed || (f.direction_down && !direction_was_down_));
        enter_was_down_ = f.enter_down;
        direction_was_down_ = f.direction_down;
        if (!initialized_) { initialized_ = true; last_time_ = std::isfinite(f.real_seconds) ? f.real_seconds : 0; }
        const bool clock_invalid = !std::isfinite(f.real_seconds) || !(f.real_seconds >= last_time_);
        const double now = clock_invalid ? last_time_ : f.real_seconds;
        last_time_ = now;
        const bool unsafe = clock_invalid || !f.player_valid || !f.alive ||
                            (!f.focused && !f.allow_background_playback) || !f.gameplay;
        if (phase_ != Phase::Idle && phase_ != Phase::Restore && phase_ != Phase::Fault) {
            if (unsafe || f.world_generation != generation_) {
                change(Phase::Restore, now);
            } else if (phase_ != Phase::Seated && now - started_ > (phase_ == Phase::ReleaseDanceCamera ? 3.0 : 30.0)) {
                change(Phase::Restore, now);
            }
        }
        if (phase_ == Phase::Restore && now - started_ > 3.0)
            change(Phase::Fault, now); // Keep requesting cleanup.
        if (!unsafe) {
            if (enter && phase_ == Phase::Idle && caps_.ready() && f.grounded &&
                f.combat == Combat::Peaceful) {
                generation_ = f.world_generation;
                dance_variant_ = int(*choose_dance(caps_.ready_dance_pairs, random_));
                change(Phase::SwordDance, now);
            } else if (direction && phase_ == Phase::Seated) {
                change(Phase::StandUp, now);
            }
        }
        speed_ = phase_ == Phase::Seated && !unsafe && f.focused && f.accelerate_down ? 5.0 : 1.0;
        return desired();
    }
    void complete(Completion completion, double real_seconds) {
        if (!std::isfinite(real_seconds) || real_seconds < last_time_) return;
        if (completion.operation != operation_ || phase_ == Phase::Idle) return;
        if (!completion.success) {
            change(phase_ == Phase::Restore || phase_ == Phase::Fault ? Phase::Fault : Phase::Restore,
                   real_seconds);
            return;
        }
        switch (phase_) {
        case Phase::SitDown: change(Phase::Seated, real_seconds); break;
        case Phase::SwordDance: change(Phase::ReleaseDanceCamera, real_seconds); break;
        // A separate camera acknowledgement is mandatory: body completion must
        // never leave the cinematic camera controlling sitting or free look.
        case Phase::ReleaseDanceCamera: change(caps_.sit_down ? Phase::SitDown : Phase::FadeOut, real_seconds); break;
        case Phase::FadeOut: change(Phase::SetSeatedPose, real_seconds); break;
        case Phase::SetSeatedPose: change(Phase::FadeIn, real_seconds); break;
        case Phase::FadeIn: change(Phase::Seated, real_seconds); break;
        case Phase::StandUp: change(Phase::Restore, real_seconds); break;
        case Phase::Restore: case Phase::Fault: change(Phase::Idle, real_seconds); break;
        default: break;
        }
    }
    void cancel(double real_seconds) {
        if (!std::isfinite(real_seconds) || real_seconds < last_time_) real_seconds = last_time_;
        if (phase_ != Phase::Idle && phase_ != Phase::Restore && phase_ != Phase::Fault)
            change(Phase::Restore, real_seconds);
        speed_ = 1.0;
    }
    void reset_keys(bool current_enter_down, bool current_direction_down = false) {
        enter_was_down_ = current_enter_down;
        direction_was_down_ = current_direction_down;
    }
    Desired desired() const {
        const bool active = phase_ != Phase::Idle && phase_ != Phase::Restore && phase_ != Phase::Fault;
        return {phase_, operation_, speed_, active, active,
                phase_ == Phase::Restore || phase_ == Phase::Fault,
                phase_ == Phase::Seated, camera_intent(), dance_variant_};
    }
private:
    void change(Phase phase, double now) {
        phase_ = phase; ++operation_; started_ = now; speed_ = 1.0;
        if(phase == Phase::Idle) dance_variant_ = -1;
    }
    CameraIntent camera_intent() const {
        switch(phase_) {
        case Phase::SwordDance: return CameraIntent::PairedDance;
        case Phase::ReleaseDanceCamera: return CameraIntent::ReleaseDance;
        case Phase::SitDown: case Phase::SetSeatedPose: case Phase::FadeIn:
        case Phase::Seated: case Phase::StandUp: return CameraIntent::FreePoseFollow;
        case Phase::Restore: case Phase::Fault: return CameraIntent::RestoreOwned;
        default: return CameraIntent::Unchanged;
        }
    }
    Capabilities caps_;
    Phase phase_ = Phase::Idle;
    std::uint64_t operation_ = 0, generation_ = 0;
    bool enter_was_down_ = false, direction_was_down_ = false, initialized_ = false;
    double started_ = 0, last_time_ = 0, speed_ = 1.0;
    std::minstd_rand random_;
    int dance_variant_ = -1;
};
} // namespace meditation
